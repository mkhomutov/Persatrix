# EXP-002 — Pre-registration: how the run is held

> **Status**: 📋 **Planned** — pre-registered; no scored run has started.
> **Last updated**: 2026-11-29
> **Part of**: the [EXP-002 pre-registration](EXP-002-preregistration.md), which covers the goal and the arms. This part covers what must be shown before the scored run, the order, failures, dollars, and what may still change. [Part 3](EXP-002-preregistration-decision.md) covers the measures and the decision.

## 1. Before the scored run

The harness lands under `evaluators/` in its own reviewed PRs. It reuses
EXP-001's harness where that fits: deployments as local processes, one kept
across sessions as arm D kept its own, the call log, the price table and the
retry rules. Every choice those PRs make that these documents leave open is
listed in the PR and frozen when it merges.

No arm runs a scored project before the scored run. Tests and practice runs
use the practice project only.

Before any scored session, tests or a practice run must show that these ten
conditions hold:

1. nothing from a hidden check, a reference workspace, another project or
   the other arm's run reaches any prompt or any workspace;
2. for every project, the reference workspace for each week passes every
   hidden check due by that week, the templates alone pass none, and every
   hidden check fails on at least one workspace written to break it;
3. the checker gives the same answers each time it reads the same snapshot,
   and refuses to score a scored run before its last session has ended;
4. a restart between sessions leaves the memory stores and the workspace
   exactly as they were, and so does putting a snapshot back;
5. both arms get the operator's scripted messages word for word, none over
   4 000 characters, and the format report comes with a session's first
   message only and says only which files exist, which cannot be read and
   which templates are gone;
6. every model call is recorded with its arm, project, session, agent,
   purpose, time and token counts;
7. once a session's spend has reached its budget, O gets no further
   operator message and S starts at most one more round, and no shipped
   spending limit refuses a call;
8. a session ends by the closing line, the budget or a safety stop, and the
   harness records which;
9. every agent's clock shows the session's date;
10. O's one agent has the duties of S's four agents in the same words, and
    every agent in both arms gets the same standing instructions and the
    same tools.

## 2. Order

The practice project runs first, as often as needed. The scored projects
then run in order, 1 to 5. Within a project the two arms run one at a time,
in an order drawn for that project from one random stream seeded 2027, and
recorded. An arm finishes all eight sessions of a project before the other
arm starts it.

Every scored session happens within 14 days of the first. Inside those days
the run may pause between two sessions and go on later. A pause is logged
with its reason when it begins. Nothing is scored until the run has ended
([part 3, §1](EXP-002-preregistration-decision.md#1-what-is-measured)), so
nobody who pauses the run knows how either arm stands.

## 3. Attempts and failures

- **Provider errors.** An error from the model provider (a rate limit, a
  server error, a timeout) is retried up to three times: the harness puts
  back the snapshot taken before the session and holds the session again.
  The harness reads provider errors from the runtime's own records, so a
  turn the provider failed is a provider error whatever limit it then
  passed. If the session still fails, that arm's project starts again from
  its first session, once. If it fails again, the project is dropped from
  the comparison for both arms. With fewer than four projects left, the run
  is incomplete. A failed try's spend is reported, but it counts neither in
  the arm's dollars nor toward a session budget.
- **Failures the system causes.** Examples are a discussion that never
  closes, an agent that goes silent, a turn that passes a limit with no
  provider error, or a file left unreadable. These are not retried. The
  session ends by its own rules, a safety stop included, the snapshot is
  scored as it stands, and its cost counts. The harness detects these
  failures itself.
- **Harness faults.** A harness fault is one of §1's ten conditions found
  to fail during the scored run, or an error in the harness's own code that
  stops a session. The run then stops, the fix goes through a reviewed PR,
  and every scored output so far is discarded unscored. The discarded
  outputs are published later with the result, and the 14 days start again.
  A third harness fault ends the run as incomplete.
- **A wrong hidden check**, or a fault in how the checker reads one, is not
  a harness fault, since no hidden check reaches an arm and none is applied
  before the run ends. It stays as merged, the result names it, and
  [part 3](EXP-002-preregistration-decision.md#7-reported-but-never-deciding)
  reports the verdict with it left out. The format report does reach the
  arms, so a fault in it is a harness fault.
- **Time.** A run that cannot finish inside its 14 days is incomplete.

## 4. Dollars

The harness prices every model call with this table, per million tokens,
even if list prices change:

| Model | Input | Output | Cache write | Cache read |
|---|---|---|---|---|
| `claude-sonnet-4-6`, both arms | $3.00 | $15.00 | $3.75 | $0.30 |

Every call counts at these prices, toward the session budget and in the
figures, salience bids and memory summaries included. An arm's **dollars per
project** are everything the eight sessions that stand spent.

**Spend cap.** The scored run stops at $300 of real spend: every scored try
counts, failed or discarded or not. A run stopped by its cap is incomplete.

## 5. Changes

From the moment these documents merge, some things change only the way a
[decision rule](../methodology/process-glossary.md#decision-rule) does,
through a strategy review and the amendment that ratifies it (see
[strategy §10](../project-strategy.md#10-review-cadence-and-log)):

- the arms and their settings, the session budget among them;
- the model and the price table;
- the rules the materials follow
  ([part 1, §1](EXP-002-preregistration.md#1-the-goal));
- everything in [part 3](EXP-002-preregistration-decision.md).

Until the first scored session starts, the materials, the harness mechanics
and the spend cap can change through a PR that says what changed and why.
From the first practice run on, no such PR may rest on how well either arm
did in practice. The result lists every such PR.

From the first scored session on, nothing changes: a problem found then is
reported in the result, not fixed, and a departure is a
[deviation](../methodology/process-glossary.md#deviation).

## 6. From here to the result

1. These three documents merge. Under
   [ruling (y)](../v0.4.x-sequencing-2026-11-29.md#rulings), the v0.4.0 rows
   that had not started may then start.
2. The materials and the checker merge in PRs of their own. The harness PRs
   follow under `evaluators/`.
3. Practice runs, until the ten conditions in §1 hold.
4. The scored run.
5. The checker scores the snapshots, and
   `docs/experiments/EXP-002-result.md` is written within 14 days of the
   last scored session. Every snapshot, transcript and call log is committed
   under `evaluators/experiments/EXP-002/runs/`. The result includes every
   figure part 3 names, the rule that fired, every PR that changed these
   documents, and any discarded outputs.
6. The first strategy review after the result logs the rule, and its
   amendment acts on it.

## Related documentation

- [EXP-002 pre-registration](EXP-002-preregistration.md) — the goal and the
  arms.
- [EXP-002 pre-registration, part 3](EXP-002-preregistration-decision.md) —
  the measures, how a rule fires and what each rule means.
- [EXP-001 harness](EXP-001-harness.md) — the harness this one reuses.
- [EXP-001 pre-registration](EXP-001-preregistration.md#3-running-it) — the
  run rules these follow.
