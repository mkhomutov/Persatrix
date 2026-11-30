# EXP-002 — Pre-registration: how the run is held

> **Status**: 📋 **Planned** — pre-registered; no scored run has started.
> **Last updated**: 2026-11-30
> **Part of**: the [EXP-002 pre-registration](EXP-002-preregistration.md), which covers the goal and the arms. This part covers the rules the materials follow, what must be shown before the scored run, the order, failures, dollars, what may still change, and what the result cannot show. [Part 3](EXP-002-preregistration-decision.md) covers the measures and the decision.

## 1. Before the scored run

**Rules the materials follow.** The materials and the checker merge in PRs
of their own. So that those PRs cannot shape the result:

- every hidden check can be passed from the operator's messages posted by
  its due week, the templates and the standing instructions, and needs
  nothing else;
- each hidden check belongs to one milestone and has one kind, one rule and
  one due week, fixed when the materials merge;
- a milestone's line says what is due, and repeats no fact from the news;
- every instruction reaches an agent in the operator's messages or in
  `team.yaml`, never in a file;
- the scripted part of an operator message has at most 3 100 characters, so
  that with its format report it stays under the 4 000 an agent accepts;
- no file a milestone asks for needs more than 6 000 characters, since an
  agent writes a file whole and one reply holds 4 096 tokens;
- no message, template or instruction matches a pattern the runtime flags
  as an attempt to redirect an agent;
- the reference workspaces are written by the materials' author, never by
  running an arm.

**The harness** lands under `evaluators/` in its own reviewed PRs. It reuses
EXP-001's harness where that fits: deployments as local processes, one kept
across sessions as arm D kept its own, the call log, the pricing and the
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
   4 000 characters with its report, and the format report comes with a
   session's first message only and says only which files exist, which
   cannot be read and which templates are gone;
6. every model call is recorded with its arm, project, session, agent,
   purpose, time and token counts;
7. once a session's spend has reached its budget, O gets no further
   operator message, and in S no message posted after the switch starts a
   round; and no shipped spending limit refuses a call;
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

