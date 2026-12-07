# ISSUE-0293 — the filing's log: its first measurement, its notes and its review (record)

**Companion to**: [ISSUE-0293](ISSUE-0293-two-agent-processes-opening-one-memory-store-race-its-migrations.md)
· [the measurements that stand](ISSUE-0293-design-record.md)
**Covers**: the first measurement as it was filed, how the later one differs, the filing's dated notes, and a review round with what was done about each finding
**Fix**: none yet; a fix's own notes belong here when there is one

Split out on 2026-12-07, when a review round's fixes would have taken
both the issue and its record of measurements past the 3 000-word limit.
Splitting rather than trimming follows the precedent of
[ISSUE-0291's log](ISSUE-0291-retirement-build-log.md), where dated
notes also moved whole. The issue keeps the finding, the options and the
note that says how it was filed. The
[record](ISSUE-0293-design-record.md) keeps the counts that stand. This
file keeps what came before them and how the filing changed.

The first two sections are moved whole from the record, and the two
notes after them whole from the issue's Notes. In the notes, "above" is
the issue's text, and "the record" held both measurements until this
split.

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

## The filing's notes after the first

Moved whole from the issue's Notes, where the first note stays.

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

> 2026-12-07 — brought onto `main` at `d439834d`, after ISSUE-0292's
> filing merged there. The issue's first note called that filing a
> second draft and linked only its pull request. It now links
> [ISSUE-0292](ISSUE-0292-memory-store-newer-than-its-build-is-opened-not-refused.md)'s
> file. Nothing else in the text changed.

> 2026-12-07 — the janitor's warning is filed as
> [ISSUE-0294](ISSUE-0294-full-text-check-at-agent-start-changes-the-store-schema.md),
> at the maintainer's word. Its cause is the check for full-text search
> that every agent start makes in the store, not the migration runner.
> Three places now point there: the issue's sentence that the warning
> had no issue of its own; the record's, on what was not run; and the
> F-3 row below.

## Review round 1, 2026-12-06 and 2026-12-07

An independent review read the filing as it stood once the changelog's
passage had been corrected: the issue, the record and that passage. It
found no count that differed from the run behind it, and ten things to
put right, four of them Low and six Info. The runs made to check them
are the fourth section of the [record](ISSUE-0293-design-record.md).

| Finding | Severity | What it said | What was done |
|---|---|---|---|
| F-1 | Low | The third option does not work as worded: straight after its error the loser can still read the old version, because the winner is still migrating. | Fixed. The option now asks for a wait with an end, or a few tries, and has a second thing to prove. |
| F-2 | Low | The issue listed the comment at the top of `agents/memory/_migration_trust_columns.py` among texts that a fix brings into line. Its sentence about the shipped configuration is wrong already, for a store behind version 20. | Fixed in the issue, in Context and under the options. The comment itself stands: it is code, and the filing changes none. |
| F-3 | Low | Personas started together sometimes log `Janitor sweep failed`, which the filing did not name and no option removes. | Fixed. The issue names it among the things beside the runner, and the record has the counts. It had no issue of its own then, and is ISSUE-0294 now. |
| F-4 | Low | "Started alone in an empty folder" was a folder that held an empty `data/`. | Fixed, with what a folder with no `data/` gives. |
| F-5 | Info | In the changelog's passage, "one of two things" and the cause named in the memory's line hold for the shipped config only. | Fixed: the passage says "with the shipped config". |
| F-6 | Info | Two sentences of the record said always where the runs say usually: which error comes from version 19, and that no trial passed without a failure. | Fixed, both. |
| F-7 | Info | The record did not say which store each run used. | Fixed, and it showed a gap: every store had been made by the migration runner alone. Runs on a store that `v0.3.16`'s own agents made are now in the record, and the issue's counts take them in. |
| F-8 | Info | The first option, as worded, takes the write lock at every open, pending migration or not. | Fixed: one more line under what the option must prove. |
| F-9 | Info | The record's file name ends `-design-record`, which `scripts/issues.py` describes as the record of a resolved issue's fix. | Noted, and the name stands. A kind of its own would be a change to that script, which is code. |
| F-10 | Info | The front-matter summary ran to five sentences where one line is asked for. The changelog gave the rate for two personas only, and the shipped config has three. | Fixed: the summary is one sentence, and the passage gives the count for three personas too. |

The fixes took the issue and the record past where a file should be
split, so this log was made, as its opening says. The issue's counts for
a `v0.3.16` store changed with F-7: an exit in 25 double starts of 110,
where the notes above say 12 of 50.

> 2026-12-07 — [ISSUE-0292](ISSUE-0292-memory-store-newer-than-its-build-is-opened-not-refused.md) was ruled: an agent build is to refuse
> a memory store newer than itself, by a fix that merges before
> v0.4.0's release gate starts. That fix changes the function this
> issue is about, `_apply_pending_migrations`. Whether the two fixes
> share a pull request was left undecided. This issue's own severity
> and slot are still not ruled.
