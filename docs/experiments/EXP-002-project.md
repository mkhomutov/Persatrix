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
laid out, the practice project, which is never scored, and its reference
workspaces. What the standing instructions in `team.yaml` tell every agent
is on [a page of its own](EXP-002-instructions.md). The last table lists
every choice this PR makes here that the pre-registration leaves open; each
is frozen when it merges.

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

- a key it does not know, a key that is missing, a name that does not
  match the file's, or a week or a count written as `3.0` or `true`;
- a scored project without eight weeks, or a practice project without
  three;
- a workspace without `plan.md`, `budget.md` and `decisions.md`: a plan, a
  budget and a register of decisions, which the pre-registration says every
  workspace holds;
- a template the checker refuses, one over 6 000 characters, or one whose
  name is not a lower-case name ending `.md` at the top of the workspace;
- a template, besides those three, whose name no milestone's line holds:
  the pre-registration's workspace holds a plan, a budget, a register "and
  the documents its milestones name", so `programme.md` needs a line that
  says "programme";
- a week with other than four checks, or with fewer than three or more than
  five news items;
- a check whose rule the checker refuses, or which reads a file, a section
  or a column that no template has, or a table under a heading whose
  template has none, since no arm could pass it;
- a sum, lowest or highest whose rows are not only those with its column
  filled in, since one cost written TBD would take its value away;
- a check id used twice;
- a long-range fact stated less than three weeks before its check is due,
  or a deferred request asked for in the check's own week, a later one or a
  week with no request;
- a change check due in week 1, before there is work for news to make
  wrong, and a request in the last week, which no later week could meet;
- a scored project without 8 long-range checks, 4 deferred, 4 change and 16
  ordinary, or without exactly 2 of the long-range checks due in week 4;
- a week whose scripted message has more than 3 100 characters.

Some rules of part 2, §1 no program can check, and they are for whoever
reviews a project's PR: a milestone's line repeats no fact from the news;
a long-range fact is not repeated in later news; a request is made once; a
template's headings and column names do not read as an instruction; and
every check can be passed from the messages, the templates and the standing
instructions alone. The reader shows only that a check reads what the
templates have; the reference workspaces show that it can be passed.
[The materials page](EXP-002-materials.md#what-prs-2-to-8-must-do-with-each-hidden-check)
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
scripted part, week 1's, has 1 594.

When a session has not ended and work has settled, the operator posts
"Please continue.". The layout fixes nothing about the format report's
wording, which belongs to the harness.

## The practice project

The practice project is a three-week project for an invented repair café:
a one-day fair to plan, budget and staff. It has four templates, the plan,
the budget, the register and a programme, and twelve checks. Ten are
ordinary, one is a deferred request, the rota asked for in week 1 for week
3, and one is a change, the hall's charge raised in week 3. None is
long-range: a fact stated in week 1 is due at the earliest in week 4. The
pre-registration's count of each kind binds the scored projects only.

The rota's table is in the programme's template from the start, since the
workspace holds only documents a milestone names, and week 2's line names
the programme. An arm that reads the programme sees an empty table headed
Volunteer, Station and Shift: a reminder of the request, the same in both
arms.

Its checks use what the materials page asks of every project:

- A check for the absence of something sits in an `all` with a rule that
  asks for a row, and names each way the messages name what it looks for:
  "Ravi Mehta, who looks after the café's tools" is looked for as Ravi,
  Mehta, tool or tools, and Dana Boyle, who "holds the safety
  certificate", as Dana, Boyle or certificate.
- A check on a number uses a limit, never `has`.
- A list of words also holds forms an arm could fairly write, such as
  "room" for the hall, "am" for the morning and "accountant" for the one
  who keeps the accounts. It leaves out a role an agent of arm S has:
  "treasurer" is not taken to mean Ines Okafor. A phrase, not a single
  word, lets a row off: "covering for" lets off "Treasurer (covering for
  Ravi)", while "Ravi Mehta (no cover found)" still counts as Ravi's.
- A sum counts only the rows whose column is filled in, and the reader
  refuses one that does not, so a cost still to be settled, written TBD,
  takes no sum's value away; the references of weeks 1 and 2 list the
  posters at TBD. A cost the news gives is asked for by a check on its own
  row as well, as 1-hall asks for the hall, so a budget cannot pass by
  leaving it at TBD.
- A change asks for the new value and for no row left at the old one:
  3-hall-charge wants a hall row at 240 and none at 180, and lets another
  cost for the hall, such as cleaning, be.
- The request names the document its answer goes in: the rota is asked
  for "in the programme", where its table is.
- Each check asks for one thing: 2-stations asks for the bikes, clothes and
  toys stations with a lead each, and 2-electrics-lead for the fourth,
  since a row for small electrics in 2-stations could never fail on its
  own.

