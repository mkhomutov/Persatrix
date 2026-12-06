---
id: ISSUE-0293
summary: "Two agent processes that open the same memory store file at the same moment both set out to migrate it, and one of them fails: the migration runner reads the store's version with no lock held, so both read the same version. In the real agent process the loser drops its shared memory pool until it is restarted, or exits with status 1: a persona's process exited in 12 double starts of 50 on a `v0.3.16` store, and in 29 of 30 on a new one. No store at a version a release ended at lost a row or a column; 2 of 250 from version 3 kept an empty leftover table. From versions 10 and 11, where only development builds stopped, a store could end recorded as migrated with columns missing from `relationships`."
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
  - agents/memory/_migration_trust_columns.py
  - agents/memory/episodic.py
  - agents/memory/shared_pool.py
  - agents/persona_runtime/state_persistence.py
  - agents/server_pools.py
  - agents/server_persona.py
  - agents/server_cli.py
  - tests/unit/python/test_trust_columns_two_starts.py
  - config/agents.yaml
  - docker-compose.yaml
  - Makefile
  - CHANGELOG.md
  - docs/issues/ISSUE-0293-design-record.md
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

What the operator sees depends on which part of the process lost. Often
the process logs one error, drops its shared memory pool and keeps
running without it. Often too a persona's process exits with status 1:
in about a quarter of the double starts on a store the latest release
left, and nearly always on a new store. Starting it again works.

On stores at the versions that releases ended at, no trial lost a row or
a column. Two trials in 250 from the oldest of those versions left an
empty table behind. On stores at two versions where only development
builds stopped, the store could end recorded as fully migrated with
columns gone from its `relationships` table.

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
the answer can be out of date when the handler acts on it. Only
migration 21's handler asks again once it holds the write lock
(`agents/memory/_migration_trust_columns.py`).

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

**Measured on 2026-12-06** on `main` at `9f315983`, whose list of
migrations ends at version 21, with Python 3.12.13 and SQLite 3.50.4 on
macOS. The method, the tables and an earlier measurement are in the
[record](ISSUE-0293-design-record.md). In short:

- *Two processes held at a barrier, each then opening the store as a
  tier does.* One start failed in every trial: from each version from 1
  to 20, and on a new store. On a new store the loser did not even wait.
  In 60 trials of 62 it failed at once with `database is locked`, at the
  tier's own switch to write-ahead logging, before the runner is called.
- *Whether the store ended as a single start leaves it.* From version 19
  (`v0.3.15`, `v0.3.16`) and from versions 4, 6, 8, 12, 14, 15 and 17,
  where other releases ended, all 50 compared stores of each did. From
  version 3 (`v0.2.0`) 248 of 250 did, and 2 kept an empty leftover
  table, `relationships_new`. From versions 10 and 11, where no release
  ended, 13 and 14 of 150 did. Of 100 classified from each, 83 and 73
  kept the leftover table, and 11 and 17 had lost columns of
  `relationships`. Calls to the relationship tier then failed with `no
  such column`, on a store recorded at version 21 that passed SQLite's
  integrity check.
- *The cause of both.* Migrations 4, 11 and 12 rebuild `relationships`
  through a staging table, and each asks whether the rebuild is still
  needed with no lock held. The slower process hears yes, waits, and
  then either rebuilds the finished table to the older shape, or fails
  in its copy and leaves the staging table behind.
- *The real agent process, started one straight after another on the
  shipped config.* Of two personas on a version-19 store, one exited
  with status 1 in 12 trials of 50, over two runs, and in the other 38 a
  pool was dropped. On a version-20 store none exited in 30. On a new
  store one exited in 29 of 30. Of two task agents one dropped its pool,
  20 times of 20. With the pool taken out of the config a persona exited
  every time. Every store ended at version 21. An agent that lost came
  up with no error when it was started again: 6 alone, and 17 beside the
  agent that had won, still running.

**What `main` already says.** Migration 21's handler says in its own
comment that one of two runs still fails on the version row. Its tests
(`tests/unit/python/test_trust_columns_two_starts.py`) say that neither
covers that row, and no test was found that runs the runner twice at
once. The `CHANGELOG.md` Upgrade Notes entry for migration 21 tells
operators whose agents share a store file to start one agent first. It
says what an agent that lost does on a `v0.3.16` store, with the log
line to look for in each case, and that restarting it is enough.

**What the operator sees.** One or both of two things, by which
connection lost.

