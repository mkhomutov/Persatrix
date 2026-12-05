---
id: ISSUE-0292
summary: "An agent build opens a persona's memory store that a later build has already migrated, and says nothing: the migration runner applies what a store lacks and never checks for a store that is ahead of it. So going back to an older agent build after a forward-only migration fails later, in whatever query first meets the changed table, or not at all, where the channels and accounts stores refuse at open with `downgrade unsupported`. The v0.4.0 plan's tag-PR box for the migration gate reads as if the memory store refused too."
status: open
severity: low
area: agents/memory
created: 2026-12-06
refs:
  - agents/memory/migrations.py
  - agents/memory/_migration_registry.py
  - agents/memory/relationship.py
  - agents/memory/episodic.py
  - agents/memory/facts.py
  - agents/memory/commitments.py
  - internal/channels/sqlite_schema.go
  - internal/accounts/sqlite_schema.go
  - docs/v0.4.x-sequencing-2026-12-04.md
  - docs/v0.4.0-plan.md
  - docs/methodology/release-cycle.md
  - docs/templates/VERSION_PLAN_TEMPLATE.md
  - docs/manual-tests/v0.3.12-execution-report.md
  - docs/issues/ISSUE-0291-trust-score-is-seeded-and-stored-and-the-runtime-never-changes-it.md
  - docs/issues/ISSUE-0197-zero-row-write-keeps-the-memory-write-lock.md
  - https://github.com/mkhomutov/Persatrix/pull/1166
---

# ISSUE-0292: A memory store newer than its build is opened, not refused

## Summary

Each persona agent keeps its memory in one SQLite file, its memory
store. When the agent starts, the store is brought up to date: every
change to its tables that the file has not had yet (a *migration*) is
applied. Nothing looks the other way. A store that a later build has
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
returns. It compares nothing else and logs nothing. Four memory tiers
open the store through it: episodic, facts, relationship and
commitments, each in its `initialize`. No test was found that opens a
store ahead of its build.

`applySchema` in `internal/channels/sqlite_schema.go` has the check the
memory store lacks, and `internal/accounts/sqlite_schema.go` has the
same one. A test pins each.

```go
if current > channelStoreSchemaVersion {
	return fmt.Errorf("channels: database user_version=%d is newer than supported %d (downgrade unsupported)",
		current, channelStoreSchemaVersion)
}
```

**Run on 2026-12-06** against `main` at `46da715c`, whose list ends at
version 20. A new store in a temporary folder was opened, marked ahead
by one more row in `schema_version`, and opened again:

| The store's recorded version | `_apply_migrations` | Logged at `INFO` or above |
|---|---|---|
| 20, the control | returns | nothing |
| 21 | returns | nothing |
| 99 | returns | nothing |

