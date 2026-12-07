---
id: ISSUE-0292
summary: "An agent build opens a persona's memory store that a later build has already migrated, and says nothing: the migration runner applies what a store lacks and never checks for a store that is ahead of it. So going back to an older agent build after a forward-only migration fails later, in whatever query first meets the changed table, or not at all, where the channels and accounts stores refuse at open with `downgrade unsupported`. The v0.4.0 plan's tag-PR box for the migration gate, and two released upgrade notes, read as if the memory store refused too, until the ruling of 2026-12-07."
status: open
severity: low
area: agents/memory
created: 2026-12-06
refs:
  - agents/memory/migrations.py
  - agents/memory/_migration_registry.py
  - agents/memory/_migration_trust_columns.py
  - agents/memory/relationship.py
  - agents/memory/episodic.py
  - agents/memory/facts.py
  - agents/memory/commitments.py
  - agents/memory/shared_pool.py
  - agents/memory/store.py
  - agents/server_persona.py
  - agents/server_cli.py
  - agents/server_pools.py
  - agents/server.py
  - internal/channels/sqlite_schema.go
  - internal/accounts/sqlite_schema.go
  - cmd/orchestrator/channels.go
  - cmd/orchestrator/auth.go
  - docker-compose.yaml
  - CHANGELOG.md
  - docs/v0.4.x-sequencing-2026-12-04.md
  - docs/v0.4.0-plan.md
  - docs/methodology/release-cycle.md
  - docs/templates/VERSION_PLAN_TEMPLATE.md
  - docs/manual-tests/v0.3.12-execution-report.md
  - docs/issues/ISSUE-0291-trust-score-is-seeded-and-stored-and-the-runtime-never-changes-it.md
  - docs/issues/ISSUE-0197-zero-row-write-keeps-the-memory-write-lock.md
  - docs/issues/ISSUE-0205-persona-without-memory-stays-registered-and-healthy.md
  - https://github.com/mkhomutov/Persatrix/pull/1166
---

# ISSUE-0292: A memory store newer than its build is opened, not refused

## Summary

Each persona agent keeps its memory in a SQLite file, its memory store.
When the agent starts, the store is brought up to date: every change to
its tables that the file has not had yet (a *migration*) is applied.
Nothing checks the opposite case. A store that a later build has
already migrated is opened as if it were current.

So an operator who goes back to an older agent build gets no clear
"this store is too new for me". The older build starts work on tables
it does not know, and fails in the first query that meets a change, with
an error that names a column and not the cause. Or it does not fail.

