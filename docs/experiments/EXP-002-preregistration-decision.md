# EXP-002 — Pre-registration: measures and the decision

> **Status**: 📋 **Planned** — pre-registered; no scored run has started.
> **Last updated**: 2026-11-30
> **Part of**: the [EXP-002 pre-registration](EXP-002-preregistration.md), which covers the goal and the arms; [part 2](EXP-002-preregistration-run.md) covers how the run is held. This part covers how progress is measured, which decision rule fires, what each rule means for the project, and what rulings (aa), (ac) and (u) ask of these documents.

## 1. What is measured

Nothing is scored while the run is going. Once the last scored session has
ended, the checker applies every hidden check of a project to each of its
weekly snapshots: the checks due that week, the checks due later and the
checks already passed. Until then nobody reads a scored workspace, snapshot
or transcript, and the harness detects failures itself. So nobody knows the
tally while the run can still be paused or stopped.

When a session was tried again after a provider error, the snapshot of the
try that stands is the one that counts. So for each arm, project, week and
hidden check there is one answer, pass or fail. Everything below is counted
from those answers.

- A milestone is **reached** when all of its checks pass in the snapshot of
  the week it is due. Passing earlier or later does not make up for failing
  then.
- It is **reached late** when it was not reached, and all of its checks pass
  in some later snapshot.
- It is **kept** when all of its checks pass in the last snapshot. A
  milestone can be reached and not kept: a later edit can break files that
  passed.
- A week **shows progress** when its snapshot passes at least one check that
  no earlier snapshot of that project passed.
- An arm's **last week of progress** on a project is the last week that
  shows progress, or 0 if none does.
- An arm **stalls** on a project when its last week of progress is before
  week 8 and at least one check has never passed. It stalled in the week
  after its last week of progress.

## 2. Why no rater scores it

