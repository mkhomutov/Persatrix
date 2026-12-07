---
id: ISSUE-0294
summary: "Each time an agent opens a memory store it tests for full-text search by creating and dropping a throwaway table in that store, which changes the store's schema; a statement another process is starting on the store's episodes at that moment can fail with `vtable constructor failed: episodes_fts`, seen as `Janitor sweep failed` when personas that share a store start together."
status: open
severity: low
area: agents/memory
created: 2026-12-07
refs:
  - agents/memory/migrations.py
  - agents/memory/episodic.py
  - agents/memory/personal_tiers.py
  - agents/memory/store.py
  - agents/memory/shared_pool.py
  - agents/memory/interaction_janitor.py
  - agents/memory/_write_boundary.py
  - agents/persona_runtime/finalize_close.py
  - agents/persona_runtime/close_lifecycle.py
  - agents/persona_runtime/state_persistence.py
  - agents/persona_runtime/close_path.py
  - agents/persona_runtime/episode_routing.py
  - agents/persona_runtime/memory_context.py
  - agents/persona_runtime/close_fan.py
  - agents/persona_runtime/memory_assembly.py
  - agents/persona_runtime/notes_section.py
  - agents/tools/memory_tools.py
  - agents/base.py
  - internal/channels/sqlite_messages_fts_migration.go
  - tests/unit/python/test_episodic_memory_fts5.py
  - config/agents.yaml
  - docker-compose.yaml
  - docs/issues/ISSUE-0198-pending-summary-janitor-never-runs-without-a-tick.md
  - docs/issues/ISSUE-0197-zero-row-write-keeps-the-memory-write-lock.md
  - docs/issues/ISSUE-0293-two-agent-processes-opening-one-memory-store-race-its-migrations.md
  - docs/issues/ISSUE-0293-design-record.md
  - https://github.com/mkhomutov/Persatrix/pull/50
---

# ISSUE-0294: The full-text check at every agent start changes the memory store's schema, and another process's statement can fail at that moment

## Summary

Each agent keeps its memory in a SQLite file, its memory store. Episodes
in the store are found by word through a full-text index, which SQLite
provides as an add-on called FTS5. Every time an agent opens a store it
tests whether FTS5 is there. The test creates a small throwaway
full-text table in the store and drops it again.

Creating and dropping a table changes the store's *schema*, its list of
tables. So every agent start changes the schema of a file that other
processes may be using. A statement that another process is starting on
the store's episodes at that moment can fail, with
`vtable constructor failed: episodes_fts`.

It shows when personas that share a store are started together. The
first thing a persona does with its episodes after the open is the
janitor's sweep, the pass that marks episodes whose summary never
arrived. In 8 triple starts of 60, a persona logged `Janitor sweep
failed for agent <id>`. The process stays up, and the sweep is not tried
again for five minutes or more.

On a copy of the code whose test asks SQLite and leaves the store alone,
the warning did not appear in 120 triple starts.

A process that was already running lost a statement the same way only
under a rate of starts no deployment has: one episode write of 7 112,
while three other processes opened the store about 585 times a second
between them. An episode write that fails this way stores no row, and
nothing tries it again.

Every store was whole afterwards: at its version, and passing SQLite's
integrity check. The shipped Docker Compose file is not exposed: no two
of its containers share a store file.

## Context

### The check

