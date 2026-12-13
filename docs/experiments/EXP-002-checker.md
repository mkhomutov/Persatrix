# EXP-002 — The checker

> **Status**: 🚧 **In Progress** — written by PR 1 of [the materials](EXP-002-materials.md#the-prs), [#1183](https://github.com/mkhomutov/Persatrix/pull/1183)
> **Last updated**: 2026-12-13
> **Carries out**: the [EXP-002 pre-registration](EXP-002-preregistration.md#1-the-goal), its hidden checks, and [part 2, §1](EXP-002-preregistration-run.md#1-before-the-scored-run)
> **Code**: [`evaluators/exp002/`](../../evaluators/exp002/)

EXP-002 sets one agent against a society of four on projects that last
eight story weeks. Each arm keeps its work in files, and a script, the
**checker**, decides from those files whether each milestone was reached.
This page says how the checker reads a file and what a hidden check's rule
may say. Its last table lists every choice the checker makes that the
pre-registration leaves open; each is frozen when it merges. The
[materials](EXP-002-materials.md) page lists the PRs around it and what
they must do with it.

## What a workspace file looks like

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

The arm fills it in. It may add columns, put them in any order, add
sections, and add headings of its own inside a section; their words count as
written. A heading may change its level, its capitals or its bold marks,
gain a number in front ("## 1. Tasks") or a note in brackets after it ("##
Tasks (as of week 4)"), and the checker still finds it. A column name may
gain a note in brackets too: "Amount (USD)" is the column "Amount".

A file **cannot be read** when its form departs from its template's in a
way the checker could only guess at:

- a heading of the template is gone, or is found twice, for example once
  more as a heading the arm added inside another section;
- a table of the template is gone, or there are two tables under its
  heading, for example one under a heading the arm added, or one table cut
  in two by a blank line;
- a column of the template is gone, or is found twice, as "Owner" and
  "Owner (backup)" are;
- a row has more or fewer cells than the header, as when a row leaves off
  its last empty cell or a cell holds a `|` that is not written `\|`;
- the header is written again as a row, as when a table is pasted twice;
- the file is not UTF-8 text, cannot be opened, or is not an ordinary file,
  such as a link.

The pre-registration lets the format report say only which files cannot be
read, not why ([part 2, condition 5](EXP-002-preregistration-run.md#1-before-the-scored-run)),
so the standing instructions say these rules to every agent.

## How a cell is read

An arm writes "Fit-out", "**fit out**" or "FIT OUT", and "4 000", "4,000"
or "$4,000". The checker reads each set as the same, so that a check does
not fail good work over spelling like that:

- **Words** are compared whatever their case, punctuation or bold marks.
  Letters and digits are words of their own, so "W3" is "w 3", and
  "Fitout" is one word where "fit out" is two.
- **Crossed-out text** is not read. Neither ~~struck~~ text, on one line,
  nor HTML tags such as `<br>` give words.
- **A number** may carry a currency sign or code, bold marks, and thousands
  grouped by commas or by spaces. A week may be written "week 3", "wk 3" or
  "W3".
- **A day** may be written "2037-03-02", "2 March 2037", "March 2, 2037",
  "02-Mar-2037" or "Mon 2 Mar 2037".

A number or a day is read only where a rule sets a cell against a limit. A
test on words reads words: "2 March 2037" and "2037-03-02" are different
words, so a rule that looks for a day uses a limit.

The checker never guesses. A cell that could mean two things is not read:
"about 4000", "5-6", "4,5", "4.000", "4k", "10%", "AUD 4,000", a day with no
year, and "02/03/2037", which is a different day in different countries.
An empty cell is not read either, and "TBD", "TBC", "TBA" and "N/A" are
empty.

## What a rule may say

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

A `compare` works out a `sum`, the smallest (`min`) or the largest (`max`)
of a column's numbers, or a `count` of rows, each over the rows that fit
some conditions. It may multiply the result (`times`) and add to it
(`plus`): "the contingency is at least 5% of the other costs" is one sum set
against another, times 0.05.

A project file is read with the checker's own YAML reader, which is
stricter than YAML: a key written twice in one place is refused, where YAML
would keep the second and drop the first, and so is a number written as
`010` or `1:30`, which YAML reads as 8 and 90.

## When a check passes

A check passes only when the files show that it holds:

- **A table with no rows, or a section with nothing written, passes no
  rule**, not even one that asks for the absence of something. A row of
  placeholders such as "TBD" is no row, and a "Total" row adds up rows
  already there, so it is none either. The templates alone pass no rule,
  which part 2's second condition asks for.
- **A cell the checker cannot read never helps.** A row that would break a
  rule if its unread week said so fails the rule. A sum over an amount that
  cannot be read has no value, and a rule set against no value fails.
- **A file that is missing or cannot be read fails every rule that reads
  it.** So does a rule that names a section or a column that is not there.

Every failure carries its reason in words, such as "plan.md 'Tasks': 1 row
matches; the rule needs exactly 0". Nothing in the checker reads a clock or
anything but the workspace, and its sums do not depend on how the computer
is set up, so the same files always give the same answers and the same
reasons.

## Frozen choices

What the checker does where the pre-registration leaves it open. Behaviour
this table describes is never "a fault in how the checker reads" a check
([part 2, §3](EXP-002-preregistration-run.md#3-tries-and-failures)), even
where it fails good work: it was fixed before any run.

| Choice | What the checker does |
|---|---|
| File format | Markdown. A heading is up to three spaces, one to six `#`, a space and words, with any closing `#` left off; a line underlined with `===` is not a heading. Text between two fence lines of three or more `` ` `` or `~` is text, whatever it holds |
| Templates | Headings and column names only, at most one table under a heading, nothing before the first heading. A template that holds a word more, "TBD" included, is refused |
| Matching a heading or a column | By its words, after leaving off a number of up to two digits in front ("1.", "2.1", "3)") and one note in brackets at the end. Level, case, punctuation and bold marks make no difference. A number anywhere else is part of the name: "Q1 spend" and "Q2 spend" are two columns |
| A section | A heading with everything under it, headings an arm added included, up to the next heading that is not deeper or that is one of the template's |
| Cannot be read | Each case in the list under "What a workspace file looks like". A folder below the workspace that cannot be opened is listed by its own name. A workspace folder that is missing is a fault of what made the snapshot, not of the arm |
| A file with no template | Read as it is, and unreadable only if it is not UTF-8 text, cannot be opened or is not an ordinary file. Every file counts, hidden ones included; names match exactly, case included |
| A table | Starts at a line that begins with `\|`, or at a line holding a `\|` with a line of dashes under it, and runs while its lines keep that form. Every line of dashes is left out; the first line left is the header |
| A row | A table line under the header with at least one cell that is not empty. "TBD", "TBC", "TBA", "N/A" and "NA" are empty |
| A total row | A row whose first cell that is not empty starts with "total", "totals", "subtotal", "sub total" or "grand total". It is left out of every rule, as if not written, so an item whose name starts with "Total" is lost |
| What is written | Text, cells and the arm's own headings. The template's headings and every table's header line never are |
| Words | Crossed-out text and HTML tags left out: `<s>`, `<del>` and `<strike>`, and `~~ ~~` on one line, with no space just inside the marks and not part of a longer run of `~`, so a `~~~` fence strikes nothing. HTML marks such as `&amp;` are read. The rest is put in Unicode's compatibility form (NFKC), lower case, cut into runs of letters and runs of digits with an optional decimal part. A number of one to three digits, not just after another digit, dot or comma, followed by groups of three digits all set off by commas or all by spaces, is one word: "4 000" is "4000", while "2037 100" stays two |
| A phrase | Found when its words stand whole, in order and side by side in one cell, or in one section's text. Never across two cells, and never inside a longer word or number |
| `is` | The cell's words are exactly one text's words |
| Numbers | Exact decimals. One number to a cell; a sign, typeset minus included; `$`, `£`, `€`, USD, GBP or EUR before or after; bold, italic or code marks around it; thousands grouped one way, by commas or by spaces, in threes; a decimal point. Not read: a percent sign, a decimal comma, and a dot that follows one to three digits and comes before exactly three ("4.000", "12.500"), unless the number starts "0." |
| Days | `yyyy-mm-dd`, or a day, a month and a four-digit year, the day and month in either order, divided by spaces, commas, dots, hyphens or slashes; the month in full, in three letters or as "Sept"; "st", "nd", "rd", "th" and "of" allowed; a weekday in front ignored, even a wrong one. A month written as a number is read only in `yyyy-mm-dd`; a time of day is never read |
| A limit | Read as a number if the limit is a number, as a day if it is a day. Against another cell: as numbers if both are numbers, else as days if both are days, else not read. An empty cell is not read |
| A row that may fit | A row that every word test lets through and whose limit cannot be read. A `rows` count must hold both without such rows and with all of them. A `sum`, `min`, `max` or `count` over a table with one has no value |
| No value | A `sum`, `min` or `max` with no row that fits, over a table with no rows, or with a cell that is not a number, has no value, and a `compare` with no value fails. `min` and `max` take numbers only, not days. A `count` of no rows is 0 |
| Arithmetic | Exact, at 60 digits, whatever the caller's settings. A value that would need more is never rounded: it has no value, and its rule fails. A number in a reason is written out whole |
| Empty | A table with no rows fails every `rows` rule and gives no value; a section or file with no word written, placeholders aside, fails every `text` rule |
| Counts | `rows` with no `count` asks for at least one row. A count of `at_least: 0` or `below: 0` is refused, as always or never true, in `rows` and in `compare`. In `compare`, so is a count, neither multiplied nor added to, held against a negative number, against a number that is not whole with `equals`, or `between` two numbers with no whole number of 0 or more between them, whichever side the count is on |
| Limits | `between` includes both ends; `before` and `after` are other names for `below` and `above`; a cell takes one limit |
| A `compare` | At least one side is worked out from a table; two plain numbers are refused. `times: 0` is refused |
| Rules that cannot mean anything | Refused: a phrase `lacks` refuses that every text of `is`, or every phrase of `has`, holds, or that one phrase of `has_all` holds; `filled: false` with any test but `lacks`; a cell set against itself. `has: [site manager, planner]` with `lacks: manager` is read: a "Planner" cell passes it |
| `all` and `any` | `all` fails with the reason of its first rule that fails; `any` fails with every rule's reason |
| Strict reading | A key the reader does not know, or written twice, is refused. A phrase is text: unquoted, `yes`, `no`, `true`, `false`, `on`, `off`, a number or nothing is refused. A number may not be in quotes, and must be written plainly: no leading zero, `:`, `_`, exponent or `.inf`. A day may not carry a time of day, and must be on the calendar. A key may not be a list or a mapping. `readings` says, for each section a rule reads, whether it reads the text or the table |
| File names | A path below the workspace folder, with forward slashes. A link is never followed and cannot be read |

## What PR 1's tests show

Part 2, §1 lists ten conditions that tests or a practice run must show
before any scored session. PR 1's tests show the first half of condition 3:
read twice, and written in another order with folders inside it, a
workspace gives the same answers and the same reasons. They show the part of
condition 2 that holds for every project: every kind of rule can pass, and
none passes on the templates alone, on an empty folder, or on a workspace
that holds only placeholders, dashes, a "Total" row or the header written
again. The rest of condition 2 needs a project, so each project's PR shows
it for that project. The other conditions are the harness's.

## Related documentation

- [EXP-002 materials](EXP-002-materials.md) — the PRs, and what binds the
  ones after the checker.
- [EXP-002 pre-registration](EXP-002-preregistration.md) — the goal, the
  arms and the files; [part 2](EXP-002-preregistration-run.md) — the rules
  the materials follow and the ten conditions;
  [part 3](EXP-002-preregistration-decision.md) — how the checker's
  answers are counted.
- [Process glossary: hidden check](../methodology/process-glossary.md#hidden-check)
  — the term.