EXP-001's result rests on raters: an
[LLM judge](../methodology/process-glossary.md#llm-judge) and two
[AI raters](../methodology/process-glossary.md#ai-rater), all from the arms'
provider, so their agreement is not an independent check
([its result](EXP-001-result.md)). EXP-002 has no rater. A milestone is a set
of rules that a script applies to files, and the rules are fixed before the
run. Anyone can run the checker again on the published snapshots and get the
same answers. So there is no rater to blind, no agreement figure and no
scoring period. The price is that a hidden check sees only what a rule can
read ([part 2, §7](EXP-002-preregistration-run.md#7-what-it-cannot-show)).

## 3. How a rule fires

Both arms get the same budget, so the decision compares what each reaches
with it. An arm that leaves money unspent while milestones are missed has
stopped early, and that is what the experiment looks for. No price is put on
a milestone: a project's whole budget is $16, and any price worth naming
would outweigh it.

- An arm's **score** on a project is the number of milestones it reached,
  from 0 to 8.
- Each project gives a **project difference**: S's score minus O's.
- The **interval** is the average of the project differences, plus or minus
  t × their standard deviation ÷ √n. Here n is the number of projects
  compared, normally 5, the standard deviation divides by n − 1, and t is
  the 97.5th percentile of Student's t with n − 1 degrees of freedom: 2.776
  for five projects, 3.182 for four. When every project difference is the
  same, the standard deviation is 0 and the interval is the average alone.

Projects, not milestones, are the unit. All eight milestones of a project
share one run of each arm, one set of memories and one set of files, so
treating them as independent would make the interval too narrow.

The verdicts:

- S **beats** O when the whole interval is above zero.
- O **beats** S when the whole interval is below zero.
- **No difference is shown** when the interval includes zero.
- S **clearly beats** O when S beats O and the average project difference is
  at least 1: one more milestone in eight.

[§5](#5-when-no-rule-fires) is tested first. If the run is neither
incomplete nor uninformative, these tests follow in order, and the first
that applies fires its rule:

1. **S does not beat O**: rule 1 fires. The result says which it was: O
   beats S, or no difference is shown.
2. **S beats O, but not clearly**: rule 2 fires.
3. **Otherwise**, S clearly beats O: rule 3 fires.

The society carries the burden of proof, as the discussion did in EXP-001.
It is the larger system, and the only measurement so far went against it.

**How this reads ruling (k) and its amendment's table.** The first three
phrases below are from the EXP-002 row of the Amendment 2026-10-18's decision
table, and the fourth is from ruling (k) itself. These readings are fixed
when these documents merge, before any run.

- **"One goal that takes weeks."** One kind of goal, run as five projects
  so that a difference can be told from chance. Each takes eight weeks of
  the story calendar.
- **"Milestones reached per dollar."** Reported
  ([§7](#7-reported-but-never-deciding)), never deciding. The two arms get
  equal budgets, so milestones reached already compares them for the same
  money, and a ratio would reward an arm for stopping early.
- **"How long each keeps making progress."** Reported, never deciding. The
  last week of progress is one number that a single late check can move by
  weeks. It explains a verdict and is too coarse to give one. So a rule
  fires on what an arm reaches on time, and no rule's wording claims more.
- **"It gates no release."** No release waits for the run or its result, and
  no work already scoped is stopped. Rule 1 stops only the scoping of new
  society features, which is a choice of what to build next, as EXP-001's
  rule 1 was for its job.

## 4. What each rule means for the project

Ruling (k) asks this document to say what each outcome means. A rule binds
from the amendment that ratifies the strategy review logging it.

- **Rule 1: the society has not shown it reaches more.**
  - *What it says to build.* No amendment scopes a new society feature until
    a strategy review has read the published transcripts and named why the
    society did not reach more, and an amendment has ratified what that
    review orders. The review that logs the rule may be that review. The
    amendment that ratifies it may then scope a society feature only if the
    review's record names the cause, cites the transcripts it read and
    orders that feature: what rule 1 asks for is the reading, not a wait. A society feature is one
    that only a channel of two or more agents uses: discussion governance,
    organizations, and authority and directives between agents. Work that
    one agent uses alone is not stopped: memory, tools, decision records,
    security and the audience gate. v0.4.0 is not stopped either: its scope
    was set before the result.
  - *What it says to claim.* The README gives the average project
    difference and its interval, and says they do not show the society
    reaching more. If O beats S, it says that.
- **Rule 2: the society reaches more, by a little.** It reaches more
  milestones on time, by fewer than one in eight. The society work goes on
  in the order already ruled. The README may give the average and its
  interval, with the limits of
  [part 2, §7](EXP-002-preregistration-run.md#7-what-it-cannot-show).
- **Rule 3: the society reaches at least one more milestone in eight, on
  time.** That is the first measured support for the goal's claim, on this
  kind of goal and with this model. The society work goes on. The README may
  say that the society reached at least one more milestone in eight on
  time, with those limits, and gives beside it how long each arm kept
  making progress.

Under every rule, an addition argued from the goal still boards only by
ruling (u)'s route. No rule changes the goal, which
[ruling (g)](../v0.3.x-sequencing.md#amendment-2026-10-18--a-society-that-pursues-long-goals-exp-001-measures-v040-opens)
leaves to the maintainer. No rule reopens EXP-001: no society features are
added for the plan-critique job.

## 5. When no rule fires

Two tests come before §3's, in this order. When no rule fires, the project
stands where it stood: EXP-001's rule is the only one logged, the README
claims nothing from EXP-002, and the order of work does not change.

**Incomplete.** A run is incomplete when the spend cap stops it, when fewer
than four projects survive, when the harness fails a third time, or when it
cannot finish in its 14 days of running time
(see [part 2](EXP-002-preregistration-run.md#3-tries-and-failures)). An
incomplete run fires no rule. It is repeated once, whole, under these same
documents and in a new 14 days. Nobody chooses whether: the repeat is part
of this pre-registration. A pause cannot make a run incomplete: paused
time does not count toward the 14 days
([part 2, §2](EXP-002-preregistration-run.md#2-order)).

Between a run and its repeat the only change is the PR that
[part 2, §5](EXP-002-preregistration-run.md#5-changes) allows. If the cap stopped
it, the repeat's cap is $600. The first run's snapshots are published with
the repeat's result, not before, and scored then for the record. A second
incomplete run is published and scored for the record too, and fires no
rule.

**Uninformative.** A complete run is uninformative in exactly two cases:

- too easy: O's average score over the projects compared is above 7, and O
  does not beat S;
- too hard: both arms' average scores are below 1.

The first case is lopsided on purpose. Near the top there is no room for S
to show a clear lead, but there is room for it to fall behind, and rule 1
then fires.

An uninformative run fires no rule and is published as it is. It is not
repeated: the goal needs new materials, and so a new pre-registration.

## 6. What this document answers for the rulings

**The Rust CLI and the workflow engine (ruling aa).** Neither arm uses
either. The harness starts the orchestrator and the agents as local
processes, as EXP-001's did, and calls the orchestrator's REST API itself.
No workflow is defined, planned or run: the agents get their work as channel
messages.

**The trust score (ruling ac).** This document names no comparison that
isolates the trust score (the
[trust level](../ai-glossary.md#trust-level)), because in a channel there is
nothing to compare:

- The only thing in the runtime that reads the score is one line of a
  persona agent's prompt. That line is shown only for a peer the agent has
  finished a direct message with, so in a project's channels it never
  appears.
- Nothing changes the score after its seed in the configuration. The
  functions that would update it and decay it are called only by tests.

An arm with the score and an arm without it would send the model the same
prompts. So under ruling (ac) the review after these documents merge retires
the schema and the decay logic.

**Goal-audit proposals (ruling u).** The v0.4.0 plan's
[goal audit](../v0.4.0-plan.md#the-goal-audit-and-the-first-strategy-review)
proposes six additions. For each one these documents carry, ruling (u) asks
for the comparison that isolates it and the outcome that counts against it.

| Proposal | Carried | The count it must raise, or why it is not carried |
|---|---|---|
| [RFC 0021](../rfcs/0021-persona-temporal-awareness.md) Phase 3: reminders for commitments | Yes | Deferred-request checks that pass in the snapshot of their due week: 4 a project |
| [RFC 0027](../rfcs/0027-reflection-driven-consolidation.md): reflection | Yes | Long-range checks due in weeks 5 to 8 that pass in the snapshot of their due week: 6 a project |
| [ISSUE-0161](../issues/ISSUE-0161-silent-reply-on-a-handed-over-autonomous-turn-stalls.md): a silent turn stalls a discussion | No | Its cause is not known, so no arm can switch a fix on and off. §7 reports how often it happened. |
| [ISSUE-0186](../issues/ISSUE-0186-persona-memory-has-no-capacity-bound.md): memory has no capacity bound | No | Eight sessions reach no bound. §7 reports the size of each memory store. |
| [ISSUE-0157](../issues/ISSUE-0157-persona-calls-share-one-workflow-budget.md) and [ISSUE-0156](../issues/ISSUE-0156-standing-timer-unbounded.md): the shared budget and the standing timer | No | The run turns the shipped limits off and uses no timer, so it meets neither. |

A carried proposal is tested by an **addition leg**, held only once an
amendment has boarded the proposal:

- **New projects.** Five new projects are written as
  [part 1, §1](EXP-002-preregistration.md#1-the-goal) describes, to the
  rules of [part 2, §1](EXP-002-preregistration-run.md#1-before-the-scored-run),
  before the addition's first PR. The main run's projects are public by then, so an
  addition could be built to pass them. The new ones stay unpublished until
  the addition's last PR has merged, and a hash of their files is published
  first, so they cannot change in between.
- **Two arms.** Both are the society, on the build that ships the addition:
  one with the addition on, one with it off. Everything else follows these
  documents, with a spend cap of $300 for the leg.
- **The comparison.** An arm's score on a project is the table's count. The
  project difference, the interval and "beats" are §3's. "Clearly beats" is
  not used.
- **The outcome that counts against it.** The leg gives a verdict, and the
  arm with the addition does not beat the arm without it. Under ruling (u)
  that outcome is the addition's cut clause.
- **No verdict.** An incomplete leg gives none and is repeated once, as §5
  says. A leg gives none either when the arm without the addition already
  scores the most the count allows in at least four projects. No verdict
  neither clears the addition nor cuts it.

A leg's result is published the way the main result is.

v0.4.0's organization is not a goal-audit proposal, and it needs no leg to
stay in scope. Once v0.4.0 is tagged, a leg can still measure it the same
way: S with an organization against S without one, scored on milestones
reached.

## 7. Reported, but never deciding

- For each arm and project:
  - milestones reached, reached late and kept;
  - hidden checks that pass in the snapshot of their due week, by kind;
  - the last week of progress, and whether and when the arm stalled;
  - dollars, and milestones reached per dollar.
- For each arm and week, the hidden checks passed for the first time: the
  curve that shows how long each arm keeps going.
- Every project difference.
- §3's interval, and whether it is above or below zero, with two other
  scores in place of milestones reached: hidden checks that pass in the
  snapshot of their due week, and milestones kept.
- The verdict with every hidden check found wrong left out.
- The share of each arm's dollars that salience bids and memory summaries
  took.
- For each session:
  - how it ended: the closing line, the budget or a safety stop;
  - its spend, how far it passed its budget, and any debt it carried;
  - how each of S's discussions ended: vote, depth cap, round limit, cost,
    the idle window of 600 quiet seconds, or left open by the budget's
    switch;
  - the turns that passed a limit, and which limit;
  - the bids and memory summaries cut off at their size limit, counted as
    calls whose output tokens reach it;
  - any wait for work to settle that ran out;
  - the replies the provider refused;
  - each agent's energy at the end.
- Every pause of the run, with the reason logged when it began.
- How many of S's discussions the idle window closed after a silent turn
  (ISSUE-0161).
- The size of each agent's memory stores at each snapshot (ISSUE-0186).

## Related documentation

- [EXP-002 pre-registration](EXP-002-preregistration.md) — the goal and the
  arms; [part 2](EXP-002-preregistration-run.md) — how the run is held.
- [EXP-001 pre-registration, part 2](EXP-001-preregistration-scoring.md) —
  the interval and the order of tests this document follows.
- [Sequencing Amendment 2026-10-21](../v0.4.x-sequencing-2026-10-21.md#rulings)
  — ruling (u), the route by which a goal-audit proposal boards.
- [Sequencing Amendment 2026-11-29](../v0.4.x-sequencing-2026-11-29.md#rulings)
  — rulings (aa) and (ac), which §6 answers.
- [The review of 2026-11-28](../project-strategy-review-2026-11-28.md) — what
  EXP-001's rule decided, and why EXP-002 comes before the rows not started.