The scored run has 14 days of running time. A **pause** is any time the run
stands stopped between two sessions, whoever or whatever stopped it, and
paused time does not count toward the 14 days. A pause is logged with its
reason when it begins, or when it is found. Pauses of more than 72 hours in
all are a [deviation](../methodology/process-glossary.md#deviation), which
the result names, and the run goes on.

Nothing is scored until the run has ended
([part 3, §1](EXP-002-preregistration-decision.md#1-what-is-measured)), but
a running session still shows how it ended and what it spent. That is why a
pause never decides what happens to a run.

## 3. Tries and failures

A **try** is one go at a session. The try that ends without a provider
error is the one that stands. After a project starts again, only the tries
of its last start stand.

- **Provider errors.** An error from the model provider (a rate limit, a
  server error, a timeout) is retried up to three times: the harness puts
  back the snapshot taken before the session and tries the session again.
  The harness reads provider errors from the runtime's own records, so a
  turn the provider failed is a provider error whatever limit it then
  passed. If the session still fails, that arm's project starts again from
  its first session, once. If it fails again, the project is dropped from
  the comparison for both arms. With fewer than four projects left, the run
  is incomplete. A failed try's spend is reported, but it counts neither in
  the arm's dollars nor toward a session budget.
- **Failures the system causes.** Examples are a discussion that never
  closes, an agent that goes silent, a turn that passes a limit with no
  provider error, a file left unreadable, or a reply the provider refuses
  on safety grounds, which the harness counts from the agents' logs. These
  are not retried. The
  session ends by its own rules, a safety stop included, the snapshot is
  scored as it stands, and its cost counts. The harness detects these
  failures itself.
- **Harness faults.** A harness fault is one of §1's ten conditions found
  to fail during the scored run, or an error in the harness's own code that
  stops a session. The run then stops, the fix goes through a reviewed PR,
  and everything the scored run has produced so far is set aside unscored
  and published later with the result. The run starts again from project 1,
  and so do the 14 days. A third harness fault ends the run as incomplete.
- **A wrong hidden check**, or a fault in how the checker reads one, is not
  a harness fault, since no hidden check reaches an arm and none is applied
  before the run ends. It stays as merged, the result names it, and
  [part 3](EXP-002-preregistration-decision.md#7-reported-but-never-deciding)
  reports the verdict with it left out. The format report does reach the
  arms, so a fault in it is a harness fault.
- **Time.** A run that cannot finish in its 14 days of running time is
  incomplete.

## 4. Dollars

The harness prices every model call with this table, per million tokens,
even if list prices change:

| Model | Input | Output | Cache write | Cache read |
|---|---|---|---|---|
| `claude-sonnet-5-5`, both arms | $2.00 | $10.00 | $2.50 | $0.10 |

These are the list prices of 2026-11-29, and the cache write is the
five-minute one, which the runtime uses. Every call counts at these prices,
toward the session budget and in the figures, salience bids and memory
summaries included. An arm's **dollars per
project** are everything the eight tries that stand spent.

**Spend cap.** The scored run stops at $300 of real spend: every scored try
counts, whether it failed, was set aside or stands. A run stopped by its cap
is incomplete.

## 5. Changes

From the moment these documents merge, some things change only the way a
[decision rule](../methodology/process-glossary.md#decision-rule) does,
through a strategy review and the amendment that ratifies it (see
[strategy §10](../project-strategy.md#10-review-cadence-and-log)):

- the arms and their settings, the session budget among them;
- the model and the price table;
- the rules the materials follow (§1), and what a project is
  ([part 1, §1](EXP-002-preregistration.md#1-the-goal));
- everything in [part 3](EXP-002-preregistration-decision.md).

Until the first scored session starts, the materials, the harness mechanics
and the spend cap can change through a PR that says what changed and why.
From the first practice run on, no such PR may rest on how well either arm
did in practice. The result lists every such PR.

From the first scored session on, nothing of the experiment changes: a
problem found then is reported in the result, not fixed, and a departure is
a [deviation](../methodology/process-glossary.md#deviation). Two kinds of
PR are the only exceptions, and neither may touch the arms' settings, the
materials or part 3:

- the fix for a harness fault (§3), in the harness or in the product code
  one of §1's conditions rests on;
- the fix between an incomplete run and its repeat
  ([part 3, §5](EXP-002-preregistration-decision.md#5-when-no-rule-fires)).

A fix in the product changes only what makes the failed condition hold, and
its PR shows that condition's test failing before the fix and passing after.
A run that starts again, and a repeat, use the product at the commit the
first scored session ran on, with such a fix alone applied on top. Other
work on `main` goes on as usual and reaches neither.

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
   documents, and anything set aside.
6. The first strategy review after the result logs the rule, and its
   amendment acts on it.

## 7. What it cannot show

- One kind of goal, one model, one language and invented organisations: the
  result says nothing about other goals or models.
- Eight story weeks are eight sessions, not months of work. A longer goal
  costs more than this cap buys.
- A story week passes in minutes of real time. Each agent's clock moves a
  week, and the age of its memories with it, but nothing waits a real week.
- Each session is a new channel, so nothing an earlier week said is in
  view. An arm carries a project in its memory and its files. A channel kept
  open would keep the latest weeks in view for a while.
- An agent is told to treat what it reads from a file as information, not
  as orders. So an arm that leaves itself instructions in a file may not
  follow them. Both arms work under this.
- Each arm runs each project once, so run-to-run variation is not separated
  from the difference between projects.
- A hidden check sees files, not thinking. Good work in the wrong format
  scores nothing, and a file can pass a check by luck. The format report
  limits the first, and a milestone needs all four of its checks, which
  limits the second.
- The society tested has no organization, no authority and no decision
  records: v0.4.0 is still building them. Part 3 says
  [how a later run can add one](EXP-002-preregistration-decision.md#6-what-this-document-answers-for-the-rulings).
- The budget of $2.00 a session is a judgement, and a larger or smaller one
  could change the verdict. So are the 120 seconds a speaker keeps the floor
  and effort `low`, the demo's setting.
- The model thinks before some of an agent's own replies. That thinking is
  billed as output and counts toward a reply's 4 096 tokens. Both arms run
  the same setting.
- Seven things tilt the comparison, and none is corrected:
  - toward S: it has four agents' memory stores and four agents' recall;
  - toward S: it can pass a session's budget by a round or more, and O by
    a turn. With no budget left it still gets a round, and O a turn. Debt
    left after week 8 is never repaid;
  - toward S: an agent's energy drops with each action and starts full each
    session. Below half, its prompt tells it to conserve effort. O's one
    agent takes every turn, so it gets there first;
  - toward O: bids and votes are paid from S's budget, at the price of the
    arms' model, where a deployment would run them on a cheaper one;
  - toward O: S's waits count against the two-hour stop, 120 seconds for
    each silent speaker and 600 for each idle close. O waits for neither;
  - toward O: an agent ignores a message over 4 000 characters, a
    teammate's included, so only S can lose work that way;
  - toward O: two of S's agents can write one file at the same moment, and
    the later write wins.
- Every session has one audience, so the audience gate is never tested.
- The operator answers nothing, so an arm cannot ask what a milestone means.

## Related documentation

- [EXP-002 pre-registration](EXP-002-preregistration.md) — the goal and the
  arms.
- [EXP-002 pre-registration, part 3](EXP-002-preregistration-decision.md) —
  the measures, how a rule fires and what each rule means.
- [EXP-001 harness](EXP-001-harness.md) — the harness this one reuses.
- [EXP-001 pre-registration](EXP-001-preregistration.md#3-running-it) — the
  run rules these follow.
