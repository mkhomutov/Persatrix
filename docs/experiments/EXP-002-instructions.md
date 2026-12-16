# EXP-002 — The standing instructions

> **Status**: 🚧 **In Progress** — written by PR 2 of [the materials](EXP-002-materials.md#the-prs), [#1187](https://github.com/mkhomutov/Persatrix/pull/1187)
> **Last updated**: 2026-12-16
> **Carries out**: the [EXP-002 pre-registration](EXP-002-preregistration.md), §2 (the team), and [part 2, §1](EXP-002-preregistration-run.md#1-before-the-scored-run)
> **Code**: [`team.py`](../../evaluators/exp002/team.py) · **Materials**: [`team.yaml`](../../evaluators/experiments/EXP-002/team.yaml)

Every agent in EXP-002, in both arms, is given the same standing
instructions: what it needs to know about the shared folder of files it
works in, how those files must be written so that the checker can read
them, the limit on a message, and who closes each week. This page says what
they hold and why, where each rule of the file formats is stated, and why
the folder is where it is.

## What they hold

`team.yaml` holds the workspace's path and the standing instructions, the
same text for every agent of both arms. It also holds the agents, their
duties and each arm's settings, which have [a page of their own](EXP-002-team.md).
The pre-registration says the instructions hold
four things: where the workspace is, the rules of the file formats, the
limit of 4 000 characters on a message, and that the lead writes the
closing line, `DONE FOR TODAY`, when the week's work is finished. They hold
those four only. That no tool lists the folder and that writing a file
replaces all of it belong to where the workspace is and how it is used,
and so does the one thing they say of the operator's message: that its
report names the files and which cannot be read. They say nothing about how
a session runs or what else the message holds, which the message shows by
naming its own parts: a sentence that pointed at the requests, or at the
milestones given in week 1, would point at what the deferred and long-range
checks measure. Nor do they say how to do the work: that an empty or
unread week, day or amount may be taken as any is a rule of reading a
cell, and what an arm does about it is its own affair. The reader refuses instructions
that leave out the workspace's path, the closing line or the limit. Arm O's
one agent writes the closing line because its identity gives it [the lead's
duty in the lead's words](EXP-002-team.md#what-each-agent-is-told).

The format report may say that a file cannot be read, but not why, so the
instructions state each way a file cannot be read that the
[checker's page](EXP-002-checker.md#what-a-workspace-file-looks-like)
lists, and the ways of writing a heading or a table that this PR's review
found the checker reads otherwise than a person would. Each, and where the
instructions state it:

| The checker's rule | Where the instructions state it |
|---|---|
| What a heading is: a line that starts with one to six `#` and a space | "How a file is written", the opening lines |
| A heading of the template is gone, or found twice, as when an added heading has its words and a note in brackets | First point |
| A table is gone, or two stand under its heading, as under a deeper heading the arm added | Second point |
| A blank line or a line of text cuts a table in two | Second point |
| A column of the template is gone, or found twice, as with a note in brackets | Third point |
| A row has more or fewer cells than the header; a bar inside a cell | Fourth point, with how to write an empty cell and a bar |
| The header written again as a row | Fifth point |
| Not UTF-8 text, or a link | Sixth point |
| What may change: sections, headings, columns, their order, a number in front, a note in brackets | The paragraph after the list |
| A file written inside a fenced block; a heading underlined instead of marked | The paragraph after the list |
| One number to a cell; currency; thousands; what is not read, a note in brackets included; 0 for a cost of nothing | "How a cell is read", first point |
| A week | Second point |
| A day, and what is not read | Third point |
| "TBD" and the like are empty; a row of them is no row | Fourth point |
| A week, day or amount empty or unread may be taken as any | Fifth point |
| A total row is left out | Sixth point |
| Crossed-out text and HTML tags | Seventh point |

A test holds each of these to the words the instructions use, so a later
change that drops one fails.

## The workspace's path

Every arm keeps its files in `/Users/Shared/workspace`, the same folder for
every project and both arms, as the pre-registration asks. Its parent,
`/Users/Shared`, is a folder on every Mac that every account can write in;
the harness makes `workspace` in it before the first session, as it puts
the templates there. Its path names no
person, so none reaches a published transcript; it passes through no link,
which matters because the file tools resolve a path before they check it;
and it names no experiment.

## Frozen choices

What this PR fixes here where the pre-registration leaves it open. Each is
frozen when it merges ([part 2, §5](EXP-002-preregistration-run.md#5-changes)).

| Choice | What is fixed |
|---|---|
| The workspace | `/Users/Shared/workspace`, in `team.yaml` and in every message |
| The standing instructions | The text in `team.yaml`, word for word: the four things the pre-registration lists, and nothing on how a session runs; the lead writes the closing line, and nobody else |

## Related documentation

- [EXP-002 team](EXP-002-team.md) — who works in each arm, their duties and
  the arms' settings.
- [EXP-002 project files](EXP-002-project.md) — what a project file holds,
  the messages and the practice project.
- [EXP-002 checker](EXP-002-checker.md) — how a file is read; the rules
  stated here are its rules.
- [EXP-002 materials](EXP-002-materials.md) — the eight PRs.
