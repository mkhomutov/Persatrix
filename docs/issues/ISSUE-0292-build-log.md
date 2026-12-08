# ISSUE-0292 — the filing's log: what other documents said, its later notes, the ruling's review, and the fix with its review (record)

**Companion to**: [ISSUE-0292](ISSUE-0292-memory-store-newer-than-its-build-is-opened-not-refused.md)
**Covers**: what other documents said when the issue was filed, the filing's later dated notes, the review of the ruling's record with what was done about each finding, and the fix
**Fix**: [#1172](https://github.com/mkhomutov/Persatrix/pull/1172), recorded in [the last section](#the-fix-2026-12-07)

Split out on 2026-12-07, when the note that records the maintainer's
ruling took the issue past the point where a file should be split,
about 2 900 words. Splitting rather than trimming follows the precedent
of [ISSUE-0293's log](ISSUE-0293-build-log.md), where a section and
dated notes also moved whole. The issue keeps the finding, the runs,
the proposed fix, the note that says how it was filed, and the ruling.

The first section is moved whole from the issue's Context, and the two
notes after it whole from the issue's Notes. In them, "above" is the
issue's text.

## What other documents said when the issue was filed

Moved whole. It describes the documents as they stood on 2026-12-06.
The ruling of 2026-12-07 reworded the plan's box and added a dated
correction to each of the two released notes. The template and the
release cycle are as they were.

Other documents still read as if every store refused:

- The [v0.4.0 plan](../v0.4.0-plan.md)'s tag-PR checklist has the box
  "Migration gate in the report's Final Pre-Tag Verification: a
  `v0.3.16` store opened by this build and the downgrade refused". Its
  own Upgrade Note 1 says an older agent build fails on a migrated
  memory store, so the plan says both.
- The [version plan template](../templates/VERSION_PLAN_TEMPLATE.md) has
  the same box, and the
  [release cycle](../methodology/release-cycle.md) asks for "the older
  build refusing the migrated store".
- Two released notes in the [changelog](../../CHANGELOG.md) say it to
  operators. The `[0.3.12]` Upgrade Notes, for a release that migrated
  both stores: "a migrated store refuses to open under an older
  binary". The `[0.3.15]` notes: a store at "persona-memory 19" under a
  v0.3.14 binary "meets a `user_version` from the future". The memory
  store keeps its version in a table, not in `user_version`, and
  `v0.3.14` opened a store at 20 with no error, as above.

What they say holds for the channels store and the accounts store. For
a memory store the downgrade is not refused. The
[v0.3.12 report](../manual-tests/v0.3.12-execution-report.md) shows the
split: its migration gate proved the refusal on the channels store, and
for the memory store it proved the upgrade only. v0.4.0 migrates the
memory store too, so whoever ticks its box meets the same split.

## Notes moved from the issue

> 2026-12-06 — #1166 merged the same day, before this issue did, and
> ISSUE-0291 is resolved. The text above was brought up to date: the
> runner's table and the older-build runs were made again on `main`
> with migration 21 in it, with the same results, and what was first
> taken from that pull request's description is now cited from the
> changelog's Upgrade Notes row and the plan's Upgrade Note 1.
>
> 2026-12-07 — the two runs of the real `v0.3.16` process were added:
> the one on a store with the version column renamed, and the one that
> takes direct messages on a store at 21, with its run on a store at
> 20 beside it.

## The review of the ruling's record, 2026-12-07

The ruling was written down by
[#1171](https://github.com/mkhomutov/Persatrix/pull/1171). It was
reviewed once before merge, by a reviewer who had not seen it written.
Every fact the text added held. The ten findings were about how the
ruling is recorded, and about wording.

| # | Severity | Finding | What was done |
|---|----------|---------|---------------|
| F-1 | Medium | The tag PR's box cannot be ticked without the fix, so the tag waits for a fix the same text called unslotted, and no sequencing amendment says so. The commit message gave "unslotted" as ruled where the note gave it as the drafter's reading. | Fixed in the note: what was ruled and what is the drafter's reading are two paragraphs, and the second says the fix gates the tag, scopes nothing and waits for an amendment to ratify it. The amendment itself is not written. |
| F-2 | Medium | The rule that the fix merges before the release gate was not where whoever starts the gate reads it. | Fixed: a box in the plan's list for the pull request that runs the gate, and a sentence in the assistants' shared instructions. |
| F-3 | Low | The correction on the `[0.3.15]` note could be read as "going back is fine for a memory store". It said "binary" where the run used the memory classes, and "version 20" where that release shipped 19. | Fixed: reworded, and it says going back is still not supported. |
| F-4 | Low | "No build has refused", in the correction on the `[0.3.12]` note, goes stale once the fix lands. | Fixed: "No release up to v0.3.16". |
| F-5 | Low | The issue passed its split point, at 2 914 words. | Fixed: this log. |
| F-6 | Low | The plan is over its word cap on an allowlist entry whose stated reason covers the trust score's lines only. | Fixed as far as a comment can: the entry's comment names these lines and says no ruling covers them yet. |
| F-7 | Low | The box's last clause did not say which agent the gate shows refusing. | Fixed: a persona, on a store marked newer. |
| F-8 | Low | The pull request's title said the store "is refused". | Fixed: "is to be refused". |
| F-9 | Info | "True from the next release on" holds only if the fix ships in v0.4.0. | Fixed: "once the fix has shipped". |
| F-10 | Info | Sentences above the note read as current and were not. ISSUE-0293 had no pointer to the point left undecided about it. | Fixed: the section on other documents moved here, three sentences say they were ruled on, and ISSUE-0293's log has a note. |

The reviewer's own run, repeated by a second reader: the memory classes
of `v0.3.14` opened a store at version 19 and one at version 20 with no
error, the store's version unchanged and its `user_version` 0.

Not checked by anyone: the Go refusal as a run (it was read), writes by
an older build on a newer store, and the published release pages.

## The fix, 2026-12-07

Built by [#1172](https://github.com/mkhomutov/Persatrix/pull/1172), in a pull request of its own, as ruled. Whether it
should share one with
[ISSUE-0293](ISSUE-0293-two-agent-processes-opening-one-memory-store-race-its-migrations.md)'s
fix was left undecided, so the two are kept apart.

**What was built.** `_apply_pending_migrations`
(`agents/memory/migrations.py`) compares the version it has just read
with the last version in the build's list. A store that is ahead raises
`MemoryStoreNewerThanBuildError` before any migration is looked at:
`memory store is at schema version 22, newer than this build supports
(21); downgrade unsupported`. No other code changed. A persona's exit,
a pool's drop and a task agent's carrying on are what any failed open
already did, and each was proved for this error and left as it was.

**Tests first.** Two new test files hold 30 tests. Against `main` at
`605d3273`, 18 failed and 12 passed: those that check a store which
should open, and the one that checks the thread check itself. With the
fix all 30 pass. They cover the runner, each of the
four tiers, a shared pool and its start, a task agent's memory store and
its server, a persona's start and exit, and the real process
(`python -m agents.server`), which has to end by itself with status 1.
A refused store is compared before and after: the bytes of its file,
its schema, its version list and its rows. One test shows that the
build's version is the last in its own list: with the list cut at 20, a
store at 21 that nothing marked is refused.

Eighteen changes that break the fix, or the paths behind it, were each
made in a copy of the code, and each failed at least one test: the
comparison skipped, `>=` in its place, an off-by-one, a fixed number or
the list's first version in place of its last, the two versions swapped, a row or a
table added before the refusal, the error shown as two numbers, the
refusal swallowed by the runner's wrapper or by one of the four tiers,
a refused pool kept or made fatal, a refused persona passed over, and a
refused task agent made fatal.

**What the real process showed and the tests had not.** An agent's log
line does not print an error's text, or where it was raised. It prints
the error as Python shows an object
([ISSUE-0279](ISSUE-0279-agent-json-log-line-carries-no-traceback.md)).
The first draft of the error held its two versions and made the
sentence when asked for its text, so the real log read
`MemoryStoreNewerThanBuildError(22, 21)`. Every test passed, because a
test reads the error's text. The sentence is now what the error is
made from, a test pins what a log line shows, and the real-process test
reads the log lines.

**The real process.** Run with `config/agents.yaml` as shipped, the
offline model and no orchestrator. Each store was made by one start and
stop of a real agent on an empty folder, then copied for each run. A
store "marked" ahead has one more row in `schema_version`.

| Build | Agent | Store | What happened |
|---|---|---|---|
| `main` at `605d3273` | persona `ember-owl` | a persona's store marked 22 | Started, and its health check answered `SERVING`. No line about the version. The store's file changed. |
| the fix | persona `ember-owl` | the same, marked 22 | Ended by itself in under a second, exit status 1. Two ERROR lines name both versions. The shared pool's connection met the refusal first, and the pool was dropped. The persona's own memory met it next, at its episodic tier, and the process stopped. The store's file was the same, byte for byte. |
| the fix | persona `ember-owl` | marked 100 | The same; the lines name 100 and 21. |
| the fix | task agent `planner` | a task agent's store marked 22 | One ERROR line, for the shared pool, names both versions. The health check answered `SERVING`. On SIGTERM it ended with status 0. The file was the same. |
| the fix | `planner` with a memory store of its own (two lines added to the config) | marked 22 | Two ERROR lines: the pool's, and `Failed to init memory for task agent planner`. `SERVING`; status 0 on SIGTERM, in three runs of three. The file was the same. |
| the fix | each of the three above | at 21 | Started, `SERVING`, no ERROR line, status 0 on SIGTERM. |
| the fix | persona `ember-owl` | the store `v0.3.16`'s persona made, at 19 | Started, and took the store to 21. |
| `v0.3.16` | persona `ember-owl` | the fix's store at 21, not marked | Not refused, since `v0.3.16` has no check: up and `SERVING` with its memory not open, as the changelog's row for migration 21 records. |

**Seen, and left as it was.**

- A task agent's own memory store that fails to open is not closed by
  the code. Nothing holds it afterwards, so Python frees it, and the
  database library CI pins (aiosqlite 0.22.1) ends the connection's
  thread when that happens. The process ended on SIGTERM in every run.
  The package also accepts older releases of the library; whether they
  do the same was not checked. No shipped task agent has such a store.
- The tests' shared setup makes database threads daemons, so that a
  leaked connection cannot hang a test run. A check that "no thread
  which is not a daemon is left" therefore passes whatever a test left
  open. The new tests tell a database thread by the function it runs,
  and one test shows that this sees an open connection. The older check
  in `test_persona_without_memory_stops_the_agent.py` is unchanged; the
  real-process test in that file is what guards the exit.
- The process's last line, `Agent <id> cannot open its memory; the
  agent process is stopping`, does not repeat the cause. The ERROR line
  above it does.
- The copy of a log line that is shipped to the orchestrator carries no
  error at all, by ISSUE-0279's finding, which was not run again here.
  So the two versions are in the agent's own output.

**ISSUE-0293's first option** moves where the version is read: under
the store's write lock, or once without the lock and again under it
when a migration is pending. The comparison has to follow each read of
the version. That is one more line in that fix, and nothing here stands
in its way. In the second form a refused store never takes the write
lock, because nothing is pending on a store that is ahead. A refused
store is also not reached by the full-text check of
[ISSUE-0294](ISSUE-0294-full-text-check-at-agent-start-changes-the-store-schema.md),
which runs after the migrations.

**Documents.** The changelog has the fix and an Upgrade Notes row, and
its row for migration 21 no longer says that no build refuses. The
v0.4.0 plan gained no words: its Upgrade Note 1 speaks of builds from
before the trust score's retirement, which have no check, and is still
true. No box of its release checklist is ticked: the gate has not run.

**Not checked**: a container and its restart under Docker Compose; a
store that agents on two builds have open at once; Python 3.11 and
Linux beyond what CI runs; the orchestrator's copy of the log; the Go
stores, which this change does not touch.
