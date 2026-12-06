---
id: ISSUE-0293
summary: "Two agent processes that open the same memory store file at the same moment both set out to migrate it, and one of them fails: the migration runner reads the store's version with no lock held, so both read the same version. In the real agent process the loser drops its shared memory pool until it is restarted, or exits with status 1; on a new store one persona's process exits every time. Stores at the versions releases ended at came out right in every trial. Stores at versions 10 and 11, where only development builds stopped, came out recorded as migrated with columns missing from `relationships`."
status: open
severity: low
area: agents/memory
created: 2026-12-06
refs:
  - agents/memory/migrations.py
  - agents/memory/_migration_registry.py
  - agents/memory/_migration_handlers.py
  - agents/memory/_migration_principal.py
  - agents/memory/_migration_epoch.py
  - agents/memory/_migration_commitments.py
  - agents/memory/episodic.py
  - agents/memory/shared_pool.py
  - agents/persona_runtime/state_persistence.py
  - agents/server_pools.py
  - agents/server_persona.py
  - agents/server_cli.py
  - config/agents.yaml
  - docker-compose.yaml
  - Makefile
  - docs/issues/ISSUE-0205-persona-without-memory-stays-registered-and-healthy.md
  - docs/issues/ISSUE-0197-zero-row-write-keeps-the-memory-write-lock.md
  - docs/issues/ISSUE-0279-agent-json-log-line-carries-no-traceback.md
  - docs/issues/ISSUE-0291-trust-score-is-seeded-and-stored-and-the-runtime-never-changes-it.md
  - https://github.com/mkhomutov/Persatrix/pull/1166
  - https://github.com/mkhomutov/Persatrix/pull/1167
---

# ISSUE-0293: Two agent processes that open one memory store at the same moment race its migrations

## Summary

Each agent keeps its memory in a SQLite file, its memory store. When an
agent process starts, every change to the store's tables that the file
has not had yet (a *migration*) is applied. The code that does this, the
migration runner, works as if no other process could be doing the same.

When two agent processes open one store file at the same moment, both
see the same pending migrations and both apply them. One finishes. The
other fails part-way, with an error that names a table, a column or the
version row, and not the cause.

What the operator sees depends on which part of the process lost. Most
often the process logs one error, drops its shared memory pool and keeps
running without it. Sometimes, and on a new store every time, a
persona's process exits with status 1. Starting it again works.

On stores at the versions that releases ended at, the store itself came
out right in every trial. On stores at two versions where only
development builds stopped, it did not. The store was recorded as fully
migrated, and its `relationships` table had lost columns.

## Context

**The code.** `_apply_pending_migrations` in
`agents/memory/migrations.py` takes three steps, and no lock spans them:

1. It reads the store's version, `MAX(version)` of the `schema_version`
   table.
2. For each migration above that version it runs the migration's code,
   its *handler*.
3. After each handler it records the version with a plain
   `INSERT INTO schema_version`. `version` is that table's primary key,
   so a second insert of the same version fails.

Two processes that reach step 1 together read the same version. The
slower one then fails in one of two places. Its handler meets what the
faster one has done (`table commitments already exists`, `duplicate
column name: session_id`). Or its handler finds nothing left to do, and
its insert at step 3 fails (`UNIQUE constraint failed:
schema_version.version`).

Most handlers first ask whether their change is already there, so that a
start after a crash can run them again. They ask with no lock held. So
the answer can be out of date when the handler acts on it.

A connection waits about five seconds for the store's write lock. That
is Python's default, and nothing here changes it. A start made while
another connection held the lock failed with `database is locked` after
5.2 seconds.

**Who opens a store, and when.** One agent process opens its connections
one after another: each shared memory pool first, then, for a persona,
the episodic, relationship and facts tiers (`agents/server_persona.py`,
`agents/persona_runtime/state_persistence.py`). So one process cannot
race itself. It takes two processes on one file.

- Under the shipped Docker Compose file each persona has a volume of its
  own for its store, and the task agents' containers mount none. No two
  containers share a store file.
- Outside Compose the shipped `config/agents.yaml` puts all three
  personas on `data/memory.db`, a path relative to the working
  directory. The three task agents open that file too. Every agent
  process opens the pool `team-knowledge`, and a pool keeps its rows in
  the store of the agent that hosts it, which defaults to the same path
  (`agents/server_pools.py`). A `planner` process started alone in an
  empty folder created `data/memory.db` and migrated it.
- The repository ships one way to start an agent outside Compose,
  `make run-agent`, one agent at a time. Two starts typed by hand are
  seconds apart. The race needs something that starts agents together: a
  script, a process supervisor, a machine coming back up.

**Measured on 2026-12-06** on `main` at `46da715c`, whose list of
migrations ends at version 20, with Python 3.12.13 and SQLite 3.50.4 on
macOS. A store "at version N" was made by this build with its list cut
at N, and held one row in each table that takes a plain row.

