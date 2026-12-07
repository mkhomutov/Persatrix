# ISSUE-0293 — the measurements behind the finding (record)

**Companion to**: [ISSUE-0293](ISSUE-0293-two-agent-processes-opening-one-memory-store-race-its-migrations.md)
· [the filing's log](ISSUE-0293-build-log.md)
**Covers**: what two agent processes starting on one memory store did, in the measurements that stand: the second of 2026-12-06, one for the changelog's passage, and one for a review round
**Fix**: none yet; the issue gives three options and chooses none

Split out of [ISSUE-0293](ISSUE-0293-two-agent-processes-opening-one-memory-store-race-its-migrations.md)
on 2026-12-06, when a second measurement would have taken the issue past
its 3 000-word limit. Splitting rather than trimming follows the
precedent of [ISSUE-0180](ISSUE-0180-design-record.md), whose record
also holds measurements. No fix is designed yet. This file holds what a
choice among the issue's three options would rest on, and the fix's own
record belongs here when there is one. On 2026-12-07 the first
measurement, made before migration 21 was on `main`, moved on to the
[log](ISSUE-0293-build-log.md) with the account of how it differs, to
make room for a review round's runs.

The issue's Context says how the runner works and who opens a store.
Its words are used here: a *start* is one process opening the store and
running the migrations, and the *loser* is the start that fails.

## Second measurement: `main` at `9f315983`

Made after [#1166](https://github.com/mkhomutov/Persatrix/pull/1166)
merged and put migration 21 on `main`. The issue's own counts are these:
on 2026-12-06, on `main` at `9f315983`, whose list of migrations ends at
version 21, with Python 3.12.13 and SQLite 3.50.4 on macOS.

*Which store.* A store "at version N" was made by this build's
migration runner with its list cut at N. A store that was compared or
classified held one row in each table that takes a plain row. The other
barrier trials' stores and the real process's held no rows. The runner
alone made each, so none had full-text tables: an agent's episodic tier
adds those when it opens, and a store that an agent has run on holds
them. Runs on stores that agents made are in the fourth section.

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

From version 19 the error was `table commitments already exists` in
each of the 12 trials where it was read, and from version 20 the version
row's `UNIQUE constraint failed`. From version 19 the version row's
error comes too, less often: in 16 failed starts of 150 in a later run,
and in 15 of the real process's 33 pool lines below. Older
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

No trial of these passed without a failure. A double start can pass
clean, when one process has finished before the other reads the
version: the first measurement, in the log, had 4 such trials of 50, and
the review's own run on this commit had 2 of 20 from version 20. Of two
processes one lost, except in 3 of the 20 pool-only trials from version
19, where both dropped their pool. Of three personas two lost in every
trial, and in 7 both exited.
The store ended at version 21 and passed the integrity check in all 190
trials. Six affected agents were then started again, alone, on the store
their trial left. Each stayed up, with its pool and its memory open and
no error logged.

Every process that exited with the pool in its config had lost twice:
its pool's connection, then its own tier's. From version 19 two
migrations are pending, 20 and 21, and each is a place to lose. From
version 20 one is pending, and no persona exited.

Not measured in these runs: the old stores were made by this build's
runner, not by the old releases. The next two sections add stores that
`v0.3.16` made. Everything ran on one machine, on macOS, and nothing in
a container or on Linux. No run had an orchestrator, a pool in use, or a
migration slow enough to outlast the five-second wait.

## Third: a store made by `v0.3.16` itself, and a restart beside the winner

Made on 2026-12-06 on `main` at `9f315983`, for the changelog's passage
"Agents that share one store file".

- **The store.** The `v0.3.16` release's own migration runner, run from
  the tag's code, made a store at version 19. With one row in each table
  that takes a plain row, it was the same as the store this build makes
  with its list cut at 19: every table and every row. So the counts
  above for version 19 are counts for a store that `v0.3.16`'s runner
  makes. A store its agents have run on holds more, and the fourth
  section has runs on one. The other old stores were still made by this
  build only.
- **Two personas started together on it, 20 times**, on a copy with no
  rows, with the shipped config, as in the second measurement. In 15 one
  process dropped its pool and stayed up. In 2 one process exited with
  status 1. In 3 both dropped their pool. With the second measurement's 30 trials that is an
  exit in 12 of 50, and both pools dropped in 6 of 50. The rate moves
  from run to run: 10 of 30, then 2 of 20.
- **The loser started again while the winner was still running**, in the
  17 trials with one loser. Each time it came up with its pool and its
  memory open and no error logged, the winner stayed up and logged no
  error, and the store ended at version 21 and passed the integrity
  check. The second measurement's six restarts were made with no other
  agent running.

## Fourth: stores that agents made, and what a review round asked

Made on 2026-12-06 and 2026-12-07 on `main` at `9f315983`, for the
findings of a review of the filing. The
[log](ISSUE-0293-build-log.md) lists them.

**A store that `v0.3.16`'s own agents made.** The three personas were
started one at a time from the tag's code and config, each stopped
before the next. The store they left was at version 19 and held the
full-text tables, three rows of agent state and five relationships.

- *Two processes at a barrier.* One start failed in 50 trials of 50, and
  all 50 stores ended the same as a single start's.
- *The real agent process*, as in the second measurement:

| Started together | The store, at version 19 unless it says | Trials | A persona's process exited with status 1 | Pools were dropped and nothing exited |
|---|---|---|---|---|
| `ember-owl`, `iron-fox` | made by `v0.3.16`'s agents | 30 | 4 | 26 |
| All three personas | made by `v0.3.16`'s agents | 20 | 10 | 10 |
| `ember-owl`, `iron-fox` | made by `v0.3.16`'s runner, one row a table | 30 | 9 | 21 |
| All three personas | made by `v0.3.16`'s runner, one row a table | 20 | 9 | 11 |
| `ember-owl`, `iron-fox` | version 20, made by this build's runner, no rows | 30 | 0 | 30 |

Over every run on a version-19 store, one of two personas exited in 25
double starts of 110: by run 10 of 30, 2 of 20, 9 of 30 and 4 of 30. Of
three personas at least one exited in 34 of 60: 15, 9 and 10 of 20. No
trial in the table passed without a failure, and every store ended at
version 21 and passed the integrity check. On a version-19 store with
the shipped config, the cause named in a memory's line was the version
row's `UNIQUE constraint failed` every time, in 71 lines. With the pool
taken out of the config it was `table commitments already exists` in 23
lines of 30.

**What the loser reads if it looks again**, which is the issue's third
option. Two processes at a barrier. The loser read the version on its
own connection straight after the runner's error, then every 10 ms.

| The store, at version 19 | Failed starts | First read 19 | First read 20 | First read 21 |
|---|---|---|---|---|
| Made by this build's runner, no rows | 100 | 9 | 2 | 89 |
| Made by `v0.3.16`'s agents | 50 | 7 | 1 | 42 |

All 150 read 21 within 13 ms. From version 20, 50 of 50 read 21 at once.
The review's own run read a version below 21 in 13 of 20, and 21 every
time 0.05 s later. The winner had little left to run on these stores. A
store with many rows in `relationships` gives it more, and that was not
run.

**A warning that the runner does not cause.** When a persona's memory
opens, the persona sweeps for interactions stuck half-closed. Started
together with another persona on one store, it sometimes logged `Janitor
sweep failed for agent <id>` at WARN level, caused by
`OperationalError('vtable constructor failed: episodes_fts')`.

| Started together | The store | Trials | Trials with the warning |
|---|---|---|---|
| All three personas | version 21, made by this build's agents | 60 | 11 |
| All three personas | version 21, made by this build's runner, one row a table | 85 | 19 |
| All three personas | version 19, made by `v0.3.16`'s agents | 20 | 1 |
| `ember-owl`, `iron-fox` | version 20, made by this build's runner, no rows | 30 | 3 |

No migration was pending in the first two rows, and nothing else failed
in them. The warning did not come in the other 80 trials of the table
above or in the 190 real-process trials of the second measurement. As
read from `maybe_run_janitor` in
`agents/persona_runtime/finalize_close.py`, the failed sweep is logged,
counted and passed over, and the next sweep is at least five minutes
away. Whether a statement that is not passed
over, such as a write of an episode, can fail the same way was not run
for this record. It was run on 2026-12-07 for
[ISSUE-0294](ISSUE-0294-full-text-check-at-agent-start-changes-the-store-schema.md),
which has the warning's cause: a write of an episode can fail the same
way.

**One task agent alone.** `planner`, three starts in a folder that held
the config and an empty `data/`: the store was made and migrated to
version 21, and nothing failed. Three starts with no `data/` folder: the
pool did not open (`unable to open database file`), the process stayed
up, and neither a folder nor a store was made.

Not measured, as before: Linux or a container, an orchestrator running,
a pool in use, a migration slow enough to outlast the five-second wait.
The review restarted two losers at the same moment, 11 times, and both
came up with no error each time; that was not run again here.