It is `_fts5_available` in
[`agents/memory/migrations.py`](../../agents/memory/migrations.py), and
it has read this way since full-text search arrived
([#50](https://github.com/mkhomutov/Persatrix/pull/50), 2026-04-12):

```python
async def _fts5_available(db: aiosqlite.Connection) -> bool:
    """Test FTS5 availability with a throwaway virtual table."""
    try:
        await db.execute(
            "CREATE VIRTUAL TABLE IF NOT EXISTS _fts5_test USING fts5(x)"
        )
        await db.execute("DROP TABLE IF EXISTS _fts5_test")
        return True
    except Exception:
        return False
```

Its one caller is `EpisodicMemory.initialize`
([`agents/memory/episodic.py`](../../agents/memory/episodic.py)), which
runs it on every open. When the answer is yes it then creates the
store's two full-text tables, `episodes_fts` and `notes_fts`, if they
are missing. Nothing remembers the answer. A store that has had
`episodes_fts` for months is tested again at every start.

Three places open an episodic tier: a persona's own tiers
([`personal_tiers.py`](../../agents/memory/personal_tiers.py)), the
`MemoryStore` class ([`store.py`](../../agents/memory/store.py)) and
each shared memory pool
([`shared_pool.py`](../../agents/memory/shared_pool.py)).

How often, and how much, was counted on a copy of the code whose check
is as shipped and also writes a line at each call. The start of one
persona made the check twice on `data/memory.db`, and the start of the
task agent `planner` made it once. Each call moved the store's schema
counter (`PRAGMA schema_version`) by 7: a persona's start took it from
154 to 161 and then to 168.

### The statements that fail

`episodes_fts` is the index behind recall by word. Three triggers copy
every insert, update and delete on `episodes` into it, so every write to
`episodes` uses it, and so does every recall by word. It is a *virtual
table*: each connection has to set it up before it first uses it. The
one failure of a connection that had long been open suggests it is set
up again after the schema changes.

The failure is SQLite's `OperationalError: vtable constructor failed:
episodes_fts`. Its error name is `SQLITE_SCHEMA`, which SQLite gives
when the schema changed under a statement. What happens inside SQLite
was not traced. What was measured is that the failure comes with the
check and goes with it.

That holds for a store that needs no migration, where the check is the
only schema change a start makes. The check is not the only change that
can do it. In two runs with plain SQLite and no project code, two other
processes did nothing but create and drop an ordinary table. One
statement on a full-text table, the first on a new connection, then
failed the same way: 14 inserts of 38 284 and 11 searches of 38 284. An
insert into a table of another virtual kind, an R-tree, failed too, 13
of 38 284, with `database schema has changed`. No statement on an
ordinary table failed, in 76 568. With nobody changing the schema,
nothing failed. So a start that migrates a store, or creates a table,
should be able to cause the failure too. That was not run with the
project's own code.

### What was measured

On `main` at `9f315983`, on 2026-12-07, on one machine: macOS, Python
3.12.13, SQLite 3.50.4. Every run began from a copy of one store at
version 21, which this build's own agents had made by being started one
at a time, so it held both full-text tables. No model was called and no
orchestrator ran.

The *scratch copy* is the same code with one function changed. Its check
is `SELECT sqlite_compileoption_used('ENABLE_FTS5')`, which asks SQLite
how it was built and touches no table.

**Real agent processes.** The personas `ember-owl`, `iron-fox` and
`nova-sparrow` were started together on one store, with the shipped
`config/agents.yaml`. One script made the three triple-start runs, in
the order listed. The one-persona run was made after them.

| Code | Started together | Starts with the warning | Warning lines |
|------|------------------|-------------------------|---------------|
| Scratch copy | three personas | 0 of 60 | 0 |
| `main` | three personas | 8 of 60 | 9 |
| Scratch copy | three personas | 0 of 60 | 0 |
| `main` | one persona, alone | 0 of 30 | 0 |

Every warning line was `Janitor sweep failed for agent <id>` with
`OperationalError('vtable constructor failed: episodes_fts')` behind it.
No process exited, and every store ended at version 21 and passed
SQLite's integrity check. The measurements made for
[ISSUE-0293](ISSUE-0293-two-agent-processes-opening-one-memory-store-race-its-migrations.md)
had the same warning in 11 triple starts of 60 on a store of the same
kind ([its record](ISSUE-0293-design-record.md)).

**A harness, to reach the statements a start does not make.** One
process kept an episodic tier open and went round four calls: store an
episode, recall by a word, the janitor's sweep, and a count. Other
processes each opened a tier of their own on the same file, ran the
sweep once as a persona does, and closed again, over and over.

| Code | Other processes | Their opens | Their first sweeps that failed | The running process's calls | Failed |
|------|-----------------|-------------|--------------------------------|-----------------------------|--------|
| `main` | none, 20 s | 0 | — | 21 060 | 0 |
| `main` | two, an open every 100 ms each, 60 s | 1 159 | 0 | 37 600 | 0 |
| `main` | three, no pause, 60 s | 35 085 | 99 | 28 448 | 1 |
| Scratch copy | three, no pause, 60 s | 90 014 | 0 | 35 012 | 0 |

Every failure was the error above. The one failed call of the running
process was an episode write, one of 7 112. No open failed, no tier came
up without full-text search, and no throwaway table was left behind.

**An episode write as a new connection's first statement.** Three
processes each opened a tier, stored one episode and closed, over and
over for 60 s. Afterwards the store was read for every write's row.

| Code | First writes | Raised | Rows found for those that raised |
|------|--------------|--------|----------------------------------|
| `main` | 42 483 | 29 | 0 of 29 |
| Scratch copy | 88 478 | 0 | — |

Every write that raised had the error above, and every write that
returned had its row.

So the statement most at risk is the first one a new connection makes,
which for a persona is the boot sweep. A connection that is already open
is hit far less often. With two other processes each opening every
100 ms it was not hit at all.

### What a failed statement costs

This part is read from the code. One thing in it was measured: an
episode write that fails stores no row.

- **The boot sweep.** `maybe_run_janitor`
  ([`finalize_close.py`](../../agents/persona_runtime/finalize_close.py))
  logs the warning, adds one to `agent.interactions.janitor.failed`, and
  restarts the five-minute cooldown as if the sweep had run. The boot
  sweep is there so that the boot catch-up, which runs next, reads a
  store the sweep has been over
  ([ISSUE-0198](ISSUE-0198-pending-summary-janitor-never-runs-without-a-tick.md)).
  A row the last process left at `[summary pending]`, with a close more
  than five minutes old, is marked. If a replayed close left it, the
  catch-up then derives its interaction again on this boot. When the
  sweep fails the row is not marked. The catch-up counts its interaction
  as already derived and skips it. The next sweep comes with the first
  event or tick five minutes or more later, and the interaction is
  derived again on the boot after that. One boot's recovery moves to the
  next boot.
- **The episode of a closed interaction**
  ([`close_path.py`](../../agents/persona_runtime/close_path.py)). The
  failure is caught and logged as `Failed to persist closed interaction
  for agent <id>`, and the function returns without the row. Nothing in
  the process tries the write again: the interaction has already left
  the list of open ones. Whether a later boot's catch-up replays it was
  not traced.
- **The episode of a single event**
  ([`episode_routing.py`](../../agents/persona_runtime/episode_routing.py)).
  Caught and logged as `Failed to store episode for agent <id>`. The
  loop goes on without the row, and does not try again.
- **Recall**
  ([`memory_context.py`](../../agents/persona_runtime/memory_context.py)).
  Caught and logged as `episodic recall failed, skipping`. That turn's
  prompt is built with no episodes.

Every one of these logs and carries on. None stops the process.

These four are examples, not the whole list. As read from the code, the
same tier is behind the summary update after a close, the count of an
episode's uses, a task agent's recall, and notes. Notes have a full-text
index of their own, `notes_fts`, built the same way as `episodes_fts`.
No statement on notes was run here.

### Who opens a store that others are using

- Under the shipped Docker Compose file each persona has a volume of its
  own for its store, and the task agents' containers mount none. No two
  containers share a store file, and one process opens its tiers one
  after another. Nothing here applies.
- Outside Compose the shipped `config/agents.yaml` puts all three
  personas on `data/memory.db`, a path relative to the working
  directory. The task agents and every agent's shared memory pool open
  that file too. Agents started together there make the check while
  their neighbours make their first statements.
- An agent restarted on its own, while the others run, makes its checks
  with no other start beside it. Its own first sweep is then safe: no
  start of one persona alone had the warning, in 30. The running agents'
  statements are exposed for that moment, at the rate of the harness's
  second row or below.

## Impact

Low, as proposed. At a rate of starts a deployment has, what was seen is
a wrong signal and a late recovery, and no lost row. A lost row is
possible all the same, and was seen under constant opens.

- An operator who starts personas together sees `Janitor sweep failed`
  and a count on `agent.interactions.janitor.failed`. The code calls
  that counter a signal of a lasting outage. Here nothing is out.
- The boot sweep that ISSUE-0198 added can be skipped at such a start.
  An interaction whose summary the last stop cut off is then recovered
  one boot later than that fix intends.
- An episode write that fails this way is a lost episode: no row is
  stored and nothing tries again. It was seen only under constant opens,
  in 1 write of 7 112 on a connection already open and in 29 first
  writes of 42 483 on new ones.
- A start is not read-only to its neighbours. Each one writes to the
  schema of a store that needed no change, and any statement on that
  store's episodes in another process can fail for it. The failure names
  the index, not the cause.
- One thing not seen: the check ends in `except Exception: return
  False`. A check that failed for any passing reason would turn
  full-text search off for the life of that process, with one warning
  (`FTS5 not available — falling back to LIKE-based queries`). It did
  not happen in the harness's 36 244 opens on `main`'s code, and no real
  start above logged that warning.

## Proposed fix / investigation path

Four options. None is chosen here. The first three take the check out
of the cause. They leave the other schema changes a start can make. The
fourth lives with the failure, whatever change it comes from. They can
be combined.

1. **Ask SQLite and leave the store alone.** The scratch copy's question
   (`sqlite_compileoption_used('ENABLE_FTS5')`) is one way: no failed
   sweep in 90 014 opens, no warning in 120 triple starts. *To prove:*
   that the answer is right on every build the project supports. A build
   that loads FTS5 as an extension may answer no to that question.
   SQLite can also list the modules it has loaded (`PRAGMA
   module_list`). On this machine both said yes.
2. **Keep the throwaway table, outside the store.** Create it in the
   connection's temporary schema, or on a connection to an in-memory
   database. *To prove:* that the store's schema is then left alone. A
   look with plain SQLite on this machine says so for the temporary
   schema: the check as shipped moved the store's schema counter from
   154 to 161, and the same table made in the temporary schema left it
   at 161.
3. **Test once for a store, not at every start.** Skip the check when
   the store already has `episodes_fts`. The first start on a new store
   then still changes the schema, which is the same start
   [ISSUE-0293](ISSUE-0293-two-agent-processes-opening-one-memory-store-race-its-migrations.md)'s
   race is at. *To prove:* what a build without FTS5 does with a store
   that has the table.
4. **Try the statement again.** Have the write helper
   ([`_write_boundary.py`](../../agents/memory/_write_boundary.py)) or
   the sweep's caller try once more on `SQLITE_SCHEMA`. It may also
   cover the schema changes a migration makes. A failed episode write
   stored no row in the run above. *To prove:* the same for the other
   writes, and that the read paths are covered too.

A test that fails today and needs no second process: read `PRAGMA
schema_version`, the store's schema counter, open a tier on a store that
already has its full-text tables, and read it again. Today the counter
moves, by 7 on this machine. With any of the first three options it
stays where it was.

## Notes

> 2026-12-07 — filed as an issue of its own at the maintainer's word.
> The warning was first seen in the review of
> [ISSUE-0293](ISSUE-0293-two-agent-processes-opening-one-memory-store-race-its-migrations.md)'s
> filing, which named it and said that the migration runner does not
> cause it. The severity is the filer's proposal and has not been ruled.
> The issue is not slotted into a version. It was measured on macOS
> only, not on Linux. Not measured at all: the Go orchestrator makes the same kind of
> check on its own channel store (`fts5Available`, with a throwaway
> `_fts5_probe`, in
> [`sqlite_messages_fts_migration.go`](../../internal/channels/sqlite_messages_fts_migration.go)).
> One orchestrator process opens that file.

> 2026-12-07 — a review round: two Low findings and four Info, all
> answered here. The reviewer's own runs agreed with the cause and the
> counts. This issue and ISSUE-0293 now link each other's files, and
> ISSUE-0293 no longer says that the warning has no issue of its own.
> Impact said "not a loss". It now says what a failed episode write
> costs, with a run made for the round: the first-write table above. The
> statements listed as exposed are said to be examples, and `notes_fts`
> is named. The cause is said to be wider than the check, with a run in
> plain SQLite. The summary line says "can fail". The order of the runs
> is claimed only as far as the kept run log records it.
