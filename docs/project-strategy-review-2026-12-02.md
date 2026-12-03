# Project Strategy — The Review of 2026-12-02

> Companion to the [standing strategy review](project-strategy.md): the record
> of the review that [ruling (ad)](v0.4.x-sequencing-2026-11-29.md#rulings)
> set, the first after
> [EXP-002's pre-registration](experiments/EXP-002-preregistration.md) merged
> ([#1154](https://github.com/mkhomutov/Persatrix/pull/1154)). It was logged
> on 2026-12-02 at `0ce3d522`, where its figures were measured.
> [§3](#3-the-maintainers-rulings) says what was put to the maintainer
> before that merge and what after it. Its row in the
> standing review's [log](project-strategy.md#10-review-cadence-and-log) is
> the summary. The [Amendment 2026-12-04](v0.4.x-sequencing-2026-12-04.md#rulings) ratifies its four rulings,
> as rulings (ae) to (ah), and says how the trust score's retirement lands.
> The figures the review
> measured again are in [§5](#5-what-was-measured-again),
> and the findings it re-verified in the
> [four-reviews companion](project-strategy-four-reviews.md#1-what-the-four-reviews-established).

## 1. The rule it logs

None. EXP-002 is pre-registered, and no scored run has started. Its
materials, its checker and its harness are not written yet.

EXP-001's rule 1, logged on
[2026-11-28](project-strategy-review-2026-11-28.md#1-the-rule-it-logs), still
binds as before: no society features are added for the plan-critique job.

Two rulings passed work to this review, and both turn on what the
pre-registration says. So this is what it fixed:

- **Two arms.** One persona agent works alone. Four persona agents work as a
  governed channel. Both get the same model, the same tools and the same
  money: $2.00 a session.
- **One kind of goal.** Five projects, each eight weeks of the story
  calendar, with one milestone due each week.
- **A script scores.** Four hidden checks decide whether a milestone was
  reached. No rater and no judge takes part.
- **Three rules**, read in order, and what each means for the project
  ([part 3, §4](experiments/EXP-002-preregistration-decision.md#4-what-each-rule-means-for-the-project)).
  Rule 1 stops only the scoping of new society features, until a review has
  read the transcripts. No rule stops v0.4.0.
- **Its reading of ruling (k).** Milestones per dollar and how long an arm
  keeps making progress are reported and decide nothing
  ([part 3, §3](experiments/EXP-002-preregistration-decision.md#3-how-a-rule-fires)).

## 2. What has boarded by ruling (u)

Nothing. No amendment has been written since 2026-11-29, so no addition has
taken that route, and there is no result to set beside one.

What changed is that two additions can now take it. The v0.4.0 plan's
[goal audit](v0.4.0-plan.md#the-goal-audit-and-the-first-strategy-review)
proposes six.
[Ruling (u)](v0.4.x-sequencing-2026-10-21.md#rulings) asks three things of
each: that a goal audit proposes it, that the amendment says how it serves
the goal, and that the amendment names an experiment whose merged
pre-registration names the comparison that isolates it and the outcome that
counts against it. The pre-registration
[gives its half of the third](experiments/EXP-002-preregistration-decision.md#6-what-this-document-answers-for-the-rulings)
for two of the six:

| Proposal | Carried by the pre-registration | Boarded |
|---|---|---|
| [RFC 0021](rfcs/0021-persona-temporal-awareness.md) Phase 3: reminders for commitments | Yes | No |
| [RFC 0027](rfcs/0027-reflection-driven-consolidation.md): reflection | Yes | No |
| [ISSUE-0161](issues/ISSUE-0161-silent-reply-on-a-handed-over-autonomous-turn-stalls.md): a silent turn stalls a discussion | No: its cause is not known | No |
| [ISSUE-0186](issues/ISSUE-0186-persona-memory-has-no-capacity-bound.md): memory has no capacity bound | No: eight sessions reach no bound | No |
| [ISSUE-0157](issues/ISSUE-0157-persona-calls-share-one-workflow-budget.md) and [ISSUE-0156](issues/ISSUE-0156-standing-timer-unbounded.md): the shared budget and the standing timer | No: the run meets neither | No |

A carried proposal is tested by a leg of its own: five new projects, the
society with the addition against the society without it, and a spend cap
of $300. That leg needs the main run's harness first.

## 3. The maintainer's rulings

Each was put to the maintainer as a recommendation with its reason, twice.
The first time was on 2026-11-30, while #1154 was still open, and the
maintainer accepted all four as put. The recommendations were written
against the pre-registration as that pull request held it, and it merged
with that text unchanged.

A check of the draft then found two reasons for the first ruling wrong. The
workflow engine's executor package was said to carry direct-message chat,
which it does not. The counts of manual tests and guides that show a CLI
command were too low. The check also found that the list of what the second
ruling removes was short, and that
[ruling (ad)](v0.4.x-sequencing-2026-11-29.md#rulings) has this review
follow the merge. So on 2026-12-02, after #1154 merged, the four were put
again with the reasons as they stand below, and the maintainer confirmed
each.

Three things in the rulings themselves changed between the two rounds.
The first ruling's reopening trigger was narrowed, from a change to the
CLI's own code to a change to what its code does, since a corrected help
line would have fired the first wording. The second ruling no longer says
what the amendment will say: it proposes. The fourth ruling's date moved
two days with the review's.

None bound until a sequencing amendment ratified it. The
[Amendment 2026-12-04](v0.4.x-sequencing-2026-12-04.md#rulings) did: rulings (ae) to (ah), in this order.
Ruling (af) changes one thing in the second: v0.4.0's release gate and
tag wait for the retirement only once it has started.

1. **The Rust CLI and the workflow engine are not removed, and both stay
   frozen.** [Ruling (aa)](v0.4.x-sequencing-2026-11-29.md#rulings) left this
   to this review, because the pre-registration would say whether its
   society arm uses either. It says that neither arm does. On that alone
   both would be off the path. Two things keep them:
   - **The CLI is how a person operates a deployment.** 44 of the 74 manual
     tests and 8 of the 14 guides show a CLI command, and the autonomous
     demo and two integration tests run it. Removing it means rewriting
     those, for no gain the goal can use.
   - **v0.4.0 may still need the engine.**
     [Ruling (x)](v0.4.x-sequencing-2026-10-21.md#rulings) lets a v0.4.0
     phase add an approval pause to a workflow step. The engine would also
     not lift out whole: `internal/executor` holds the reader behind the
     closed-interaction summaries that the web console and the CLI show.
     The chat executor beside it is wired and no longer read
     ([ISSUE-0035](issues/ISSUE-0035-chat-executor-dead-but-wired-cleanup.md)),
     so it is no reason to keep anything.

   The freeze has a price, and the review states it. The CLI took 14 commits
   from 2026-09-12, when it was frozen, to this review: seven dependency
   updates, three security fixes in crates it depends on, two CI changes, one
   version bump and one corrected help line. None changed what it does. The
   engine took one functional
   change since June ([#1061](https://github.com/mkhomutov/Persatrix/pull/1061)).

   The question now closes. It is no longer passed from review to review. It
   reopens only when a goal audit proposes to remove or unfreeze one of the
   two, or when the CLI's upkeep needs a change to what its code does. No
   commit since the freeze has.
2. **The trust score is retired, by PRs of its own.** The score is the
   [trust level](ai-glossary.md#trust-level) a persona agent keeps for each
   peer. [Ruling (ac)](v0.4.x-sequencing-2026-11-29.md#rulings) said this
   review retires the schema and the decay logic unless the pre-registration
   names a comparison that isolates the score. It names none, because there
   is nothing to compare: nothing in a deployment changes the score after
   its seed, and the one prompt line that shows it never appears in a
   group channel.
   [ISSUE-0291](issues/ISSUE-0291-trust-score-is-seeded-and-stored-and-the-runtime-never-changes-it.md),
   filed with this review, holds the evidence and what goes:
   - the prompt line, and the functions that seed, update, decay and read
     the score. The note a trust change leaves goes with them, since the
     update function is its only writer;
   - the `trust_level` seed, in the agent schema and the shipped
     configuration, and the `decay_rate` key, in the schema;
   - the column, by a migration.

   The issue leaves two things for the first PR to settle: what becomes of
   the column and the prompt line that held that note, and of a
   `relationships` block that nothing then reads.

   The PRs land outside v0.4.0's rows and before its tag. Since no ruling
   here binds before the amendment, they start after it merges.
   [Ruling (q)](v0.4.x-sequencing.md#rulings) keeps an issue unslotted
   unless a phase that boards is its fix, and ISSUE-0291 has no such phase.
   The review proposes that the amendment land it under ruling (ac)'s
   order. How that squares with ruling (q) and
   [rule 6](methodology/decisions.md#sequencing-amendments), and whether
   the tag waits for these PRs, is the amendment's to say.
3. **Nothing boards by ruling (u) yet.** Reminders and reflection now have
   what ruling (u) asks of a pre-registration, and the next amendment boards
   neither. v0.4.0 keeps the scope
   its [shape](v0.4.x-sequencing.md#amendment-2026-10-18--v040s-shape-its-prerequisites-its-cuts-and-the-end-of-the-v03x-line)
   set, with 13 rows still open. Both are taken up when v0.4.1's plan
   opens, which means by the amendment that scopes v0.4.1.
4. **The next review** is the first after EXP-002's result is published, or
   2027-01-27, eight weeks on, whichever comes first.

## 4. What else it records

- **The nine findings** read as they did on 2026-11-28, four days before: F6
  no longer holds as written, F5 half holds, and the other seven stand.
- **The evidence** was re-run, and little moved in four days. What did is in
  [§5](#5-what-was-measured-again).
- **v0.4.0's rows.** With the pre-registration merged, the nine rows that
  waited for it may start
  ([ruling (y)](v0.4.x-sequencing-2026-11-29.md#rulings)): R3, B2, B3, C2,
  C3 and D1 to D4. A2, A4, B1 and C1 are under way.
- **Three documents the pause held back have not started:** the licence PR
  (ruling w), the strategy document's rewrite around the goal (ruling t) and
  the README's rewrite, which follows it (ruling v). Nothing holds the first
  two now, and the README still waits for the rewrite.
  The `LICENSE` file is still the one the
  [Amendment 2026-10-21](v0.4.x-sequencing-2026-10-21.md#rulings) replaces.
- [Strategy §6](project-strategy.md#6-plan-for-the-next-ten-weeks) items 5–7
  have not started, as before. The rewrite says which of them serve the
  goal.
- The market claims in the
  [evidence companion](project-strategy-evidence.md#8-market-claims--perishable)
  were not re-checked, since no ruling relies on one.

## 5. What was measured again

At `0ce3d522`, four days after the last measurement. Every command in the
[evidence companion](project-strategy-evidence.md) was run again. Only
these rows moved, and every other reads as its 2026-11-28 column says.

| Measure | 2026-11-28 | 2026-12-02 |
|---------|------------|------------|
| Commits | 1 134 | 1 138 |
| Python tests | 185 026 lines | 185 031 |
| CI jobs / required checks | 12 / 12 | 12 / 13: `Python 3.12 (unit tests)` is required, by [ruling (ab)](v0.4.x-sequencing-2026-11-29.md#rulings) |
| Views, 14 days | 136 from 14 unique visitors | 111 from 15 |
| Referrers | github.com 13 views from 1 person; Google 1 | github.com 12 views from 2 people; Google 1 |
| Clones, 14 days | 3 498 from 438 cloners | 1 974 from 281 |
| Merged PRs | 1 119 | 1 123 |
| November | 73 to the 28th | 76 in the whole month: 10 `feat`, 33 `fix`, 13 `docs`, 14 `chore`, 6 other. December has one, the pre-registration |
| Open PRs from anyone else | 0 (the author's two drafts) | 0: the same two drafts, and six Dependabot updates opened this week, two of them to the frozen CLI ([#1156](https://github.com/mkhomutov/Persatrix/pull/1156), [#1157](https://github.com/mkhomutov/Persatrix/pull/1157)) |
| Files within 3 % of a limit | 20, all docs | 21, all docs |
| The same against 500 lines | 106 | 107 |

From `9ec80213` to `0ce3d522`: 4 commits, 3 `docs` and 1 `fix`.

The first ruling rests on four counts the evidence companion did not hold.
`count` is that file's
[helper](project-strategy-evidence.md#how-to-re-run):

- **Manual tests and guides that show a CLI command:** 44 of 74, and 8 of
  14. The pattern is `persatrix` followed by one of the CLI's 18 command
  names, and a file that only names a command counts.
- **Commits to the frozen CLI:** 14 since 2026-09-12, none of them a
  feature.
- **The workflow engine:** 3 732 production lines under its four package
  directories.
- **What else imports the engine's executor:** the server's interaction
  handler, which is live, and the option and field that still wire a chat
  executor nothing reads
  ([ISSUE-0035](issues/ISSUE-0035-chat-executor-dead-but-wired-cleanup.md)).

```bash
verbs='run|validate|test|agent|status|logs|chat|init|replay|cost|login|logout|whoami|session|state|channel|node|mesh'
git grep -l -P "(^|[\`\$ /])persatrix ($verbs)\b" -- 'docs/manual-tests/MT-*.md' | wc -l
git grep -l -P "(^|[\`\$ /])persatrix ($verbs)\b" -- 'docs/guides/*.md' | wc -l
git log --since=2026-09-12 --oneline -- cli | wc -l
count '^internal/(planner|scheduler|executor|state)/.*\.go$' '_test\.go$'
git grep -l '"github.com/mkhomutov/persatrix/internal/executor"' -- 'internal/server/*.go' | grep -v _test.go
```

`git grep -E` drops `\b` without an error, so these use `-P`. The `/` in
the pattern matters: without it the first count is 27, since 17 manual
tests call the CLI only by a path such as `./bin/persatrix`.

## Related documentation

- [Project strategy — standing review](project-strategy.md) — the log this
  review adds a row to.
- [EXP-002's pre-registration](experiments/EXP-002-preregistration.md), with
  [part 2](experiments/EXP-002-preregistration-run.md) and
  [part 3](experiments/EXP-002-preregistration-decision.md) — what the
  rulings turn on.
- [The review of 2026-11-28](project-strategy-review-2026-11-28.md) — the
  review before this one, and the rule it logged.
- [v0.4.x sequencing, 2026-11-29](v0.4.x-sequencing-2026-11-29.md#rulings) —
  rulings (aa), (ac) and (ad), which this review answers.
- [v0.4.x sequencing, 2026-10-21](v0.4.x-sequencing-2026-10-21.md#rulings) —
  rulings (u) and (x).
- [ISSUE-0291](issues/ISSUE-0291-trust-score-is-seeded-and-stored-and-the-runtime-never-changes-it.md)
  — the trust score's retirement.