The orchestrator's two stores do refuse. The channels store and the
accounts store each stop at open and name both versions. The channels
store's refusal, as the v0.3.12 release recorded it: `channels: database
user_version=11 is newer than supported 10 (downgrade unsupported)`.

## Context

**The code.** `_apply_pending_migrations`
(`agents/memory/migrations.py`) reads the highest version the store has
recorded, `MAX(version)` of its `schema_version` table. It then walks
the build's list of migrations (`MIGRATIONS` in
`agents/memory/_migration_registry.py`) and applies each one whose
version is higher. When the store's version is above the list's last
entry, no entry is higher, nothing is applied, and the function
returns. It compares nothing else and logs nothing. No test was found
that opens a store ahead of its build.

Four memory tiers call it, each in its `initialize`: episodic, facts,
relationship and commitments. What runs differs from that list:

- A persona opens three of them: episodic, relationship and facts.
  Nothing in a deployment opens the commitments tier yet.
- The shared pool and a task agent's memory store open through the
  episodic tier too (`agents/memory/shared_pool.py`,
  `agents/memory/store.py`).
- Only a persona lets an error from the open stop the agent process.
  `agents/server_persona.py` raises it as a `PersonaMemoryError`, and
  `start_or_exit` in `agents/server_cli.py` then stops the server and
  ends the process with exit status 1. A shared pool that fails to
  open is logged and dropped (`agents/server_pools.py`), and a task
  agent whose memory fails to open is logged and goes on serving
  (`agents/server.py`).

`applySchema` in `internal/channels/sqlite_schema.go` has the check the
memory store lacks, and `internal/accounts/sqlite_schema.go` has the
same one. A test pins each.

```go
if current > channelStoreSchemaVersion {
	return fmt.Errorf("channels: database user_version=%d is newer than supported %d (downgrade unsupported)",
		current, channelStoreSchemaVersion)
}
```

The orchestrator treats the two refusals differently. A refused
accounts store ends its start. A refused channels store is logged as a
warning, and the orchestrator runs on with its channel endpoints
answering 503 (`cmd/orchestrator/auth.go`,
`cmd/orchestrator/channels.go`).

**The runner, run on 2026-12-06** against `main` at `9f315983`, whose
list ends at version 21. On a new store in a temporary folder
`_apply_migrations` was called directly, the store was marked ahead by
one more row in `schema_version`, and it was called again:

| The store's recorded version | `_apply_migrations` | Logged at `INFO` or above |
|---|---|---|
| 21, the control | returns | nothing |
| 22 | returns | nothing |
| 100 | returns | nothing |

A tier's `initialize` logs lines of its own on the way, such as `FTS5
enabled for episodic memory`. None is about the version.

**What an older build then does, run on 2026-12-06.** These runs used
each build's memory classes, not the whole agent process. The store was
written by commit `8409951f` at version 20: a seeded peer, a person's
identity, an interaction and an episode.

*A store ahead by migrations that only add.* The released `v0.3.16`,
whose list ends at 19, and `v0.3.14`, whose list ends at 17, each
opened the store at 20. Every call succeeded: the three opens, an
episode write, an interaction write and a relationship read. There was
no error and no warning, and the store stayed at 20. The migrations
those builds lack add columns, an index and a table, so no query of
theirs meets a change.

*A store ahead by a migration that removes columns.* Memory migration
21 (`agents/memory/_migration_trust_columns.py`,
[#1166](https://github.com/mkhomutov/Persatrix/pull/1166)) drops
`relationships.trust_score` and `relationships.notes`. A copy of the
store was taken to 21 by `main`'s code, then opened by `v0.3.16` and by
`8409951f`, whose list ends at 20. Neither refused it.

- Given the peers that a `relationships:` block in the agent's config
  names, the relationship tier's open raises
  `sqlite3.OperationalError: table relationships has no column named
  trust_score`.
- Without them all three tiers open. Every relationship read and write
  then fails, all but the read of a person's identity. Reads fail with
  `no such column: trust_score`, or `no such column: r.trust_score`
  for the read of every relationship at once. Writes fail with the
  text above, all but `apply_decay`, which fails as the reads do.
  Nothing in either build calls `apply_decay` or `update_trust`, so an
  operator meets neither.
- On `v0.3.16` the failed interaction write also keeps the store's
  write lock
  ([ISSUE-0197](ISSUE-0197-zero-row-write-keeps-the-memory-write-lock.md),
  fixed since). The next episode write failed with `database is locked`
  after about five seconds, and so did the one after it. On `8409951f`
  nothing locked.

The [changelog](../../CHANGELOG.md)'s Upgrade Notes row for migration
21 records the same two builds in the real agent process, and adds what
runs of the classes cannot show. With a `relationships:` block the
persona's memory does not open. `8409951f` then stops the agent process
with exit status 1. `v0.3.16` keeps the process running and leaves that
persona out, so it takes no events. Without such a block the runtime
logs each failure as a warning, `Failed to record interaction for agent
<id> with peer <peer>` and `relationship lookup for <peer> failed,
skipping`, and the persona carries on with no relationship block in its
prompt. On `8409951f` the failed interaction write also keeps the
interaction's row, with no count beside it.

The real `v0.3.16` process was run for this issue as well, on
2026-12-06, on a copy of the store at 21. Its `relationships:` block
was removed and its idle timeout shortened, so that its memory opened
and an interaction closed within the run. The model was the offline
one, and a stand-in granted the budget leases the orchestrator would.
It took three direct messages from one person. The kept lock cost more
than later episode writes. Once the first interaction had closed and
its relationship write had failed, each of these failed with `database
is locked`: one recall of channel history (a recall marks what it
returns, so it writes), the saving of the next closed interaction, and
two savings of the persona's state. The same run on a store at 20, made
on 2026-12-07, logged none of them.

**What the documents say.** The gap is written down in passing, where
the trust score's retirement met it. The sequencing Amendment 2026-12-04
says it three times:
outright ("The memory store refuses no store newer than its build, so
an older agent build fails on a migrated one"), in
[ruling (af)](../v0.4.x-sequencing-2026-12-04.md#rulings), which has
the tag PR's migration gate cover "the upgrade only" for the migration
it names, and in its table of risks ("not a refusal"). The note of
2026-12-04 on
[ISSUE-0291](ISSUE-0291-trust-score-is-seeded-and-stored-and-the-runtime-never-changes-it.md)
repeats the first. The record of migration 21 says it to operators: the
changelog's Upgrade Notes row ("An older agent build fails on a migrated
store, and nothing refuses it") and the v0.4.0 plan's Upgrade Note 1.
No issue tracked it before this one.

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

## Impact

It bites when an older agent build opens a store a newer one has
migrated. The plain case is a rollback: after a bad release the agents
go back to the one before, and each finds its store already migrated.
Memory migrations are forward only, so the store does not go back with
the build.

An agent that was never upgraded is a different matter. Under the
shipped Docker Compose file each persona has a volume of its own, so
such an agent's store has not been migrated. That agent meets a
migrated store only where agents on different builds share one store
file. There a check at open
would not help an agent that already had the file open when another
build migrated it. This paragraph is reasoned from the files and was
not run.

- **It fails late, and the error does not say why.** The operator sees
  a missing column, or a persona that has lost part of its memory and
  logs warnings. Nothing names the version of the store or of the
  build.
- **It may not fail at all.** A build fails only where one of its
  queries meets a change. `v0.3.16` and `v0.3.14` ran on a store at
  version 20 with no error. So did the build at `46da715c`, the last
  before migration 21, on a store at 21, with all four tiers open and
  every relationship call working, because that build no longer reads
  the two columns. Whether the rows
  an older build writes are right for the newer one was not examined.
  `v0.3.14` knows nothing of the `speaker_id` column that migration 18
  added. A migration that changes what rows mean and not their shape
  would give an older build no error either.
- **On `v0.3.16` one failed write stops later memory writes** of that
  agent, and its recall of channel history with them, each failing
  with `database is locked`.
- **The documents promise more than is true.** A ticked box says the
  downgrade is refused, and a released note told operators so. For a
  memory store it is not.

Proposed `low`. It needs a downgrade, and the v0.4.0 plan's Upgrade
Note 1 already says that its migrations are forward only and that an
older build fails on a migrated memory store. At worst the runs and the
changelog's record show a persona that will not start or takes no
events, one that runs without its relationship memory and records no
interactions meanwhile, an interaction's row left without its count,
or, on `v0.3.16`, one whose later memory writes fail. Two things argue
for `medium`: running with
no error at all is what released builds do today, and two released
notes say the store refuses. The severity is proposed here, not ruled.

## Proposed fix / investigation path

A path, not a decision.

**Refuse at open.** After reading the store's version,
`_apply_pending_migrations` compares it with the last version in the
build's list. A store that is ahead stops there, before anything is
applied, with an error that names both versions, as the Go stores do:
for example `memory store is at schema version 21, newer than this
build supports (20); downgrade unsupported`.

**Who the refusal stops.** A persona: its tiers let the error through
and the process ends, as the changelog records for migration 21's own
two refusals. Prove the same for this one in the real process, with the
shipped config. A task agent and a shared pool
catch the error today and carry on. The fix has to say what each does
with a refusal: stop, as a refused accounts store stops the
orchestrator, or run without the store, as the orchestrator runs on
without its channels.

**What it costs.** The refusal is blunt. The build at `46da715c`, one
migration behind, runs correctly on a store at 21, and with this check
it would be refused. So would any build one migration behind its store:
after a
migration's pull request is reverted, during a bisect, or when a
developer comes back from a branch that ran a newer migration. The Go
stores accept that cost. The fix should say that it does too, or say
what it does instead.

**What a refusal cannot do.** The check lives in the build that
carries it. `v0.3.16` and every build before the fix carry none and
cannot gain one, so they will go on opening newer stores as they do
today. The fix protects a downgrade *to* a build that has it, so it
helps from the release after the one that ships it.

One blunt thing does make a released build's open fail. It is recorded
here so the ruling has the whole picture, and it is not proposed. The
runner reads `MAX(version)` from `schema_version` first, in `v0.3.16`
as on `main`. With that column renamed, each tier's open in `v0.3.16`
raised `OperationalError: no such column: version`, and the table kept
its 20 rows (run on 2026-12-06 with the memory classes). The error
names no version, and what else reads the column was not surveyed.

A failed open does not stop the `v0.3.16` process, though. Run as the
real agent process on a store renamed the same way, with the shipped
config, `v0.3.16` stayed up (2026-12-06). It logged the error for the
shared pool and for the persona, and left the persona out. Its health
check answered `SERVING`, it refused each of three direct messages,
and 60 seconds after `SIGTERM` it had not ended. `8409951f` on a copy
of that store ended by itself with exit status 1. The stop that build
has is newer than `v0.3.16`: it came with the fix of
[ISSUE-0205](ISSUE-0205-persona-without-memory-stays-registered-and-healthy.md).
So what the renamed column gives on `v0.3.16` is a process that is up,
reads as healthy and takes no messages. That is not a refusal.

For those builds the upgrade notes are the only guard, and a copy of
each store file taken before the upgrade is the only way back, as the
changelog's Upgrade Notes row for migration 21 tells an operator.

**The gate's wording.** The plan's box, the template and the release
cycle could say which stores refuse. For v0.4.0 the older build in the
gate is `v0.3.16`. A refusal that names both versions is not possible
there, whatever v0.4.0 ships. Rewording the box, and correcting the two
released notes, is the maintainer's choice and is left alone here.

**Tests first.** A failing test before the code: a store marked ahead
is refused by each tier that opens it, and through the shared pool and
a task agent's memory store; the error names both versions; and the
store is left as it was, with no row added to `schema_version`.

Unslotted. No plan names this fix. Whether it lands, and in which
release, is the maintainer's to rule.

## Notes

> 2026-12-06 — filed. The finding is the one the sequencing Amendment
> 2026-12-04 and ISSUE-0291's note of that day record. The code was
> read again and every run above was made for this filing; what is
> taken from the description of
> [#1166](https://github.com/mkhomutov/Persatrix/pull/1166) is marked
> as such. No fix is made, the severity is proposed and not ruled, and
> the issue is unslotted.
>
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
>
> 2026-12-07 — ruled by the maintainer. Severity `low`, as proposed.
> The refusal at open is built, tests first, in a PR of its own that
> lands before v0.4.0's release gate. A persona's process ends on it; a
> task agent and a shared pool log it and run without the store. The
> cost named above is accepted. The issue stays unslotted: the fix
> lands between v0.4.0's rows, as the trust score's retirement did (the
> drafter's reading; the next sequencing amendment records it). The
> plan's box now names what each store's gate proves, and the
> changelog's two released notes carry dated corrections. Left alone:
> the plan template and the release cycle, true from the next release
> on, and the published release pages of v0.3.12 and v0.3.15. Not
> decided: whether the fix shares a PR with
> [ISSUE-0293](ISSUE-0293-two-agent-processes-opening-one-memory-store-race-its-migrations.md)'s,
> in the same function.