*Two processes, held at a barrier, each then opening the store as a tier
does:* connect, switch to write-ahead logging, call the runner.

| The store at the start | Trials | One start failed | Whole store compared with one a single start migrated |
|---|---|---|---|
| Version 19, as `v0.3.15` and `v0.3.16` leave it | 112 | 100 | 50 compared, 50 the same |
| Versions 3, 4, 6, 8, 12, 14, 15 and 17, the other versions a release ended at | 62 each | every one | 50 each compared, all the same |
| Versions 1, 2, 5, 7, 9, 13, 16 and 18 | 22 each | every one | 10 each compared, all the same |
| Version 10 | 62 | 62 | 50 compared, 5 the same |
| Version 11 | 62 | 62 | 50 compared, 5 the same |
| No file: a new store | 62 | 62 | not compared |

In every trial of every row the store ended recorded at version 20, in
20 version rows. SQLite's integrity check passed, and one more start
succeeded.

From version 19 the errors were `table commitments already exists` and
the version row's `UNIQUE constraint failed`. Older stores also gave
`duplicate column name: …`, `table facts already exists`, `no such
column: agent_id` and `no such table: relationships_new`.

*A new store fails earlier.* The loser got `database is locked` at once,
with no five-second wait. The place was recorded for 32 of these
failures. 26 came from the tier's own switch to write-ahead logging
(`PRAGMA journal_mode=WAL` in `agents/memory/episodic.py`), before the
runner is called, and 6 from the runner.

*From versions 10 and 11 the store is damaged.* From version 10, 45 of
the 50 compared stores ended without `relationships.epoch_id` and
`relationships.identity`. From version 11, 45 of 50 ended without
`relationships.identity`. Each was recorded at version 20, passed the
integrity check and kept its row. The tiers opened such a store with no
error. Then relationship calls failed. From version 10 every one that
was tried failed, reads and writes alike (`no such column: epoch_id`).
From version 11 the reads and writes of a person's identity failed
(`no such column: identity`). The losing start had failed with the same
`UNIQUE constraint failed` as a harmless loss.

The cause, read from the code and matching the runs: migrations 11 and
12 rebuild `relationships`. They make a new table, copy the rows, drop
the old table and rename the new one
(`agents/memory/_migration_principal.py`,
`agents/memory/_migration_epoch.py`). Each first asks whether the
rebuild is still needed, with no lock held. The slower process asks,
hears yes, and waits for the lock while the faster one runs every
migration up to 20. Then it rebuilds the finished table to the older
shape and commits. Only after that does its version row fail.

As read from the code, this needs the rebuild to be the *first* pending
migration. The two processes work side by side only inside that one,
because the loser stops at its first version row. No release ended at
version 10 or 11, as read from each tag's list of migrations from
`v0.2.0` on. `main` did, for about two days at the end of May 2026,
between `v0.3.4` and `v0.3.5`. Migration 4 rebuilds the same table and
is the first pending one for a `v0.2.0` store, at version 3. Its 50
compared trials came out the same. That is 50 trials, not a proof.

*The real agent process.* `python -m agents.server` was started from a
folder that held the shipped config and the store. No orchestrator was
running, and the model provider was the offline one. The processes were
started one straight after another, with nothing to line them up.

| Started together | The store | Trials | What happened |
|---|---|---|---|
| `ember-owl`, `iron-fox` | version 19 | 30 | 26: one process dropped its pool and stayed up. 1: one process exited with status 1. 3: nothing. |
| `ember-owl`, `iron-fox` | no file | 30 | 30: one process exited with status 1. |
| All three personas | version 19 | 20 | 14: two processes dropped their pool. 3: one did. 2: two processes exited with status 1. 1: nothing. |
| `planner`, `code-reviewer` | version 19 | 20 | 20: one process dropped its pool and stayed up. |

The store ended at version 20 and passed the integrity check in all 100
trials. Five affected agents were then started again, alone, on the
store their trial left. Each stayed up, with its pool and its memory
open and no error logged.

**What the operator sees.** One of two things, by which connection
lost.

- *The pool's connection lost.* It opens first, so this is the usual
  case. One `ERROR` line: `Failed to initialise shared pool
  team-knowledge — dropping from registry; subsequent calls will raise
  unknown_pool`. The process stays up without that pool until it is
  restarted (`start_shared_pools` in `agents/server_pools.py`).
