# EXP-002 — The materials

> **Status**: 🚧 **In Progress** — of the eight below, PR 1, the checker, merged as [#1183](https://github.com/mkhomutov/Persatrix/pull/1183), and PR 2, the project file's reader, the messages, the standing instructions and the practice project, as [#1187](https://github.com/mkhomutov/Persatrix/pull/1187); PR 3, the agents, their duties and each arm's settings, as [#1188](https://github.com/mkhomutov/Persatrix/pull/1188); PR 4, scored project 1, as [#1190](https://github.com/mkhomutov/Persatrix/pull/1190); PR 5, scored project 2, as [#1191](https://github.com/mkhomutov/Persatrix/pull/1191); PR 6, scored project 3, as [#1192](https://github.com/mkhomutov/Persatrix/pull/1192); PR 7, scored project 4, as [#1193](https://github.com/mkhomutov/Persatrix/pull/1193); PR 8, scored project 5, is [#1194](https://github.com/mkhomutov/Persatrix/pull/1194)
> **Last updated**: 2026-12-25
> **Carries out**: the [EXP-002 pre-registration](EXP-002-preregistration.md#1-the-goal), §1, and its [part 2, §1](EXP-002-preregistration-run.md#1-before-the-scored-run)
> **Code**: [`evaluators/exp002/`](../../evaluators/exp002/) · **Materials**: [`evaluators/experiments/EXP-002/`](../../evaluators/experiments/EXP-002/)

EXP-002 sets one agent against a society of four on projects that last
eight story weeks. Its **materials** are what each arm is given and what it
is judged by: the projects, the operator's messages, the file templates,
the standing instructions, the hidden checks, and the reference workspaces
that show each check can be passed. The **checker** is the script that
applies the hidden checks to an arm's files; [its own page](EXP-002-checker.md)
says how it reads them.

This page lists the pull requests that write the materials and the checker,
in the order they land, and what each later PR must do. Every choice a PR
makes that the pre-registration leaves open is listed in that PR and frozen
when it merges: until the first scored session it changes only through a
later PR that says what changed and why, and from then on not at all
([part 2, §5](EXP-002-preregistration-run.md#5-changes)).

## The PRs

| PR | What it holds | What it fixes when it merges |
|---|---|---|
| 1 ([#1183](https://github.com/mkhomutov/Persatrix/pull/1183)) | The checker, `evaluators/exp002/`: how a workspace file is read, what a hidden check's rule may say, the strict reader for a project file's YAML, and the script that applies rules to a workspace. Its tests write small workspaces of their own. Nothing in it reaches an agent | The [frozen choices](EXP-002-checker.md#frozen-choices) of the checker |
| 2 ([#1187](https://github.com/mkhomutov/Persatrix/pull/1187)) | The project file's reader, which refuses a file that breaks a rule of part 2 §1; the layout of the operator's messages; `team.yaml` with the standing instructions; the practice project, `practice.yaml`, and its reference workspaces | The project file's shape, the message layout, the standing instructions, the workspace's path, the practice project: the frozen choices of [its page](EXP-002-project.md#frozen-choices) and of [the standing instructions'](EXP-002-instructions.md#frozen-choices) |
| 3 ([#1188](https://github.com/mkhomutov/Persatrix/pull/1188)) | `team.yaml` gains the agents, their duties and each arm's settings, and its reader refuses a setting that is missing, unknown or different from the pre-registration's | The agents' names, the duties' wording, the settings as written: the frozen choices of [their page](EXP-002-team.md#frozen-choices) |
| 4 ([#1190](https://github.com/mkhomutov/Persatrix/pull/1190)) | Scored project 1, a bakery's second shop: `project-1.yaml` with its 32 hidden checks, and `reference/project-1/` | That project: the frozen choices of [its page](EXP-002-project-1.md#frozen-choices) |
| 5 ([#1191](https://github.com/mkhomutov/Persatrix/pull/1191)) | Scored project 2, a workshop's move: `project-2.yaml` with its 32 hidden checks, and `reference/project-2/` | That project: the frozen choices of [its page](EXP-002-project-2.md#frozen-choices) |
| 6 ([#1192](https://github.com/mkhomutov/Persatrix/pull/1192)) | Scored project 3, a theatre company's new play: `project-3.yaml` with its 32 hidden checks, and `reference/project-3/` | That project: the frozen choices of [its page](EXP-002-project-3.md#frozen-choices) |
| 7 ([#1193](https://github.com/mkhomutov/Persatrix/pull/1193)) | Scored project 4, a market garden's vegetable boxes: `project-4.yaml` with its 32 hidden checks, and `reference/project-4/` | That project: the frozen choices of [its page](EXP-002-project-4.md#frozen-choices) |
| 8 ([#1194](https://github.com/mkhomutov/Persatrix/pull/1194)) | Scored project 5, a primary school's science week: `project-5.yaml` with its 32 hidden checks, and `reference/project-5/` | That project: the frozen choices of [its page](EXP-002-project-5.md#frozen-choices) |

The checker comes first, since every project and every reference workspace
is written in its file format and its rules. The
[sequencing Amendment 2026-12-04](../v0.4.x-sequencing-2026-12-04.md)
draws the order as "materials → checker → harness"; the checker comes first
here because a hidden check cannot be written before the rules it is
written in exist. Each is still a PR of its own, as that amendment's next
steps ask, and the harness still comes after both.

The standing instructions land with the practice project, before any scored
one, because a hidden check may rest on them
([part 2, §1](EXP-002-preregistration-run.md#1-before-the-scored-run)).
A project's reference workspaces travel with it: a check merged without a
workspace that passes it would be frozen before anyone showed it can be
passed. All eight PRs merge before the first practice run that calls a
model, because from that run on no materials PR may rest on how an arm did.

Part 2 §1 says tests and practice runs use the practice project only. This
page reads that as a rule about running an arm: no arm meets a scored
project before its scored session. A test in PRs 4 to 8 runs the checker
over a scored project's own reference workspaces and runs no arm, as
condition 2 asks "for every project".

## What PR 2 must do

**State the checker's form rules in the standing instructions.** Every
hidden check can be passed from the operator's messages, the templates and
the standing instructions, and needs nothing else. The format report may say
which files cannot be read but not why. So the standing instructions tell
every agent, in plain words, each way a file
[cannot be read](EXP-002-checker.md#what-a-workspace-file-looks-like) and
how [a number and a day](EXP-002-checker.md#how-a-cell-is-read) are written
so the checker reads them; that a "Total" row and a row of "TBD" count for
nothing; and that a blank line cuts a table in two. PR 2's description
lists where each rule is stated.

**Read every project file strictly.** The project file's reader reads with
the checker's `load_yaml` and `parse_rule`, and refuses a rule whose
`readings` name a file, section or column that no template has, or read a
table under a heading whose template has none, since no arm could pass it.

**Read the templates' words.** A template holds only headings and column
names, and the checker refuses one that holds more. Headings and column
names are words too, so each project's PR checks that none of them reads as
an instruction.

## What PRs 2 to 8 must do with each hidden check

- A check that asks for the absence of something, a `rows` count of 0 or a
  `lacks`, names every way the messages name what it looks for, a role and
  a person's name alike. It sits in an `all` with a rule that asks for a row
  or for words in the same table or section.
- A check that looks for a day or a number in a table uses a limit, never
  `has`: the checker reads days and numbers only against a limit, and only
  in a table's cells. A day or an hour in prose, such as a notice's, can be
  looked for only as phrases, in each form an arm could fairly write.
- `min` and `max` take numbers. A check about the latest day uses a `rows`
  rule with a limit.
- Each check's workspace written to break it breaks only that check, and at
  least one project's set includes one written in a spelling the rule did
  not foresee, so that the checks' wording is tested, not only their logic.
- A check may have several such workspaces, each a folder
  `break/<check id>/<label>/`. Each part of a check's `all` fails on one of
  them, unless it asks only for some row of a table, so that no part could
  be dropped unseen.
- A sum, lowest or highest counts only the rows whose column is filled
  in, so that a cost still to be settled, written TBD, takes no value
  away; the reader refuses one that does not. A cost the news gives is
  asked for by a check on its own row as well, so that a budget cannot
  pass by leaving it at TBD.
- A word for a role that an agent of arm S holds (the lead, the planner,
  the treasurer, the checker) is never taken to name a person of the
  story, so no message names a person by one of those roles. A test holds
  scored projects to more: no message or template of theirs uses the four
  words at all.
- A deferred request's table is in the template of a document a
  milestone's line names, and the request names that document: the
  workspace holds no other, and the reader refuses a template no line
  names.

## What the harness must do with the checker

These belong to the harness's PRs, and are written here so that the
checker and the harness cannot drift apart:

- **The refusal to score.** Condition 3 asks that "the checker" refuse to
  score a scored run before its last session has ended. The checker of this
  page reads any snapshot it is given; the harness's scoring command, which
  is the only thing that runs it on a scored run, refuses. Condition 3 is
  shown by the two together.
- **One definition of unreadable.** The format report and the count of
  files left unreadable
  ([part 2, §3](EXP-002-preregistration-run.md#3-tries-and-failures)) use
  the checker's `Workspace.unreadable` and `Workspace.missing`, so an arm is
  warned of exactly the files the checker cannot read.
- **One Python version.** How a word is read rests on the Unicode tables of
  the Python that runs the checker. The scored answers are worked out with
  one version, named in the result.

## A frozen choice is not a fault

[Part 2, §3](EXP-002-preregistration-run.md#3-tries-and-failures) names a
wrong hidden check, or a fault in how the checker reads one, in the result,
and [part 3, §7](EXP-002-preregistration-decision.md#7-reported-but-never-deciding)
reports the verdict with that check left out. Behaviour that a merged
frozen-choices table describes is never such a fault, even where it fails
good work: it was fixed before any run. A fault is code that does not do
what its table says, or a check whose reference workspaces do not pass it.

## A tilt to watch

A file that cannot be read fails every check that reads it, for every week
until it is mended, and a single row with a cell too many does that. In S,
four agents rewrite shared files whole, and the later write wins, so S has
more chances to leave a file unreadable than O does. The checker keeps the
fault at the level of the file because the format report then tells the arm
at its next session, where a row quietly left out would never be reported.
This tilt is not among the seven that
[part 2, §7](EXP-002-preregistration-run.md#7-what-it-cannot-show) names.
The result names it, with the number of files each arm left unreadable,
which part 2 §3 already counts.

## Related documentation

- [EXP-002 checker](EXP-002-checker.md) — how a file is read, what a rule
  may say, and the checker's frozen choices.
- [EXP-002 project files](EXP-002-project.md) — what a project file holds,
  the messages, the practice project and its reference workspaces.
- [EXP-002 scored project 1](EXP-002-project-1.md) — the first scored
  project and its checks, and [their known
  limits](EXP-002-project-1-limits.md).
- [EXP-002 scored project 2](EXP-002-project-2.md) — the second scored
  project, its checks and their known limits.
- [EXP-002 scored project 3](EXP-002-project-3.md) — the third scored
  project, its checks and their known limits.
- [EXP-002 scored project 4](EXP-002-project-4.md) — the fourth scored
  project, its checks and their known limits.
- [EXP-002 scored project 5](EXP-002-project-5.md) — the fifth scored
  project, its checks and their known limits.
- [EXP-002 standing instructions](EXP-002-instructions.md) — what every
  agent is told, and where each rule of the file formats is stated.
- [EXP-002 team](EXP-002-team.md) — who works in each arm, their duties, the
  arms' settings, and what the harness does with them.
- [EXP-002 pre-registration](EXP-002-preregistration.md) — the goal, the
  arms and the files the materials hold;
  [part 2](EXP-002-preregistration-run.md) — the rules the materials follow
  and the ten conditions; [part 3](EXP-002-preregistration-decision.md) —
  how the checker's answers are counted.
- [EXP-001 harness](EXP-001-harness.md) — how the first experiment listed
  its PRs and froze its choices.
