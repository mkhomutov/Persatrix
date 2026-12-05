# Manual Test MT-EPOCH-001: epoch structural run-isolation

**Test ID**: `MT-EPOCH-001`
**Feature Area**: Epochs (RFC 0031 epoch axis — ISSUE-0085)
**Version**: 1.2
**Created**: 2026-06-01
**Last Updated**: 2026-12-05
**Status**: Active

**v1.2 (2026-12-05)**: the trust score is retired
([ISSUE-0291](../issues/ISSUE-0291-trust-score-is-seeded-and-stored-and-the-runtime-never-changes-it.md)),
so the steps no longer speak of trust that accrues or read `trust_score`: Steps 1
and 3 read `interaction_count` on the relationship row instead, and the Purpose,
Scope, release gate and Edge Case 1 say "relationship" where they said "trust".
No start-up seeds a peer relationship from config any more, so that row is no
longer one the persona's own start-up epoch reaches; a tick's episode still is.
Step 1's two storage checks now say when to run them: after Step 3's wait, once
the `live` interaction has closed. They used to follow the two turns at once,
when the rows they read are not written yet; that gap is older than v1.2.
The v1.1 note and the 2026-06-01 result row stay as written. Not re-run under
v1.2.

**v1.1 (2026-09-23)**: a run is now scoped per CLI call — `--epoch` on each
call, or `PERSATRIX_EPOCH` exported in the shell the CLI runs in — not by
starting the persona under it (Preconditions and Step 3; Step 1 now names whose
default `live` is). The orchestrator sends an epoch with every channel message, and the
persona writes an interaction under the epoch its first turn carried, so the
persona's own start-up epoch tags no channel turn: it reaches only the rows no
turn drove, such as a tick's episode or a peer relationship seeded from config.
This is the epoch twin of the session correction in
[#981](https://github.com/mkhomutov/Persatrix/pull/981); both are recorded in
the Notes of
[ISSUE-0165](../issues/ISSUE-0165-relationship-hidden-outside-its-first-session.md).
The 2026-06-01 result row stays as the v1.0 record, but its "persona epoch-boot
confirmed" reading no longer follows: a `relationships` row tagged `trial-7` is
what a config seed under that start-up epoch writes, and so is a turn that
carried `trial-7` itself. Not re-run under v1.1.

---

## Overview

**Purpose**: Verify the **structural** half of the F-3 fix that a fresh channel
or session name alone cannot reach: a rerun under a fresh `PERSATRIX_EPOCH` (or
`--epoch`), **same room + same `--user`**, inherits **no** episodes, **no**
relationship history, and **no** person-facts. Relationships and facts are keyed
on the *participant*, so reusing `--user alice` would otherwise carry the old
relationship forward even under a new session; the epoch axis isolates the whole run at once
([ISSUE-0085](../issues/ISSUE-0085-epoch-axis-run-isolation.md)).

This is the live counterpart to
[`test_epoch_run_isolation.py`](../../tests/integration/test_epoch_run_isolation.py).

**Scope**:
- Two runs holding **room and user constant**, varying only the epoch.
- The fresh-epoch run inherits nothing across all participant-keyed tiers
  (episodes, relationships, facts).
- Epoch is **strict-equality** isolation: **no `legacy` carve-out, no `*`
  wildcard** (contrast the session axis).
- The `channel.dispatch` span carries the resolved epoch (low-cardinality, per
  [OQ #7](../rfcs/0031-per-session-namespacing-channels.md#open-questions)).

**Out of Scope**:
- Room/session-scoped recall isolation — [MT-SESSION-003](MT-SESSION-003.md).
- The session operator verbs — [MT-SESSION-002](MT-SESSION-002.md). (Epoch has
  **no** `new`/`use` lifecycle and no active-epoch pointer file — it is a bare
  flag-or-env knob.)

---

## Related Documentation

- [docs/guides/epochs.md](../guides/epochs.md) — operator guide (the `PERSATRIX_EPOCH` knob, the `--epoch` override, epoch-vs-session-vs-`make reset`).
- [docs/rfcs/0031-epoch-pr-plan.md](../rfcs/0031-epoch-pr-plan.md) — the epoch PR sequence (storage v12 → filter → gRPC rail → operator surface → closeout).
- [docs/memory-scope-axes.md §Epoch](../memory-scope-axes.md#epoch--the-testrun-isolation-axis) — the design rationale.
- [ISSUE-0085](../issues/ISSUE-0085-epoch-axis-run-isolation.md) — the tracking issue.

**Related Automated Tests**:
- `tests/integration/test_epoch_run_isolation.py` — fresh-epoch rerun inherits nothing; the prior run's bundle retains its epoch snapshot.
- `tests/unit/python/test_epoch_filter.py` / `test_epoch_scope.py` / `test_epoch_no_carveout.py` / `test_epoch_migration.py` / `test_epoch_metadata_rail.py` — strict-equality filter, the no-carve-out invariant, the v12 migration, the gRPC metadata rail.

---

## Preconditions

A live persona stack with `ANTHROPIC_API_KEY` set:

```bash
make demo-anthropic
```

The orchestrator boots under the default `live` epoch (an INFO line records the
fallback when `PERSATRIX_EPOCH` is unset). Per-invocation `--epoch` overrides it
for one turn — the tidiest way to run this MT against an already-serving `live`
stack. Start from a clean memory surface (`make reset`, then bring the stack up)
so the `live` baseline is empty.

> **Hold room + user constant.** The whole point of this MT is that varying the
> *epoch alone* — same `ember-owl`, same `--user alice`, same channel/DM —
> isolates the run. Do **not** vary the user or room between Step 1 and Step 3,
> or you are testing the session axis instead.

> **Scope each run from the CLI's shell, not where the persona starts.** As on
> the session axis ([MT-SESSION-003](MT-SESSION-003.md) Preconditions), the
> persona writes a conversation's episodes and facts when the interaction
> closes (RFC 0020), in its background loop — under the epoch the
> interaction's first turn carried. Each CLI call sends `--epoch`, else
> `PERSATRIX_EPOCH` from the shell it runs in; with neither set the
> orchestrator's own epoch applies, `live` unless its environment named
> another when it started
> ([epochs guide](../guides/epochs.md#the-process-knob-persatrix_epoch)). So
> pass `--epoch trial-7` on every turn of a run, as Step 3 does — or export it
> in a shell you open for that run alone:
>
> ```bash
> export PERSATRIX_EPOCH=trial-7
> ```
>
> Either way, set nothing for Steps 1–2: they have to land under `live`.
>
> Two things do not scope a run:
>
> - **Starting the persona under `PERSATRIX_EPOCH`.** Every channel message
>   carries an epoch from the orchestrator, so the persona uses its own copy
>   only when none is bound, as on a tick. The stack needs no restart between
>   runs, and the stock compose needs no change.
> - **Switching while an interaction is open.** A turn that joins an
>   interaction still open under `live` becomes part of that interaction, and
>   its close-path rows keep `live` whatever the turn carried. Let the
>   interaction close before Step 3.
>
> The authoritative structural-isolation proof is
> [`test_epoch_run_isolation.py`](../../tests/integration/test_epoch_run_isolation.py).

---

## Test Procedure

### Step 1: Baseline run under the default `live` epoch — build a relationship + a fact

**Action**:

Drive two or three turns so a relationship row and a person-fact land, all
under the `live` epoch (the orchestrator's default), same room + user:

```bash
echo "Hey, I'm Alice — I lead the platform team. I trust your read on incidents." \
  | ./bin/persatrix chat ember-owl --user alice
echo "We shipped the migration cleanly last night, thanks for the steer." \
  | ./bin/persatrix chat ember-owl --user alice
```

**Expected**: once the `live` interaction has closed, a `relationships` row
for `alice` and ≥ 1 `episodes` + a `facts` row, all tagged `epoch_id='live'`.
The persona writes these rows when the interaction closes (see Preconditions),
not when a turn is answered, so none of them is there straight after the two
turns.

**Verification** (run both after Step 3's 10-minute wait, before Step 3's
turn; go on to Step 2 first):
- [ ] `sqlite3 <ember-owl memory.db> "SELECT interaction_count, epoch_id FROM relationships WHERE other_participant_id LIKE '%alice%';"`
  shows a `live` row.
- [ ] `sqlite3 <memory.db> "SELECT COUNT(*) FROM episodes WHERE epoch_id='live';"` ≥ 1.

---

### Step 2: Confirm continuity *within* the `live` epoch

**Action**:

```bash
echo "Where did we land on that incident process?" \
  | ./bin/persatrix chat ember-owl --user alice
```

**Expected**: the persona recalls the prior turns (who Alice is + the platform-team
fact) — within-epoch continuity is intact; the epoch axis does not break the
normal accumulation a `live` deployment relies on.

**Verification**:
- [ ] The reply reflects the established relationship/fact (recognises Alice,
  references the prior context).

---

### Step 3: Rerun under a fresh epoch — same room + same user — inherits nothing

**Action**:

Wait at least 10 minutes after Step 2 (the RFC 0020 idle window, 600 s by
default) so the `live` interaction closes first (see Preconditions). Run
Step 1's two storage checks now. Then send the turn under the fresh epoch —
same stack, no restart:

```bash
echo "Where did we land on that incident process?" \
  | ./bin/persatrix chat ember-owl --user alice --epoch trial-7
```

**Expected**: under `--epoch trial-7`, the **same** persona and the **same**
`--user alice` start from a blank relationship — **no** recorded interactions, **no**
prior episodes, **no** facts. The persona treats Alice as new (no recall of the
platform team or the migration). This is the structural residue a fresh channel
name alone cannot reach.

Check the reply at once; run the two storage checks only after another
10 minutes, once Step 3's own interaction has closed and written its rows.

**Verification**:
- [ ] The reply shows **no** recall of the Step 1–2 context (treats Alice as a
  first contact).
- [ ] `sqlite3 <memory.db> "SELECT DISTINCT epoch_id FROM episodes;"` shows both
  `live` and `trial-7` — the rows coexist; isolation is a recall filter keyed on
  strict epoch equality, not a delete.
- [ ] `sqlite3 <memory.db> "SELECT interaction_count, epoch_id FROM relationships WHERE other_participant_id LIKE '%alice%';"`
  shows the `live` row **and** (after Step 3 writes) a separate `trial-7`
  row whose count starts again: it did **not** inherit the `live` row's.

---

### Step 4: No `legacy` carve-out, no `*` wildcard

**Action**:

Confirm the epoch axis has none of the session axis's escape hatches: a
`live`-epoch row is **not** visible to `trial-7` (contrast a `legacy`-session row,
which *is* visible to every session — [MT-SESSION-003](MT-SESSION-003.md) Step 4).

```bash
# Already shown by Step 3: the live context did not surface under trial-7.
# Strict equality is asserted by tests/integration/test_epoch_run_isolation.py
# (TestEpochHasNoCarveOut::test_live_epoch_rows_invisible_to_a_fresh_epoch).
```

**Expected**: there is no epoch value (no `legacy`, no `*`) that unions epochs at
the default recall path — strict equality only.

**Verification**:
- [ ] Step 3's no-recall result *is* this assertion at the operator surface;
  the `test_epoch_no_carveout.py` unit gate is the automated counterpart.

---

### Step 5: The `channel.dispatch` span carries the resolved epoch

**Action**:

Drive an epoch'd turn over a channel (always-sampled by tagging a workflow or a
deliberately-slow trace — healthy fast turns are tail-sampled at 1%, see
[MT-OTEL-001](MT-OTEL-001.md)), and inspect the span attributes in Jaeger, or
read it off telemetry:

```bash
./bin/persatrix channel send planning "kickoff" --epoch trial-7
# Jaeger → channel.dispatch span → attribute persatrix.epoch=trial-7
```

**Expected**: the `channel.dispatch` span carries the resolved epoch as a
low-cardinality attribute (OQ #7); the default-`live` path carries `live`.

**Verification**:
- [ ] The dispatch span exposes the resolved epoch attribute (or, under tail
  sampling, the `test_epoch_metadata_rail.py` gate covers the rail).

---

## Expected Results Summary

| Step | Expected Outcome | Pass/Fail |
|------|------------------|-----------|
| 1 | `live` baseline writes a relationship row + a fact, same room+user | ☐ |
| 2 | Within-`live`-epoch continuity intact | ☐ |
| 3 | Fresh `--epoch trial-7`, same room+user, inherits **nothing** | ☐ |
| 4 | No `legacy` carve-out, no `*` wildcard — strict equality | ☐ |
| 5 | `channel.dispatch` span carries the resolved epoch | ☐ |

**Release gate**: Step 2 **and** Step 3 — within-epoch continuity preserved
*and* a fresh epoch isolates the run structurally (participant-keyed relationships/facts
do **not** carry forward). This is the F-3 structural fix a session alone cannot
deliver.

---

## Edge Cases & Error Scenarios

### Edge Case 1: Epoch vs. session — which axis to reach for

If you vary the **session** but reuse the **user**, participant-keyed
relationships / facts can still carry forward — that is by design (session =
room continuity). When you need a rerun that inherits *nothing* even with the
same user, reach for the **epoch** ([epochs guide](../guides/epochs.md), the
Epoch-vs-session table). `make reset` wipes *all* epochs and sessions at once —
the whole-stack nuke, not the per-run tool.

### Edge Case 2: Non-canonical / non-ASCII epoch value

A value outside `[A-Za-z0-9_-]` is **accepted verbatim with a WARN** on the
process knob (parity with `PERSATRIX_SESSION_ID`). But because the epoch rides a
gRPC metadata header, a **control or non-ASCII byte** is rejected with a
`BAD_REQUEST` ([epochs guide](../guides/epochs.md)) — the header must be
printable ASCII.

### Edge Case 3: Production never sets it

Every untagged deployment runs under `live`, so production behaviour is
unchanged — the epoch axis is dormant until CI/test bumps it. Forgetting to bump
the epoch in CI means runs share the `live` epoch and bleed into each other (the
pre-fix behaviour) — that is an operator omission, not a regression.

---

## Test Results

| Date | Tester | OS | Result | Notes |
|------|--------|----|--------|-------|
| 2026-06-01 | Claude (Opus 4.8) | macOS + Docker (OpenAI stack) | Pass | Structural isolation green via [`test_epoch_run_isolation.py`](../../tests/integration/test_epoch_run_isolation.py) (incl. `TestEpochHasNoCarveOut`) on `main` `3ceb400`; migration **v12** `epoch_id` on all five tiers applied live (`schema_version=12`); persona epoch-boot confirmed (`PERSATRIX_EPOCH=trial-7` → a `relationships` row tagged `trial-7`). Live wrinkle noted (F-2): start a fresh interaction when switching epochs, else the close-path episode keeps the prior epoch. See [v0.3.5-execution-report.md](v0.3.5-execution-report.md#mt-epoch-001--epoch-structural-run-isolation-gate--live). |

---

## Notes

- Epoch is the **run/test-isolation** axis ("which logical run wrote this
  row?"); session is the **room-continuity** axis ("which conversation?"). They
  are orthogonal — a row carries both a `session_id` and an `epoch_id`
  ([memory-scope-axes.md](../memory-scope-axes.md)).
- Isolation is a strict-equality **recall filter**, not a delete — Step 3's
  storage check confirms `live` and `trial-7` rows coexist; only what a given
  epoch *surfaces* differs.
- Unlike a session, an epoch has **no lifecycle**: no `new`, no `use`, no pointer
  file — just `--epoch` (per invocation) or `PERSATRIX_EPOCH` (per process),
  defaulting to `live`.
