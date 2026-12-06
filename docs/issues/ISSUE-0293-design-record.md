# ISSUE-0293 — the measurements behind the finding (record)

**Companion to**: [ISSUE-0293](ISSUE-0293-two-agent-processes-opening-one-memory-store-race-its-migrations.md)
**Covers**: what two agent processes starting on one memory store did, measured twice on 2026-12-06 and once more for the changelog's passage, and how the measurements differ
**Fix**: none yet; the issue gives three options and chooses none

Split out of [ISSUE-0293](ISSUE-0293-two-agent-processes-opening-one-memory-store-race-its-migrations.md)
on 2026-12-06, when a second measurement would have taken the issue past
its 3 000-word limit. Splitting rather than trimming follows the
precedent of [ISSUE-0180](ISSUE-0180-design-record.md), whose record
also holds measurements. No fix is designed yet. This file holds what a
choice among the issue's three options would rest on, and the fix's own
record belongs here when there is one.

The issue's Context says how the runner works and who opens a store.
Its words are used here: a *start* is one process opening the store and
running the migrations, and the *loser* is the start that fails.

## Second measurement: `main` at `9f315983`

Made after [#1166](https://github.com/mkhomutov/Persatrix/pull/1166)
merged and put migration 21 on `main`. The issue's own counts are these:
on 2026-12-06, on `main` at `9f315983`, whose list of migrations ends at
version 21, with Python 3.12.13 and SQLite 3.50.4 on macOS. A store "at version N" was made by this build with its list cut
at N, and held one row in each table that takes a plain row.

*Two processes, held at a barrier, each then opening the store as a tier
does:* connect, switch to write-ahead logging, call the runner. **One
start failed in every trial of every row.** A store was *compared* by
setting its every table and row against one that a single start had
migrated.

| The store at the start | Trials | Stores compared | The same |
|---|---|---|---|
| Version 19, as `v0.3.15` and `v0.3.16` leave it | 62 | 50 | 50 |
| Version 20, where `main` stood before migration 21 | 62 | 50 | 50 |
| Version 3, as `v0.2.0` leaves it | 262 | 250 | 248 |
| Versions 4, 6, 8, 12, 14, 15 and 17, the other versions a release ended at | 62 each | 50 each | all |
| Versions 1, 2, 5, 7, 9, 13, 16 and 18 | 22 each | 10 each | all |
| Version 10 | 162 | 150 | 13 |
| Version 11 | 162 | 150 | 14 |
| No file: a new store | 62 | none | |

In the 12 trials of each row where it was read, the store ended recorded
at version 21, in 21 version rows, and passed SQLite's integrity check.
One more start then succeeded, there and after each of the 400 trials
classified below.

From version 19 the error was `table commitments already exists`, and
from version 20 the version row's `UNIQUE constraint failed`. Older
stores also gave `duplicate column name: …`, `table facts already
exists`, `no such column: agent_id`, `no such column: trust_score`, `no
such table: relationships_new` and `table relationships_new already
exists`.

*A new store fails earlier.* In 60 of the 62 trials the loser got
`database is locked` at once, with no five-second wait, from the tier's
own switch to write-ahead logging (`PRAGMA journal_mode=WAL` in
`agents/memory/episodic.py`), before the runner is called. The other 2
failed in the runner.

*Where a store ends different, a table rebuild lost the race.*
Migrations 4, 11 and 12 rebuild `relationships`. They make a staging
table, `relationships_new`, copy the rows, drop the old table and rename
the new one (`agents/memory/_migration_handlers.py`,
`agents/memory/_migration_principal.py`,
`agents/memory/_migration_epoch.py`). Each first asks whether the
rebuild is still needed, with no lock held. The slower process hears
yes, then waits for the lock while the faster one goes on. How the store
ended was classified in 200 trials from version 3 and 100 each from
versions 10 and 11:

| The store at the start | The same | An empty `relationships_new` kept | Columns of `relationships` lost |
|---|---|---|---|
| Version 3 | 199 | 1 | 0 |
| Version 10 | 6 | 83 | 11: `epoch_id` and `identity` |
| Version 11 | 10 | 73 | 17: `identity` |

- *A leftover table.* The slower process makes its staging table. Then
  its copy fails, because the faster one has changed a column the copy
  names: `no such column: agent_id` from version 3, `no such column:
  trust_score` from versions 10 and 11. The runner rolls the failed
  migration back, but the staging table was made outside a transaction
  and stays. It is empty and nothing reads it. On the one such store
  that was tried, every relationship call worked.
- *Columns lost.* The slower process's copy goes through. It rebuilds
  the finished table to the older shape and commits. Only then does its
  version row fail, with the same `UNIQUE constraint failed` as a
  harmless loss. The store is recorded at version 21, passes the
  integrity check and keeps its row. The tiers opened such a store with
  no error. Then relationship calls failed: from version 10 every one
  that was tried, reads and writes alike (`no such column: epoch_id`),
  and from version 11 the reads and writes of a person's identity (`no
  such column: identity`).

As read from the code, columns are lost only when the rebuild is the
*first* pending migration and its copy still fits the finished table.
The loser stops at its first error, so the two processes work side by
side only inside that one migration. No release ended at version 10 or
11, as read from each tag's list of migrations from `v0.2.0` on. `main`
did, for about two days at the end of May 2026, between `v0.3.4` and
`v0.3.5`. Migration 4 is the first pending one for a `v0.2.0` store, at
version 3. Its copy names columns that the faster rebuild has renamed,
so it cannot go through. That is a reading of the code and 250 compared
trials, not a proof.

*The real agent process.* `python -m agents.server` was started from a
folder that held the shipped config and the store. No orchestrator was
running, and the model provider was the offline one. The processes were
started one straight after another, with nothing to line them up.

| Started together | The store | Trials | A persona's process exited with status 1 | Pools were dropped and nothing exited |
|---|---|---|---|---|
| `ember-owl`, `iron-fox` | version 19 | 30 | 10 | 20 |
| `ember-owl`, `iron-fox` | version 20 | 30 | 0 | 30 |
| `ember-owl`, `iron-fox` | no file | 30 | 29 | 1 |
| All three personas | version 19 | 20 | 15 | 5 |
| `planner`, `code-reviewer` | version 19 | 20 | 0 | 20 |
| `ember-owl`, `iron-fox`, the config's pool taken out | version 19 | 30 | 30 | 0 |
| `ember-owl`, `iron-fox`, the config's pool taken out | version 20 | 30 | 30 | 0 |

No trial passed without a failure. Of two processes one lost, except in
3 of the 20 pool-only trials from version 19, where both dropped their
pool. Of three personas two lost in every trial, and in 7 both exited.
The store ended at version 21 and passed the integrity check in all 190
trials. Six affected agents were then started again, alone, on the store
their trial left. Each stayed up, with its pool and its memory open and
no error logged.

Every process that exited with the pool in its config had lost twice:
its pool's connection, then its own tier's. From version 19 two
migrations are pending, 20 and 21, and each is a place to lose. From
version 20 one is pending, and no persona exited.

Not measured: the old stores were made by this build, not by the old
releases. Everything ran on one machine, on macOS, and nothing in a
container or on Linux. No run had an orchestrator, a pool in use, or a
migration slow enough to outlast the five-second wait.

## Third: a store made by `v0.3.16` itself, and a restart beside the winner

Made on 2026-12-06 on `main` at `9f315983`, for the changelog's passage
"Agents that share one store file".

- **The store.** The `v0.3.16` release's own migration runner, run from
  the tag's code, made a store at version 19. With one row in each table
  that takes a plain row, it was the same as the store this build makes
  with its list cut at 19: every table and every row. So the counts
  above for version 19 are counts for a `v0.3.16` store. The other old
  stores were still made by this build only.
- **Two personas started together on it, 20 times**, with the shipped
  config, as in the second measurement. In 15 one process dropped its
  pool and stayed up. In 2 one process exited with status 1. In 3 both
  dropped their pool. With the second measurement's 30 trials that is an
  exit in 12 of 50, and both pools dropped in 6 of 50. The rate moves
  from run to run: 10 of 30, then 2 of 20.
- **The loser started again while the winner was still running**, in the
  17 trials with one loser. Each time it came up with its pool and its
  memory open and no error logged, the winner stayed up and logged no
  error, and the store ended at version 21 and passed the integrity
  check. The second measurement's six restarts were made with no other
  agent running.

## First measurement: `main` at `46da715c`

Made for the filing, before migration 21 was on `main`. It is moved
whole, as it stood in the issue's Context when the issue was filed. Its
"this build" is `46da715c`.

Measured on 2026-12-06 on `main` at `46da715c`, whose list of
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

The filing also ran the head of #1166 as it then stood, `20a55794`,
whose list ended at version 21. From version 20 one start failed in 60
trials of 60, on the version row wherever the error was recorded, and
the 30 stores compared came out the same. The second measurement's rows
for version 20 take the place of those runs.

## How the two differ

- **From version 19 two migrations are pending now, where one was.** A
  start failed in every barrier trial, where it had in 100 of 112. In
  the real process a persona exited in 10 double starts of 30, where it
  had in 1 of 30: a process can now lose once on each migration.
- **From versions 10 and 11 the usual end is a leftover table, where it
  was lost columns.** The loser's copy names `trust_score`, and
  migration 21 has dropped that column by the time the copy runs. To
  check that the code and not the day made the difference, `46da715c`
  was run again alongside: 50 trials from each version gave lost columns
  in 44 and 45, no leftover table, and the same store in 6 and 5.
- **The leftover table from version 3 is not new.** The first
  measurement compared 50 stores from version 3 and did not meet it. Run
  again for 200 trials, `46da715c` gave it once, as `9f315983` did in
  200. The loser's error was `no such column: agent_id` both times.