- *The pool's connection lost.* One `ERROR` line: `Failed to initialise
  shared pool team-knowledge — dropping from registry; subsequent calls
  will raise unknown_pool`. The process stays up without that pool until
  it is restarted (`start_shared_pools` in `agents/server_pools.py`).
- *A persona's own tier lost.* An `ERROR` line, `Failed to initialize
  memory for agent ember-owl — the agent process stops: a persona cannot
  serve without it`. Then the process prints `Agent ember-owl cannot
  open its memory; the agent process is stopping` and exits with status
  1. That is the stop the fix for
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
- **A persona can stop on an upgrade, and on a first start.** Outside
  Compose, of two personas started together one exited in 12 trials of
  50 on a `v0.3.16` store, and in 29 of 30 on a folder with no store.
- **A dropped pool is quiet.** The process looks healthy. In the shipped
  config the loss costs a log line and nothing else, as read from the
  files: no task agent there turns its memory on, and the persona
  runtime does not use pools yet. A deployment whose agents use a pool
  would have one of them refused with `unknown_pool` until someone reads
  the log and restarts it. That was not run.
- **A store can be damaged, and the handlers decide whether.** Today
  that takes a store at version 10 or 11, which no release left. What
  keeps stores at released versions whole is the shape of each first
  pending handler, not the runner. Migration 21 shows both sides. Its
  own handler asks again under the lock. But it drops a column that the
  older rebuilds copy, so it changed what they do when they lose the
  race, and nobody set out to change that. A later migration that
  rebuilds a table or drops a column, and asks before it locks, could do
  to released stores what migrations 11 and 12 do to those two.
- **A raced store can keep a leftover table**, as 2 of the 250 from
  version 3 did. It harms nothing that was found. Each rebuild drops a
  leftover of that name before it starts; nothing else removes it.
- **A slow migration would fail the waiting start another way.** A start
  that waits more than five seconds for the lock fails with `database is
  locked`. The wait was measured; no migration that slow was run.

Proposed `low`, not ruled. It takes two agent processes on one store
file, started together, and the shipped ways to run agents do not do
that: Compose gives each persona a file of its own, `make run-agent`
starts one agent, and the changelog now says to start one agent first.
Where it does happen, a restart puts it right, and no store at a
released version lost a row or a column in 650 compared trials. Three
things argue for `medium`. With the precondition met it is not rare: all
50 plain double starts on a `v0.3.16` store hit it, and a persona exited
in 12 of them. A persona that exits on a first deployment is a poor
first meeting. And the damage is one migration away, with nothing in the
runner to stop it.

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
   - That a new store is covered. Nearly all of its failures came before
     the runner was called.
   - That a failed migration still leaves no lock behind
     ([ISSUE-0197](ISSUE-0197-zero-row-write-keeps-the-memory-write-lock.md)).
2. **Let the loser lose quietly.** The version insert tolerates a row
   that is already there, and every handler is made safe to run while
   another process runs it. To prove:
   - Each of the twenty-one migrations, under two processes. Their
     guards were written for a start after a crash, which is one
     process.
   - That each handler asks its question again once it holds the lock,
     as migration 21 does.
   - That a tolerant insert cannot hide a handler that ran twice and
     should not have.
3. **Have the loser look again.** On an error the runner reads the
   version once more. If the store is now at the build's last version,
   the start carries on. It is the smallest change. To prove: that it
   cannot pass over a real failure. It does nothing for the lost columns
   or the leftover table, where the loser has changed the store before
   its error.

A fix also brings three texts into line. Each says that one of two
starts still fails: the comment at the top of
`agents/memory/_migration_trust_columns.py`, the comment at the top of
`tests/unit/python/test_trust_columns_two_starts.py`, and the passage
"Agents that share one store file" in the changelog's Upgrade Notes.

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

> 2026-12-06 — measured again the same day, after #1166 merged as
> `9f315983` and put migration 21 on `main`. Every count above is now
> from that commit. The first runs, on `46da715c`, whose list ended at
> version 20, differed in three ways. From version 19 one migration was
> pending, not two: a start failed in 100 barrier trials of 112, and a
> persona's process exited in 1 real double start of 30. From versions
> 10 and 11 about 45 stores of 50 lost columns, and none kept a leftover
> table. The leftover table from version 3 was not met in 50 compared
> stores; it is not new, since 200 more trials on `46da715c` gave it
> once. The runs on the head of #1166 give way to those from version 20.
> Both measurements are now in the
> [record](ISSUE-0293-design-record.md), split out because the second
> would have taken this file past its word limit. Still no fix, no
> ruling on the severity and no slot.

> 2026-12-06 — the changelog's passage "Agents that share one store
> file" is corrected with this filing, on the maintainer's word. Until
> then it said that the loser drops its pool and runs on, and that the
> store is whole either way. A version-20 store gave the first, 30 times
> of 30; a `v0.3.16` store is at version 19. Two more runs were made for
> the passage and are in the record. A version-19 store made by the
> `v0.3.16` release's own code is the same, table for table and row for
> row, as the one this build makes. On it one of two personas exited in
> 2 double starts of 20, which makes 12 of 50 with the earlier 10 of 30.
