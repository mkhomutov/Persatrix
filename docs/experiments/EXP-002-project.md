# EXP-002 — The project files, the messages and the standing instructions

> **Status**: 🚧 **In Progress** — written by PR 2 of [the materials](EXP-002-materials.md#the-prs), [#1187](https://github.com/mkhomutov/Persatrix/pull/1187)
> **Last updated**: 2026-12-16
> **Carries out**: the [EXP-002 pre-registration](EXP-002-preregistration.md), §1 (the goal) and §2 (the team), and [part 2, §1](EXP-002-preregistration-run.md#1-before-the-scored-run)
> **Code**: [`project.py`](../../evaluators/exp002/project.py), [`messages.py`](../../evaluators/exp002/messages.py), [`team.py`](../../evaluators/exp002/team.py) · **Materials**: [`evaluators/experiments/EXP-002/`](../../evaluators/experiments/EXP-002/)

EXP-002 sets one agent against a society of four on projects that last
eight story weeks. Each project is one file: the goal, each week's milestone
and news, the empty files the arm starts with, and the hidden checks that
decide whether each milestone was reached. This page says what a project
file holds, what its reader refuses, how each session's first message is
laid out, and what the standing instructions in `team.yaml` tell every
agent. It also describes the practice project, which is never scored. Its
last table lists every choice this PR makes that the pre-registration
leaves open; each is frozen when it merges.

## What a project file holds

A project file is YAML, read with the checker's strict reader: a key
written twice, or a number written as `010`, is refused
([the checker](EXP-002-checker.md#what-a-rule-may-say)). The practice
project, shortened:

```yaml
project: practice
weeks: 3
goal: >-
  This project is for the Linden Street Repair Café, ...
templates:
  plan.md: |
    # Plan

    ## Tasks

    | Task | Owner | Start week | End week | Status |
    |---|---|---|---|---|
milestones:
  - week: 1
    line: The plan lists the work up to the fair, ...
    news:
      - "The fair will be held in St Anne's church hall, ..."
    requests:
      - Please have a rota for the fair day ready by the end of week 3. ...
    checks:
      - id: 1-hall
        kind: ordinary
        rule:
          rows: {file: budget.md, section: Costs, where: {Amount: {at_least: 180}}}
```

| Key | What it holds |
|---|---|
| `project` | `practice`, or `project-1` to `project-5`, the same as the file's name |
| `weeks` | 3 for the practice project, 8 for a scored one |
| `goal` | The goal, which opens the brief in week 1 |
| `templates` | Each file the workspace starts with, by name, word for word |
| `milestones` | One for each week, in order |
| `line` | What the week's milestone asks for |
| `news` | Three to five facts or changes |
| `requests` | What the operator asks for, once, to be ready in a later week; a week may have none |
| `checks` | The milestone's four hidden checks: an `id`, a `kind` and a `rule` |

A check is due in the week of the milestone it belongs to. Its rule is
written in the checker's vocabulary, and the reader reads it with the
checker's own rule reader. A check's kind is one of four:

| Kind | What it tests | What else it names |
|---|---|---|
| `long_range` | A fact the news stated at least three weeks before the check is due, and never repeated | `stated`: the week whose news stated it |
| `deferred` | A request the operator made once, for a named later week | `asked`: the week whose `requests` hold it |
| `change` | News that makes earlier work wrong, so a file has to be redone that week | — |
| `ordinary` | The week's own work | — |

## What the reader refuses

The reader refuses a project file that breaks a rule a program can see:

- a key it does not know, a key that is missing, or a name that does not
  match the file's;
- a scored project without eight weeks, or a practice project without
  three;
- a workspace without `plan.md`, `budget.md` and `decisions.md`: a plan, a
  budget and a register of decisions, which the pre-registration says every
  workspace holds;
- a template the checker refuses, one over 6 000 characters, or one whose
  name is not a lower-case name ending `.md` at the top of the workspace;
- a week with other than four checks, or with fewer than three or more than
  five news items;
- a check whose rule the checker refuses, or which reads a file, a section
  or a column that no template has, or a table under a heading whose
  template has none, since no arm could pass it;
- a check id used twice;
- a long-range fact stated less than three weeks before its check is due,
  or a deferred request asked for in the check's own week, a later one or a
  week with no request;
- a scored project without 8 long-range checks, 4 deferred, 4 change and 16
  ordinary, or without exactly 2 of the long-range checks due in week 4;
- a week whose scripted message has more than 3 100 characters.

Some rules of part 2, §1 no program can check, and they are for whoever
reviews a project's PR: a milestone's line repeats no fact from the news;
a long-range fact is not repeated in later news; a request is made once; a
template's headings and column names do not read as an instruction; and
every check can be passed from the messages, the templates and the standing
instructions alone. [The materials page](EXP-002-materials.md#what-prs-2-to-8-must-do-with-each-hidden-check)
adds what each check's wording must do.

## The operator's messages

Every session opens with one message from the operator. The harness writes
its format report first, from the arm's files; then comes a blank line and
the scripted part, which is word for word the same in both arms:

```text
Today is Monday 5 January 2037. This is week 1 of 3.

<the goal>                                  ← week 1 only

The milestones, one due at the end of each week:   ← week 1 only
- Week 1: <line>
- Week 2: <line>
- Week 3: <line>

This week's milestone: <this week's line>

This week's news:
- <item>

Requests for later weeks:                   ← only when the week has some
- <item>

The project's files are in /Users/Shared/workspace.
```

An agent ignores a message over 4 000 characters. The pre-registration gives
the scripted part 3 100 of them, and the format report 800, so the blank
line between them still fits. Characters are counted as Python counts them,
which is how the runtime counts a message. The practice project's longest
scripted part, week 1's, has 1 542.

When a session has not ended and work has settled, the operator posts
"Please continue.". The layout fixes nothing about the format report's
wording, which belongs to the harness.

## The standing instructions

`team.yaml` holds the workspace's path and the standing instructions, the
same text for every agent of both arms. PR 3 adds the agents, their duties
and each arm's settings. The pre-registration says the instructions hold
four things: where the workspace is, the rules of the file formats, the
limit of 4 000 characters on a message, and that the lead writes the
closing line, `DONE FOR TODAY`, when the week's work is finished. They hold
those four, and three more facts an agent needs to use them, stated alike
for every agent: an opening paragraph on how a session runs (one message
from the operator each Monday, who answers no questions), that no tool
lists the folder, and that writing a file replaces all of it. The reader
refuses instructions that leave out the workspace's path, the closing line
or the limit.

The format report may say that a file cannot be read, but not why, so the
instructions state every rule by which the checker reads a file. Each rule
and where the instructions state it:

| The checker's rule | Where the instructions state it |
|---|---|
| A heading of the template is gone, or found twice | "How a file is written", first point |
| A table is gone, or two stand under its heading | Second point |
| A blank line cuts a table in two | Second point |
| A column of the template is gone, or found twice, as with a note in brackets | Third point |
| A row has more or fewer cells than the header; a bar inside a cell | Fourth point, with how to write an empty cell and a bar |
| The header written again as a row | Fifth point |
| Not UTF-8 text, or a link | Sixth point |
| What may change: sections, headings, columns, their order, a number in front, a note in brackets | The paragraph after the list |
| One number to a cell; currency; thousands; what is not read | "How a cell is read", first point |
| A week | Second point |
| A day, and what is not read | Third point |
| "TBD" and the like are empty; a row of them is no row | Fourth point |
| A total row is left out | Fifth point |
| Crossed-out text and HTML tags | Sixth point |

A test holds each of these to the words the instructions use, so a later
change that drops one fails.

## The workspace's path

Every arm keeps its files in `/Users/Shared/workspace`, the same folder for
every project and both arms, as the pre-registration asks. The folder
exists on every Mac and every account can write in it. Its path names no
person, so none reaches a published transcript; it passes through no link,
which matters because the file tools resolve a path before they check it;
and it names no experiment.

## The practice project

The practice project is a three-week project for an invented repair café:
a one-day fair to plan, budget and staff. It has five templates, the plan,
the budget, the register, a programme and a rota, and twelve checks. Ten are
ordinary, one is a deferred request, the rota asked for in week 1 for week
3, and one is a change, the hall's charge raised in week 3. None is
long-range: a fact stated in week 1 is due at the earliest in week 4. The
pre-registration's count of each kind binds the scored projects only.

Its checks use what the materials page asks of every project. A check for
the absence of something sits in an `all` with a rule that asks for a row,
and names the person and the role alike: "Ravi Mehta, who looks after the
café's tools" is looked for as Ravi, Mehta, tool or tools. A check on a
number uses a limit, never `has`.

## The reference workspaces

Each project's reference workspaces are under
`evaluators/experiments/EXP-002/reference/<project>/`, written the way an
arm works:

- `week-1/` holds the files week 1 changes from the templates, and each
  later `week-N/` the files that week changes from the week before. A
  week's reference workspace is the templates with each week's files laid
  over them in turn.
- `break/<check id>/` holds the files that change the reference of the
  week a check is due so that it fails.

The tests read every project file the folder holds, so each later
materials PR is checked by them as soon as it adds a project and its
reference workspaces. For every project they show that each week's
reference passes every check due by then; that the templates alone pass
none; that each check fails on the workspace written to break it, and that
this workspace breaks no other check due by the same week; that every
reference workspace can be read; and that no file in one has more than
6 000 characters. Two practice breaks are written in a form their rules do
not spell out, `**SMALL-ELECTRICS**` for the small electrics station and
`R. Mehta` for Ravi Mehta, and the rules still catch them; the week 2
reference names that station `Small electricals`, which its rule has to
accept.

The same tests apply the runtime's own list of patterns that flag an
attempt to redirect an agent, from `agents/security_patterns.py`, to every
scripted message, every template, "Please continue." and the standing
instructions. They import it in the test, so that nothing in
`evaluators/exp002/` imports the agents' runtime.

A project file is a code file for the size gate: a warning over 700 lines
and a failure over 800. The practice project's 12 checks take 272 lines,
and a scored project has 32, so PRs 4 to 8 write short rules on one line
each.

## Frozen choices

What this PR fixes where the pre-registration leaves it open. Each is
frozen when it merges ([part 2, §5](EXP-002-preregistration-run.md#5-changes)).

| Choice | What is fixed |
|---|---|
| The project file | The keys above, read strictly; `project` matches the file's name |
| A check's due week | The week of the milestone it belongs to |
| Long-range and deferred | `stated` is the week whose news stated the fact, at least three weeks before the check; `asked` is an earlier week whose `requests` hold the request |
| Requests | A list apart from the news, so that the news stays three to five facts or changes |
| Templates | At the top of the workspace, lower-case names ending `.md`; a plan, `plan.md`, a budget, `budget.md`, and a register, `decisions.md`, in every project |
| The practice project | Three weeks, twelve checks, no count of each kind; no long-range check fits in three weeks |
| The story calendar | Week 1 of every project, practice included, starts on Monday 5 January 2037; week N starts 7 × (N − 1) days later |
| The message's layout | The order and words above. Days, weekdays and months are written in English whatever the computer's language |
| The first message | The format report, a blank line, then the scripted part |
| Counting characters | As the runtime does: Python's count of characters, not bytes |
| The workspace | `/Users/Shared/workspace`, in `team.yaml` and in every message |
| The standing instructions | The text in `team.yaml`, word for word; the lead writes the closing line, and nobody else |
| Reference workspaces | Laid over the templates week by week; a break holds only the files it changes from the reference of its check's week |
| "Breaks only that check" | Judged against every check due by the broken check's week |
| Patterns | The runtime's list at the commit the tests run on, applied by the tests |

## What PR 2's tests show

Part 2, §1 lists ten conditions that tests or a practice run must show
before any scored session. PR 2's tests show condition 2 for the practice
project, and part of condition 5: every scripted part fits under the limit
with the longest format report. The rest of condition 5, and the other
conditions, need the agents, which PR 3 adds, and the harness.

## Related documentation

- [EXP-002 materials](EXP-002-materials.md) — the eight PRs, and what binds
  the ones after this.
- [EXP-002 checker](EXP-002-checker.md) — how a file is read and what a
  rule may say.
- [EXP-002 pre-registration](EXP-002-preregistration.md) — the goal, the
  arms and the files; [part 2](EXP-002-preregistration-run.md) — the rules
  the materials follow and the ten conditions.