**What an older build then does.** Pull request
[#1166](https://github.com/mkhomutov/Persatrix/pull/1166), a draft when
this was filed, shows it. Its migration 21 drops
`relationships.trust_score` and `relationships.notes`. Its description
records two older builds run on a store at version 21: the released
`v0.3.16`, whose list ends at 19, and commit `8409951f`, whose list
ends at 20. Neither refused the store.

- With a `relationships:` block in its config, the agent does not
  start: `sqlite3.OperationalError: table relationships has no column
  named trust_score`.
- Without one it starts. Every relationship read and write then fails,
  all but the read of a person's identity. Reads fail with `no such
  column: trust_score`, writes with the text above. The runtime logs
  each as a warning, `Failed to record interaction for agent <id> with
  peer <peer>` and `relationship lookup for <peer> failed, skipping`,
  and the persona carries on with no relationship block in its prompt.
- On `v0.3.16` the failed write also keeps the store's write lock
  ([ISSUE-0197](ISSUE-0197-zero-row-write-keeps-the-memory-write-lock.md),
  fixed since). Every later memory write of that agent fails with
  `database is locked` after five seconds, until a restart.

**What the documents say.** The gap is written down twice, in passing.
[Ruling (af)](../v0.4.x-sequencing-2026-12-04.md#rulings) of the
sequencing Amendment 2026-12-04 says the tag PR's migration gate
"covers the upgrade only" for the migration it names, and that the
upgrade notes say an older agent build fails on a migrated store. The
note of 2026-12-04 on
[ISSUE-0291](ISSUE-0291-trust-score-is-seeded-and-stored-and-the-runtime-never-changes-it.md)
says the memory store "refuses no store newer than its build". No issue
tracked it before this one.

The release documents still read as if every store refused:

- The [v0.4.0 plan](../v0.4.0-plan.md)'s tag-PR checklist has the box
  "Migration gate in the report's Final Pre-Tag Verification: a
  `v0.3.16` store opened by this build and the downgrade refused".
- The [version plan template](../templates/VERSION_PLAN_TEMPLATE.md) has
  the same box, and the
  [release cycle](../methodology/release-cycle.md) asks for "the older
  build refusing the migrated store".

That holds for the channels store and the accounts store. For a memory
store the downgrade is not refused. The
[v0.3.12 report](../manual-tests/v0.3.12-execution-report.md) shows the
split: its migration gate proved the refusal on the channels store, and
for the memory store it proved the upgrade only. v0.4.0 migrates the
memory store too, so whoever ticks its box meets the same split.

## Impact

It bites when an older agent build opens a store a newer one has
migrated: a rollback after a bad release, or one agent left on an old
image while the others moved on. Memory migrations are forward only, so
the store does not go back with the build.

- **It fails late, and the error does not say why.** The operator sees
  a missing column, or a persona that has lost part of its memory and
  logs warnings. Nothing names the version of the store or of the
  build.
- **It may not fail at all.** A build fails only where one of its
  queries meets a change. The same pull request records that `main` at
  `46da715c` runs clean on a store at version 21, rightly: that build
  no longer reads the two columns. A migration that adds a column, or
  changes what rows mean and not their shape, would give an older build
  no error, and it would read and write by the old rules. This case is
  reasoned from the code and was not run.
- **On `v0.3.16` one failed write stops every memory write** of that
  agent until it restarts.
- **The release gate promises more than is checked.** A ticked box says
  the downgrade is refused, and for a memory store it is not.

Proposed `low`. It needs a downgrade, and the v0.4.0 plan's Upgrade
Note 1 already says its migrations are forward only. What the runs above
showed is a persona that will not start, or one that runs without its
relationship memory and records no interactions meanwhile. They were
not checked for a write left half done. The case with no error at all
is the one that would argue for `medium`. The severity is proposed
here, not ruled.

## Proposed fix / investigation path

A path, not a decision.

**Refuse at open.** After reading the store's version,
`_apply_pending_migrations` compares it with the last version in the
build's list. A store that is ahead stops there, before anything is
applied, with an error that names both versions, as the Go stores do:
for example `memory store is at schema version 21, newer than this
build supports (20); downgrade unsupported`. Each tier's `initialize`
already lets a migration error stop the open. The pull request above
showed a refusal by its own migration end the agent process at start
with status 1. Prove the same for this one in the real process, with
the shipped config.

**What a refusal cannot do.** The check lives in the build that
carries it. `v0.3.16` and every build before the fix will go on opening
newer stores as they do today. The fix protects a downgrade *to* a
build that has it, so it helps from the release after the one that
ships it. Until then the upgrade notes are the only guard, and a copy
of each store file taken before the upgrade is the only way back, as
that pull request tells an operator.

**The gate's wording.** The plan's box, the template and the release
cycle could say which stores refuse. For v0.4.0 the older build in the
gate is `v0.3.16`, which cannot refuse a memory store whatever v0.4.0
ships, so the box cannot become true of the memory store at that tag.
Rewording it is the maintainer's choice and is left alone here.

**Tests first.** A failing test before the code: a store marked ahead
is refused by each of the four tiers, the error names both versions,
and the store is left as it was, with no row added to
`schema_version`.

Unslotted. No plan names this fix. Whether it lands, and in which
release, is the maintainer's to rule.

## Notes

> 2026-12-06 — filed. The finding is the one ruling (af) and
> ISSUE-0291's note of 2026-12-04 record, shown by the older-build
> runs in the description of
> [#1166](https://github.com/mkhomutov/Persatrix/pull/1166). The code
> was read again and the table above was run for this filing. No fix is
> made, the severity is proposed and not ruled, and the issue is
> unslotted.