- *A persona's own tier lost.* A second `ERROR` line, `Failed to
  initialize memory for agent ember-owl — the agent process stops: a
  persona cannot serve without it`. Then the process prints `Agent
  ember-owl cannot open its memory; the agent process is stopping` and
  exits with status 1. That is the stop the fix for
  [ISSUE-0205](ISSUE-0205-persona-without-memory-stays-registered-and-healthy.md)
  added (`start_or_exit` in `agents/server_cli.py`).

Each `ERROR` line carries the SQLite error's class and text and no stack
frames
([ISSUE-0279](ISSUE-0279-agent-json-log-line-carries-no-traceback.md)).
Nothing says that another process was migrating the store, or that
starting again is enough.

## Impact

- **A start fails, and the error does not say why.** The operator reads
  that a table already exists, in a store nobody touched by hand.
- **A new deployment outside Compose loses a persona on its first
  start.** Two personas started together on a folder with no store: one
  exited, 30 times of 30.
- **A dropped pool is quiet.** The process looks healthy. In the shipped
  config the loss costs a log line and nothing else, as read from the
  files: no task agent there turns its memory on, and the persona
  runtime does not use pools yet. A deployment whose agents use a pool
  would have one of them refused with `unknown_pool` until someone reads
  the log and restarts it. That was not run.
- **A store can be damaged, and the next migration decides whether.**
  Today that takes a store at version 10 or 11. What keeps stores at
  released versions whole is the shape of each first pending handler,
  not the runner. A later migration that rebuilds a table or drops a
  column, and asks before it locks, would do to released stores what
  migrations 11 and 12 do to those two.
  [Pull request #1166](https://github.com/mkhomutov/Persatrix/pull/1166),
  a draft when this was filed, adds such a migration: 21, which drops
  two columns. Its handler asks again once it holds the lock. On that
  pull request's head, `20a55794`, one start failed in 60 trials of 60
  from version 20, on the version row wherever the error was recorded,
  and the 30 stores compared came out the same.
- **A slow migration would fail the waiting start another way.** A start
  that waits more than five seconds for the lock fails with `database is
  locked`. The wait was measured; no migration that slow was run.

Proposed `low`, not ruled. It takes two agent processes on one store
file, started together, and the shipped ways to run agents do not do
that: Compose gives each persona a file of its own, and `make run-agent`
starts one agent. Where it does happen, a restart puts it right, and no
store at a released version was damaged in 450 compared trials. Three
things argue for `medium`. With the precondition met it is not rare: 27
of 30 plain double starts hit it. A persona that exits on a first
deployment is a poor first meeting. And the damage is one migration
away, with nothing in the runner to stop it.

## Proposed fix / investigation path

Options, not a decision. Each starts with a failing test: two
processes, or two connections, opening one store with a migration
pending.

1. **Take the write lock before reading the version.** `BEGIN
   IMMEDIATE`, then read the version, run the handlers, record them and
   commit. The second process waits, reads the new version and has
   nothing to do. To prove:
   - That the lock is held all the way. Migrations 1 to 3 run through
     `executescript`, which commits before it runs, and the handlers
     end with a commit of their own. Either lets the lock go part-way.
     So the handlers change, or the lock is taken for each migration and
     the version read again each time.
   - That the waiting start outlasts the longest migration. It waits
     five seconds today.
   - That a new store is covered. Most of its failures came before the
     runner was called.
   - That a failed migration still leaves no lock behind
     ([ISSUE-0197](ISSUE-0197-zero-row-write-keeps-the-memory-write-lock.md)).
2. **Let the loser lose quietly.** The version insert tolerates a row
   that is already there, and every handler is made safe to run while
   another process runs it. To prove:
   - Each of the twenty migrations, under two processes. Their guards
     were written for a start after a crash, which is one process.
   - That each handler asks its question again once it holds the lock,
     as migration 21 does.
   - That a tolerant insert cannot hide a handler that ran twice and
     should not have.
3. **Have the loser look again.** On an error the runner reads the
   version once more. If the store is now at the build's last version,
   the start carries on. It is the smallest change. To prove: that it
   cannot pass over a real failure. It does nothing for the damage,
   where the loser has rebuilt the table before its error.

Two things lie beside the runner, and a fix should say what it does
about each.

- **A pool that fails to open is dropped for the life of the process.**
  Whether it should be tried again, or stop the process as a persona's
  memory does, is not settled by any of the three options.
- **Agents on one store file are part of the design.** A shared memory
  pool reaches a second agent only when both agents' stores are the same
  file, as read from `agents/server_pools.py`. So "one process for each
  file" is not a rule a fix can lean on.

Unslotted. No plan names this fix. Whether it lands, and in which
release, is the maintainer's to rule.

## Notes

> 2026-12-06 — filed. Found while a review fix to
> [#1166](https://github.com/mkhomutov/Persatrix/pull/1166) was being
> proved. Its migration's handler was made to ask again under the lock,
> and one of two starts still failed, on the version row. That pull
> request leaves the runner alone. Every run above was made for this
> filing, on `main` unless it says otherwise. No fix is made, the
> severity is proposed and not ruled, and the issue is unslotted.
>
> A second draft,
> [#1167](https://github.com/mkhomutov/Persatrix/pull/1167), files a
> finding about the same function: it does not refuse a store newer than
> its build. A fix to either should read the other.
