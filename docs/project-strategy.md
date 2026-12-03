# Project Strategy — Standing Review

> **Status**: 📋 Proposed — an opinion synthesis. It ratifies nothing; acting
> on §6–§8 goes through a [sequencing amendment](methodology/decisions.md#sequencing-amendments).
> **Read under the goal**: since the [Amendment 2026-10-21](v0.4.x-sequencing-2026-10-21.md#amendment-2026-10-21--the-goal-replaces-the-product-reading-and-the-licence-default-applies),
> the project's goal decides, not §4's product reading. Until this document
> is rewritten around the goal, that amendment holds wherever the two disagree.
> **Last reviewed**: 2026-12-02 at `0ce3d522` — the
> [review held after EXP-002's pre-registration merged](project-strategy-review-2026-12-02.md).
> Its four rulings are ratified by the
> [Amendment 2026-12-04](v0.4.x-sequencing-2026-12-04.md#rulings), as rulings (ae) to (ah). The review before
> it, of [2026-11-28](project-strategy-review-2026-11-28.md), is ratified by
> the [Amendment 2026-11-29](v0.4.x-sequencing-2026-11-29.md#rulings).
> **Next review**: the first after EXP-002's result is published, or
> 2027-01-27, whichever comes first — see [§10](#10-review-cadence-and-log).
> The Amendment 2026-11-29 ended the v0.4.0 pause of 2026-11-07
> ([v0.4.0 plan](v0.4.0-plan.md#resumed-in-a-changed-order)), so this
> document's rewrite around the goal no longer waits.
> **Supersedes**: the four September 2026 strategy reviews,
> [#895](https://github.com/mkhomutov/Persatrix/pull/895),
> [#896](https://github.com/mkhomutov/Persatrix/pull/896),
> [#897](https://github.com/mkhomutov/Persatrix/pull/897) and
> [#898](https://github.com/mkhomutov/Persatrix/pull/898). They are closed
> unmerged; everything load-bearing in them is carried here, in the
> [four-reviews companion](project-strategy-four-reviews.md) or in the
> [evidence companion](project-strategy-evidence.md).

## Summary

Four independent reviews reached one diagnosis: excellent engineering, no
users, and a process that cannot notice the difference. They disagreed about
what to do next. This document settles those disagreements, adds what a fifth
check found (§1–§3, kept in its
[four-reviews companion](project-strategy-four-reviews.md)), and turns the
result into a plan with dates and decision rules.

The decision in one paragraph: **finish v0.3.16 by its own cut clauses, then
run one pre-registered experiment before any new release train opens.** The
experiment tests the project's core claim — that a governed multi-agent
discussion with memory beats the simple alternative on quality per dollar.
The wedge, the licence and the fate of the code a wedge does not need are
decided on its result at the first review, not before.

## 1. What the four reviews established

Nine findings, F1 to F9, that all four reviews agreed on, and what all four
would keep. They are in
[the four-reviews companion §1](project-strategy-four-reviews.md#1-what-the-four-reviews-established).

## 2. Where they disagreed, and the resolution

Six questions the reviews split on, and how each was settled: the budget
lease, the memory-boundary work, the wedge, the v0.3.x train, the Rust CLI
and the licence. They are in
[the four-reviews companion §2](project-strategy-four-reviews.md#2-where-they-disagreed-and-the-resolution).
The wedge was settled on #898's sentence, which
[§5](#5-direction-the-working-hypothesis) adopts as the working hypothesis; it
is the sentence §4's last rule names.

## 3. What this synthesis adds

Five checks the reviews did not make, written with this review on
2026-09-11, in [the four-reviews companion §3](project-strategy-four-reviews.md#3-what-this-synthesis-adds).

## 4. The decision framework

**Two readings.** #895 named them: a product meant to find users, or a craft
project where the methodology is the deliverable. The licence,
[RFC 0045](rfcs/0045-open-core-extraction-policy.md) and the
[reserved seams](open-core-reserved-seams.md) commit to the first, so this
document is written under it. If the maintainer chooses the second, only
[§7](#7-methodology-changes) applies. That choice is prior to everything
below and belongs to the maintainer.

**The test.** One experiment, pre-registered here so the outcome cannot be
chosen afterwards. Job: "critique this plan and recommend a decision", 20–30
prompts. Five arms on the same provider and model:

| Arm | Setup |
|-----|-------|
| A | One model call playing every role. |
| B | Persona agents in a channel; salience bid, chair and vote-to-end off, round limit only; memory off. |
| C | Governance on, memory off. |
| D | Governance on, memory on across sessions, the 1 500-token allocator as shipped. |
| D′ | As D with the allocator bypassed: the raw recent transcript in a large cached prefix. |

Scored blind by two people and one LLM judge, on synthesis quality and on
recall of facts planted in earlier sessions (the
[dementia-test](manual-tests/MT-MEMORY-005-dementia-test.md) questions ride
the same arc). Reported as quality per dollar and per minute from the cost
ledger the repository already keeps. The eval harness, offline replay and
lease ledger exist; the missing pieces are a knob for the allocator and a
scorer.

**Decision rules, fixed before the run:**

- If C does not clearly beat A on quality per dollar: stop adding society
  features for this job and reposition on the gate alone — memory that knows
  who may see it — reachable over MCP.
- If C beats A and D does not beat C: the allocator is not the asset. Keep
  the gate, freeze the allocator; the wedge is governed discussion.
- If D beats C and D′ matches D: long context replaces the allocator; same
  disposition.
- If D beats both C and D′: the full stack is justified and the wedge is
  #898's sentence as written.

**Defaults at the first review** ([§10](#10-review-cadence-and-log)): the
licence moves to Apache-2.0 for everything outside the reserved seams unless
a commercial conversation is in progress; the workflow engine (about 3 700
lines, no functional change since June) is frozen and leaves the README
unless the experiment used it.

## 5. Direction: the working hypothesis

Until the experiment reports, the one-sentence direction is:

> **Multi-agent discussions that finish, stay inside a hard budget, and
> respect who is listening.**

First user, by hypothesis: research groups studying how groups of agents
behave, because the licence already allows them and the offline mode and
seeds give them reproducibility. Second: developers whose multi-agent chats
pile on and never finish. The README does not change until the experiment
says which sentence is true.

## 6. Plan for the next ten weeks

In order. Each item is one PR or one live arc unless noted, and names its cut
condition.

1. **Close v0.3.16 small (weeks 1–2).** Ship B1 and B2; A3 flips only on
   its green verdict, as already ruled; C1 and C2 keep their joint cut clause;
   cut D3… (the remaining splits) entirely. No new patch release opens after
   the tag.
2. **Make `MEMORY_BUDGET_TOKENS` configurable (week 2).** A key in
   `config/optimization.yaml` with 1 500 as the default. The experiment needs
   it, and so does anyone on a long-context model.
3. **Build and run the experiment (weeks 3–5).** The arms in
   [§4](#4-the-decision-framework); a committed scoring sheet; the result
   published as `docs/experiments/EXP-001-*.md` with transcripts, whichever
   way it falls.
4. **Ratify the outer-loop gate and the process diet (week 3, in
   parallel).** One sequencing amendment carrying
   [§7](#7-methodology-changes) in full.
5. **Make first contact take five minutes (weeks 5–7).** A Docker image and
   a Go binary attached to every release by CI; one command that runs the
   offline demo; one real transcript and synthesis committed as an example so
   a visitor sees the result before installing. No cut condition: this is the
   cheapest adoption lever in the tree.
6. **Show it to five named people (weeks 6–10).** Dated notes, one file per
   conversation, under `docs/user-research/`. Their count is the first entry
   in the external-evidence section.
7. **One interop slice, chosen by the result (weeks 8–10).** If the wedge is
   governed discussion: RFC 0043's inbound endpoint. If it is the gate: an
   MCP server exposing recall and store with the gate in the path, MIT. Not
   both.
8. **First review (2026-11-30 or the v0.4.0 plan opening).**
   [§10](#10-review-cadence-and-log).

Not on the plan: [RFC 0012](rfcs/0012-protocols-organizations.md)
organizations, [RFC 0028](rfcs/0028-agent-decision-policy-engine.md) decision
engine, RFC 0041, the RFC 0046/0047 extractions, any store migration, any new
language.

## 7. Methodology changes

Written as mechanisms because, as #896 showed, this project executes every
gate and forgets every priority.

1. **An external-evidence section in every sequencing amendment.** Required
   fields: installs by anyone other than the author; issues or PRs from
   anyone else; demos shown, to whom and when; user conversations written up;
   experiment results published. A version whose section is empty may not be
   scoped on internal correctness. Enforced by a check on the newest
   amendment section, not by intention.
2. **Name what you remove.** An amendment that adds a release to a train
   names the release it removes, or the train closes.
3. **A patch release gets one document.** Plan, scope locks and checklist in
   one file under the word cap; release-prep PRs 0–4 fold into the last
   implementation PR and the tag PR; the post-release follow-up is the first
   section of the next plan.
4. **The file cap becomes a warning at 500 and a gate at 800.** The near-cap
   notice stays. Splits happen at real seams when a file is being edited for
   another reason, never as a pre-release sweep.
5. **This document is reviewed on a schedule** ([§10](#10-review-cadence-and-log)).
   Each review is a PR that updates the log, the numbers in the evidence
   companion, and the decision rules if evidence changed them.

## 8. Implementation changes

| Change | Why | When |
|--------|-----|------|
| `MEMORY_BUDGET_TOKENS` read from `config/optimization.yaml` | The experiment's knob; the first thing a long-context user changes. | Week 2 |
| Experiment harness: a per-run switch for governance and memory, plus a scorer | [§4](#4-the-decision-framework) | Weeks 3–5 |
| Release artifacts: image, binary, one-command demo, committed transcript | [§6](#6-plan-for-the-next-ten-weeks) item 5 | Weeks 5–7 |
| Rust CLI frozen and removed from the quickstart | [four reviews §2](project-strategy-four-reviews.md#2-where-they-disagreed-and-the-resolution) | Week 5, with the artifacts |
| Workflow engine frozen and removed from the README pitch | No functional change since June; on no candidate wedge | First review |
| RFC 0046 re-targeted: the lease ships inside the governance core's extraction, not alone | [four reviews §2](project-strategy-four-reviews.md#2-where-they-disagreed-and-the-resolution) | First review |
| One interop slice: RFC 0043 or an MCP memory server | [§6](#6-plan-for-the-next-ten-weeks) item 7 | Weeks 8–10 |
| Trust score: evidenced by the experiment, or the schema and decay logic retired | #897: a float rendered as one prompt line; no eval shows it changes behaviour | First review |

## 9. What not to do

- Do not open v0.4.0, or another v0.3.x patch, before the experiment reports.
- Do not extract the budget lease alone.
- Do not add a language, a store, or a kind of release document.
- Do not count progress in releases or documents. Twenty-one releases and no
  users is the clearest signal in all four reviews.
- Do not rewrite the README on a guess. It changes once, on the experiment's
  result.

## 10. Review cadence and log

This is a standing document. It is reviewed:

- at every sequencing amendment — the amendment cites the current review and
  fills the external-evidence section;
- at least every eight weeks, and by 2026-11-30 for the first review;
- whenever an experiment reports or a first outside user appears.

A review re-runs the evidence companion's commands, updates the verification
column in the four-reviews companion's
[§1](project-strategy-four-reviews.md#1-what-the-four-reviews-established),
records any decision rule that fired, lists every addition boarded by
[ruling (u)](v0.4.x-sequencing-2026-10-21.md#rulings), beside its experiment's result once published,
takes up what an amendment passed to it ([rulings (aa) and (ac)](v0.4.x-sequencing-2026-11-29.md#rulings)
passed the Rust CLI and the workflow engine, and the trust score, to the
[review of 2026-12-02](project-strategy-review-2026-12-02.md#3-the-maintainers-rulings),
which answered both),
and appends a row below. A review that
changes a decision is ratified by the sequencing amendment that acts on it,
not by this file.

| Date | Tree | What changed | Decision rules fired |
|------|------|--------------|----------------------|
| 2026-09-11 | `cbeea7bc` | Written from PRs #895–#898, all closed unmerged. | None; the experiment has not run. |
| 2026-09-12 | `604fab72` | The maintainer chose the product reading. [Amendment 2026-09-12](v0.3.x-sequencing.md#amendment-2026-09-12--close-v0316-small-then-measure-before-any-train-opens) ratifies §6 items 1–4, §7 items 1–4 as rulings, and §8's RFC 0046 row; K1 rides v0.3.16 as a cuttable fold-in. | None; the experiment has not run. |
| 2026-10-18 | `c6ef01d5` | The maintainer named the project's goal: a society of AI agents that pursues long, hard goals. [Amendment 2026-10-18](v0.3.x-sequencing.md#amendment-2026-10-18--a-society-that-pursues-long-goals-exp-001-measures-v040-opens) ratifies it, turns EXP-001 from the gate into a measurement and opens v0.4.0 as already defined. By the route EXP-001's pre-registration §5 sets, this review also changes two things the pre-registration's part 2 says: what a fired rule decides, alike for all four rules, and that the first review after the result receives it. Only the outside-use figures were measured again. | None; the scored run has not started. |
| 2026-10-20 | `04bc24d0` | **The first review**, held at the [v0.4.0 plan](v0.4.0-plan.md) opening (ruling (r) of [v0.4.0's shape](v0.4.x-sequencing.md#rulings)). The evidence was re-run and the four reviews' findings re-verified: F5 half holds, since the file cap became a warning (ruling (e)) but files still cluster just under 500, and the rest stand. Two rulings and one default, for the [sequencing Amendment 2026-10-21](v0.4.x-sequencing-2026-10-21.md#amendment-2026-10-21--the-goal-replaces-the-product-reading-and-the-licence-default-applies) to ratify. The maintainer's goal replaces the product reading (ruling (g)), and the strategy is rewritten around it in a later PR. §4's licence default applies, since no commercial conversation is in progress, so everything outside the reserved seams moves to Apache-2.0. §4's other default, sent with them: the workflow engine is frozen, since EXP-001 does not use it, and leaves the README when ruling (j) next allows a rewrite. Until that amendment, the External evidence rule and the README rule keep binding. No governance-core extraction is ordered, so RFC 0046 stays where ruling (c) left it (§8). The trust score (§8) waits for EXP-001's result. §6 items 1, 2 and 4 are done; item 3's harness is built and its scored run not started; items 5–7 have not started. | None; the scored run has not started. |
| 2026-11-28 | `9ec80213` | **The review after EXP-001's result**, in full in [a file of its own](project-strategy-review-2026-11-28.md). The evidence was re-run and the four reviews' findings re-verified: F6 no longer holds as written, since EXP-001 compared the system with one model call; F5 half holds, as before; the rest stand. Nothing has boarded by ruling (u). The maintainer gave six rulings, which the [sequencing Amendment 2026-11-29](v0.4.x-sequencing-2026-11-29.md#rulings) ratifies as rulings (y) to (ad): the society work goes on, with EXP-002's pre-registration ahead of any v0.4.0 row not yet started; the pause ends when that amendment merges; no extraction is ordered, no component is retired, and the Rust CLI and the workflow engine stay frozen; four small rulings ride the amendment; the trust score stays, unevidenced; the next review follows EXP-002's pre-registration. | None as registered: two AI raters scored in the two people's place. On the AI-scored figures, rule 1. |
| 2026-12-02 | `0ce3d522` | **The review after EXP-002's pre-registration merged**, in full in [a file of its own](project-strategy-review-2026-12-02.md). The evidence was re-run four days after the last measurement, and the four reviews' findings read as they did then. Nothing has boarded by ruling (u); the pre-registration lets two goal-audit proposals take that route, reminders and reflection. The maintainer gave four rulings, which the [Amendment 2026-12-04](v0.4.x-sequencing-2026-12-04.md#rulings) ratified: the Rust CLI and the workflow engine are not removed and stay frozen, and that question closes; the trust score is to be retired by PRs of its own ([ISSUE-0291](issues/ISSUE-0291-trust-score-is-seeded-and-stored-and-the-runtime-never-changes-it.md)); nothing boards by ruling (u) yet; the next review follows EXP-002's result. | None; EXP-002's scored run has not started. |

## Related documentation

- [The four reviews](project-strategy-four-reviews.md) — §1–§3 in full, and
  the four reviews' recommendation ledger.
- [The review of 2026-11-28](project-strategy-review-2026-11-28.md) — the
  rule it logs from EXP-001's result, that rule's limits, and the
  maintainer's six rulings.
- [The review of 2026-12-02](project-strategy-review-2026-12-02.md) — held
  after EXP-002's pre-registration merged: what can now board by ruling (u),
  and the maintainer's four rulings.
- [Evidence companion](project-strategy-evidence.md) — the commands behind
  most numbers, and the perishable market claims.
- [v0.3.x sequencing](v0.3.x-sequencing.md) — the amendments the §10 log
  cites.
- [Release cycle](methodology/release-cycle.md) and
  [Decisions](methodology/decisions.md) — the process §7 changes.
- [RFC 0045](rfcs/0045-open-core-extraction-policy.md),
  [RFC 0046](rfcs/0046-budget-lease-extraction.md),
  [RFC 0043](rfcs/0043-inbound-agent-interop-endpoint.md) — the RFCs §4 and
  §8 name.
- [MT-MEMORY-005](manual-tests/MT-MEMORY-005-dementia-test.md) — the recall
  questions the experiment reuses.