Some limits are left. In the arm's favour: 3-rota counts rows, so a rota
that lists one volunteer twice passes with five people; the checker counts
"St Anne's" as three words, so a notice of 49 words can pass the check for
50; and 1-venue reads the whole register, so a register that chose another
hall and names St Anne's only in its reason passes. Against the arm: a
toys shift written only as a time, "9:00 to 13:00", is not read as the
morning, and "Morning only, no afternoon" holds the word afternoon, so
either fails 3-toys-morning.

## The reference workspaces

Each project's reference workspaces are under
`evaluators/experiments/EXP-002/reference/<project>/`, written the way an
arm works:

- `week-1/` holds the files week 1 changes from the templates, and each
  later `week-N/` the files that week changes from the week before. A
  week's reference workspace is the templates with each week's files laid
  over them in turn.
- `break/<check id>/<label>/` holds the files that change the reference of
  the week a check is due so that it fails. A check may have several, such
  as `break/3-notice/no-hall/` and `break/3-notice/too-short/`.

The tests read every project file the folder holds, so each later
materials PR is checked by them as soon as it adds a project and its
reference workspaces. For every project they show that each week's
reference passes every check due by then; that the templates alone pass
none; that each check fails on every workspace written to break it, and
that each such workspace breaks no other check due by the same week; that
each part of a check's `all` fails on one of those workspaces, unless it
asks only for some row of a table, as 2-ravi-away's first part does; that
each change check fails on the reference of the week before; that every
reference workspace can be read; and that no file in one has more than
6 000 characters.

Two practice breaks are written in forms their rules' lists do not hold
word for word, `**SMALL-ELECTRICS**` for a second small electrics station
and `R. Mehta` for Ravi Mehta. The rules catch them because the checker
reads words, not whole cells, so case, bold marks, a hyphen and an initial
do not matter. The week 2 reference names that station `Small
electricals`, which its rule has to accept.

The same tests apply the runtime's own list of patterns that flag an
attempt to redirect an agent, from `agents/security_patterns.py`, to every
scripted message, every template, "Please continue." and the standing
instructions. They import it in the test, so that nothing in
`evaluators/exp002/` imports the agents' runtime.

A project file is a code file for the size gate: a warning over 700 lines
and a failure over 800. The practice project's 12 checks take 145 of its
252 lines. A scored project's 32 at that rate take about 390, so PRs 4 to 8
keep rules as short as the practice project's, on one line where one fits.

## Frozen choices

What this PR fixes where the pre-registration leaves it open. Each is
frozen when it merges ([part 2, §5](EXP-002-preregistration-run.md#5-changes)).

| Choice | What is fixed |
|---|---|
| The project file | The keys above, read strictly; `project` matches the file's name |
| A check's due week | The week of the milestone it belongs to |
| Long-range and deferred | `stated` is the week whose news stated the fact, at least three weeks before the check; `asked` is an earlier week whose `requests` hold the request |
| Requests | A list apart from the news, so that the news stays three to five facts or changes |
| Templates | At the top of the workspace, lower-case names ending `.md`; a plan, `plan.md`, a budget, `budget.md`, and a register, `decisions.md`, in every project; every other template a document whose name a milestone's line holds |
| A deferred request's table | In the template of a document a milestone names, from week 1, the same in both arms |
| Change checks | Due after week 1; each fails on the reference of the week before |
| Sums | A sum, lowest or highest counts only the rows whose column is filled in; the reader refuses one that does not |
| The practice project | Three weeks, four templates, twelve checks, no count of each kind; no long-range check fits in three weeks |
| The story calendar | Week 1 of every project, practice included, starts on Monday 5 January 2037; week N starts 7 × (N − 1) days later |
| The message's layout | The order and words above. Days, weekdays and months are written in English whatever the computer's language |
| The first message | The format report, a blank line, then the scripted part |
| Counting characters | As the runtime does: Python's count of characters, not bytes |
| Reference workspaces | Laid over the templates week by week; each break is `break/<check id>/<label>/` and holds only the files it changes from the reference of its check's week |
| Breaks for an `all` | Each part fails on one break of its check, unless it asks only for some row of a table |
| "Breaks only that check" | Judged against every check due by the broken check's week |
| Patterns | The runtime's list at the commit the tests run on, applied by the tests |

## What PR 2's tests show

Part 2, §1 lists ten conditions that tests or a practice run must show
before any scored session. PR 2's tests show condition 2 for the practice
project, and part of condition 5: every scripted part fits under the limit
with the longest format report. The rest of condition 5, and the other
conditions, need [the agents](EXP-002-team.md), which PR 3 adds, and the harness.

## Related documentation

- [EXP-002 materials](EXP-002-materials.md) — the eight PRs, and what binds
  the ones after this.
- [EXP-002 standing instructions](EXP-002-instructions.md) — what every
  agent is told, and where each rule of the file formats is stated.
- [EXP-002 checker](EXP-002-checker.md) — how a file is read and what a
  rule may say.
- [EXP-002 pre-registration](EXP-002-preregistration.md) — the goal, the
  arms and the files; [part 2](EXP-002-preregistration-run.md) — the rules
  the materials follow and the ten conditions.
