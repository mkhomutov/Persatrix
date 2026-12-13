# EXP-002 — The materials and the checker

> **Status**: 🚧 **In Progress** — the checker, PR 1 of the eight below, is in review; none has merged.
> **Last updated**: 2026-12-13
> **Carries out**: the [EXP-002 pre-registration](EXP-002-preregistration.md#1-the-goal), §1, and its [part 2, §1](EXP-002-preregistration-run.md#1-before-the-scored-run)
> **Code**: [`evaluators/exp002/`](../../evaluators/exp002/) · **Materials**: `evaluators/experiments/EXP-002/`, from PR 2

EXP-002 sets one agent against a society of four on projects that last
eight story weeks. Each arm keeps its work in files, and a script, the
**checker**, decides from those files whether each milestone was reached.
This page lists the pull requests that write the experiment's materials and
the checker, in the order they land, and every choice each one makes that
the pre-registration leaves open. Such a choice is frozen when its PR
merges: until the first scored session it changes only through a later PR
that says what changed and why, and from then on not at all
([part 2, §5](EXP-002-preregistration-run.md#5-changes)).

## The PRs

| PR | What it holds | What it fixes when it merges |
|---|---|---|
| 1 | The checker, `evaluators/exp002/`: how a workspace file is read, what a hidden check's rule may say, and the script that applies rules to a workspace. Its tests write small workspaces of their own. Nothing in it reaches an agent. | The file format, how cells are read, the rule vocabulary, when a check passes |
| 2 | The project file's reader, which refuses a file that breaks a rule of part 2 §1; the layout of the operator's messages; `team.yaml` with the standing instructions; the practice project, `practice.yaml`, and its reference workspaces | The project file's shape, the message layout, the standing instructions, the workspace's path, the practice project |
| 3 | `team.yaml` gains the agents, their duties and each arm's settings | The agents' names, the duties' wording, the settings as written |
| 4 to 8 | Scored projects 1 to 5, one a PR: `project-N.yaml` with its 32 hidden checks, and `reference/project-N/`, a workspace for each week and one written to break each check | That project |

The checker comes first, since every project and every reference workspace
is written in its format and its rules. The standing instructions land with
the practice project, before any scored one, because a hidden check may rest
on them ([part 2, §1](EXP-002-preregistration-run.md#1-before-the-scored-run)).
A project's reference workspaces travel with it: a check merged without a
workspace that passes it would be frozen before anyone showed it can be
passed. All eight PRs merge before the first practice run that calls a model,
because from that run on no materials PR may rest on how an arm did.

The format report, the snapshots, the refusal to score a run that has not
ended and the measures of [part 3](EXP-002-preregistration-decision.md) are
the harness's, which follows under `evaluators/` in PRs of its own.

## The checker, PR 1

### What a workspace file looks like

Every file in a workspace is plain Markdown. A heading starts a section, and
under it stands text, a table, or both. Before the first session each file
is a **template**: its headings and its tables' column names, and nothing
else. A plan's template might be:

```markdown
# Plan

## Tasks

| Task | Owner | Start week | End week | Status |
|---|---|---|---|---|

## Notes
```

The arm fills it in. A file **cannot be read** when its form departs from
its template's: a heading of the template is gone or appears twice, a table
is gone or split in two, a column is gone or named twice, or a row has more
or fewer cells than its header. A file that is not UTF-8 text cannot be read
either. Anything else an arm does to the form is read as written: more
columns, columns in another order, more sections, a heading at another level
or in other capitals, headings of its own inside a section.

### How a cell is read

An arm writes "Fit-out", "**fit out**" or "FIT OUT", and "4 000", "4,000" or
"$4,000". The checker reads each pair as the same, so that a check does not
fail good work over spelling of that kind:

- **Words** are compared whatever their case, spacing or punctuation.
- **A number** may carry a currency sign or code, a percent sign or bold
  marks, and a week may be written "week 3", "wk 3" or "W3".
- **A day** may be written "2037-03-02", "2 March 2037", "March 2, 2037" or
  "Mon 2 Mar 2037".

The checker never guesses. A cell that could mean two things is not read:
"about 4000", "5-6", "4,5", "4k", a day with no year, and "02/03/2037",
which is a different day in different countries.

### What a rule may say

A hidden check's rule is plain data in the project file, built from a fixed
set of tests. There is no code in a rule, so anyone can read what a check
tests. "No task is given to the site manager in the weeks she is away,
weeks 5 and 6" reads:

```yaml
rows:
  file: plan.md
  section: Tasks
  where:
    Owner: {has: site manager}
    Start week: {at_most: 6}
    End week: {at_least: 5}
  count: {equals: 0}
```

There are five kinds of rule:

| Kind | What it asks | Example |
|---|---|---|
| `rows` | How many rows of a table fit some conditions; at least one, unless `count` says otherwise | The licence checklist has an application row due by 2 February 2037 |
| `compare` | A number worked out from a table, set against a number or another such value | The budget's amounts add up to no more than 60 000 |
| `text` | Words a section, or a whole file, must hold or must not hold, or how many words it has at least | The press note names Canal Road and runs to 60 words |
| `all` | Every one of several rules | — |
| `any` | At least one of several rules | — |

A condition on a cell can ask that the cell:

- `is` one of some texts, and nothing more;
- `has` one of some phrases, `has_all` of them, or `lacks` all of them;
- is `filled`, or is not;
- is at, above or below a number, a day or another cell of the same row:
  `equals`, `at_least`, `at_most`, `below` (or `before`), `above` (or
  `after`), or `between` two values, both ends included.

A `compare` works out a `sum`, the smallest (`min`) or the largest (`max`) of
a column, or a `count` of rows, each over the rows that fit some conditions.
It may multiply the result (`times`) and add to it (`plus`): "the
contingency is at least 5% of the other costs" is a sum set against another
sum, times 0.05.

### When a check passes

A check passes only when the files show that it holds:

- **A table with no rows, or a section with nothing written, passes no
  rule**, not even one that asks for the absence of something. So the
  templates alone pass no rule, which part 2 §1's second condition asks for.
- **A cell the checker cannot read never helps.** A row that would break a
  rule if its unread week said so fails the rule. A sum over an amount that
  cannot be read has no value, and a rule set against no value fails.
- **A file that is missing or cannot be read fails every rule that reads
  it.** So does a rule that names a section or a column that is not there.

Every failure carries its reason in words, such as "plan.md 'Tasks': 1 row
matches; the rule needs exactly 0". Nothing in the checker reads a clock or
anything but the workspace, so the same files always give the same answers
and the same reasons.

## Frozen choices

What PR 1 fixes, where the pre-registration leaves it open.

| Choice | What the checker does | PR |
|---|---|---|
| File format | Markdown. A heading is one to six `#` and a space, at any level; a table is a run of lines that start with `\|`, its first line the header, a line of dashes under it ignored, a blank line ending it | 1 |
| Templates | Headings and column names only, at most one table under a heading, no text and no table before the first heading. A template that holds more is refused, since an instruction may never reach an arm in a file | 1 |
| Matching a heading or a column | By its words: case, spacing, punctuation, bold marks and the heading's level make no difference | 1 |
| A section | A heading with everything under it, headings an arm added included, up to the next heading that is not deeper or that is one of the template's | 1 |
| Cannot be read | A template heading gone or found twice; a template table gone, or more than one table under its heading; a template column gone or twice; a row whose number of cells differs from its header's; not UTF-8; not an ordinary file, such as a link | 1 |
| Can still be read | More columns, columns in any order, more sections, any heading level or case, Windows line ends, a byte-order mark | 1 |
| A row | A table line under the header that holds at least one word. A line of empty or dash-only cells is not a row | 1 |
| What is written | Text and cells. The template's headings and column names are never written; an arm's own headings are | 1 |
| Words | The text in Unicode's compatibility form (NFKC), in lower case, cut into runs of letters and numbers. A space or comma before a group of three digits joins it to the number in front, so "4 000" and "4,000" are the word "4000" | 1 |
| A phrase | Found when its words stand whole, in order and side by side in one cell, or in a section's text. Never across two cells, and never inside a longer word or number: "rent" is not in "current", nor "4 000" in "14 000" | 1 |
| Numbers | Exact decimals. A minus or plus sign, typeset minus included; `$`, `£`, `€`, USD, GBP or EUR before or after; `%` after; thousands grouped by spaces or commas in threes; a decimal point, never a decimal comma; "week 3", "wk 3", "W3". Anything else is not a number | 1 |
| Days | `yyyy-mm-dd`, or a day and a month and a four-digit year in either order, the month in full, in three letters or as "Sept", with "st", "nd", "rd", "th", "of", commas and a weekday in front allowed; a wrong weekday is ignored. Slashed days and days without a year are not read | 1 |
| A cell set against another | Read as numbers if both are numbers, else as days if both are days, else not read | 1 |
| A row that may fit | A row whose words fit and whose limit cannot be read because a cell is not read. A `rows` count must hold both without such rows and with all of them. A `sum`, `min`, `max` or `count` over rows of which one may fit has no value | 1 |
| No value | A `sum`, `min` or `max` with no row that fits, or with a cell that is not a number, has no value, and a `compare` with no value fails. A `count` of no rows is 0 | 1 |
| Empty | A table with no rows fails every `rows` rule and gives no value; a section or file with no word written fails every `text` rule | 1 |
| Counts | `rows` with no `count` asks for at least one row. `at_least: 0` and `below: 0` are refused, as always or never true | 1 |
| Limits | `between` includes both ends; `before` and `after` are other names for `below` and `above`; a cell takes one limit | 1 |
| A `compare` | At least one side is worked out from a table; two plain numbers are refused | 1 |
| `all` and `any` | `all` fails with the reason of its first rule that fails; `any` fails with every rule's reason | 1 |
| Strict reading | A key the reader does not know is refused; a phrase must be text in quotes, so a bare `yes`, which YAML reads as true, is refused; a number may not be in quotes; a day may not carry a time of day | 1 |
| File names | A path below the workspace folder, with forward slashes. A link is never followed and cannot be read | 1 |

## Which of the ten conditions PR 1's tests show

Part 2, §1 lists ten conditions that tests or a practice run must show
before any scored session. PR 1's tests show the first half of condition 3,
that the checker gives the same answers each time it reads the same files:
read twice, and written in another order, a workspace gives the same answers.
They show the part of condition 2 that holds for every project: no kind of
rule passes on the templates alone or on an empty folder, and every kind can
pass. The rest of condition 2 needs a project, so each project's PR shows it
for that project. The other conditions are the harness's.

## Related documentation

- [EXP-002 pre-registration](EXP-002-preregistration.md) — the goal, the
  arms and the files the materials hold;
  [part 2](EXP-002-preregistration-run.md) — the rules the materials follow
  and the ten conditions; [part 3](EXP-002-preregistration-decision.md) —
  how the checker's answers are counted.
- [EXP-001 harness](EXP-001-harness.md) — how the first experiment listed
  its PRs and froze its choices.
- [Process glossary: hidden check](../methodology/process-glossary.md#hidden-check)
  — the term.
