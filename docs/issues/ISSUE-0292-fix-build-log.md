# ISSUE-0292 — the fix and its review (record)

**Companion to**: [ISSUE-0292](ISSUE-0292-memory-store-newer-than-its-build-is-opened-not-refused.md)
**Covers**: what the fix built, the runs that prove it, and its review with what was done about each finding
**Fix**: [#1172](https://github.com/mkhomutov/Persatrix/pull/1172)
**Earlier**: [the filing's log](ISSUE-0292-build-log.md), which holds the filing's notes and the review of the ruling's record

Split out on 2026-12-08, when the review of the fix took the filing's
log to 2 949 words, past the point where a file is split. The two
sections below moved whole.

## The fix, 2026-12-07

Built by [#1172](https://github.com/mkhomutov/Persatrix/pull/1172), in a pull request of its own, as ruled. Whether it
should share one with
[ISSUE-0293](ISSUE-0293-two-agent-processes-opening-one-memory-store-race-its-migrations.md)'s
fix was left undecided, so the two are kept apart. This section is the
fix as it was built on 2026-12-07. Its review, on 2026-12-08, changed
three things said here, each marked, and is in
[the next section](#the-review-of-the-fix-2026-12-08).

**What was built.** `_apply_pending_migrations`
(`agents/memory/migrations.py`) compares the version it has just read
with the last version in the build's list. A store that is ahead raises
`MemoryStoreNewerThanBuildError` before any migration is looked at:
`memory store is at schema version 22, newer than this build supports
(21); downgrade unsupported`. No other code changed, until the review
(F-2). A persona's exit,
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
refused task agent made fatal. The review showed what this list could
not see (F-1): a table or an index made *if missing* before the refusal
failed no test.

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
  the code (it is since the review, F-2). Nothing holds it afterwards, so Python frees it, and the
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

## The review of the fix, 2026-12-08

An independent review read the fix at `88fe2d28` and ran it. It found
the fix correct on every path, the real process included, and nothing
of high severity. Its eight findings, and what was done about each in
the same pull request, at `3f302148`:

| Finding | Severity | What it found | What was done |
|---|---|---|---|
| F-1 | Medium | The tests of "the store is left as it was" made their store with the code under test. A table or an index made *if missing* before the refusal was already in it, and failed no test | Fixed here. New tests open a file that holds the version list alone, made with a connection of their own. Each of those two changes now fails five tests |
| F-2 | Low | A tier that refused its store kept the connection it had opened, and a write through it went into the refused store. No shipped path reached it | Fixed here, tests first: 11 failed. Each of the four tiers closes a connection it opened when the migrations do not finish, and leaves alone one it was given |
| F-3 | Low | "Byte for byte" holds only for a store closed cleanly, in the write-ahead-log mode an agent keeps it in. Each tier turns that mode on before the check, and closing folds a waiting `-wal` file into the main file | Fixed here. The changelog and the runner's docstring say what is kept in every case, which is every table, row and version record, and tests pin that for both cases |
| F-4 | Low | The issue's closing date was a day behind | Fixed here: 2026-12-08, in the issue, the index and the ROADMAP. A merge on a later day needs it once more |
| F-5 | Info | One sentence read as if the release gate had started, and this log's title did not name the fix | Fixed here |
| F-6 | Info | The new test files were not formatted | Fixed here, in the new files only |
| F-7 | Info | A version list of another shape, with its version kept as text, fails with a bare `TypeError` that names no version, as before the fix | Noted, no change. No build made such a store |
| F-8 | Info | 969 lines against a guidance of 500; tests and code share a commit, so "tests first" rests on the run against `main`, which the review repeated | Noted, no change. The fixes above add to the size |

**After the fixes** there are 60 tests in three files, and 35 changes
that break the fix or the paths behind it, each of which fails at least
one test. The real process was run again, since the tiers changed:
every row of the table above came out as before.

**Found by CI on those fixes.** One run of one test failed, on Python
3.11: the check that a refused tier's database thread is gone found it
still alive. The check looked too soon. A connection's close returns
when its thread has answered, and the thread ends a moment later. The
check now gives a new thread up to two seconds to end, in every test
that uses it; a connection left open still fails it, since its thread
waits for work and does not end. With each thread's end slowed by 5 ms,
17 tests failed with the old check and none with the new. The tests the
fix was first built with had the same check, and had passed by luck.

**Reviewed by no one but its author**: the tiers' change and the new
tests, which are the answer to the review and came after it.

**Still not checked**, by the fix or its review: a container's restart
under Docker Compose; a store that two builds hold open; a database
library older than the one CI pins; Python 3.11 and Linux beyond CI;
the log line as shipped to the orchestrator.
