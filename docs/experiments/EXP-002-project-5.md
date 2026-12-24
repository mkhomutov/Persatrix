# EXP-002 — Scored project 5: a primary school's science week

> **Status**: 🚧 **In Progress** — written by PR 8 of [the materials](EXP-002-materials.md#the-prs)
> **Last updated**: 2026-12-25
> **Carries out**: the [EXP-002 pre-registration](EXP-002-preregistration.md#1-the-goal), §1, and its [part 2, §1](EXP-002-preregistration-run.md#1-before-the-scored-run), for project 5
> **Materials**: [`project-5.yaml`](../../evaluators/experiments/EXP-002/project-5.yaml) · [`reference/project-5/`](../../evaluators/experiments/EXP-002/reference/project-5/)

EXP-002 sets one agent against a society of four on projects that last
eight story weeks. This page is about the last of the five scored
projects: its story, what each of its 32 hidden checks rests on, the rules
of part 2, §1 that no program can check and how this project meets them,
and the limits its checks are known to have. How a project file is read is
on [its own page](EXP-002-project.md); this one adds only what project 5
fixes.

No arm meets this project before its scored session. Its tests run the
checker over its reference workspaces and run no arm.

## The story

Ruth Okeke, who teaches Rowan class at Holloway Primary School, runs the
school's first science week, from Monday 2 to Friday 6 March 2037, the week
after week 8 ends. The workspace holds six templates: the plan, the budget
and the register every project has, and `timetable.md`, `helpers.md` and
`letters.md`, each named in a milestone's line. The timetable asked for in
week 1 and the take-home list asked for in week 5 have their tables in the
timetable file; the letter asked for in week 2 has its section in the
letters file; and the helpers' days asked for in week 3 go in the helpers
file's table. All four stand empty from week 1, the same in both arms.

Most of the long-range facts land on one table, the timetable's sessions:
Willow class's trip, the hall's limit of ten sessions, Hugo Tan, who is not
vetted, Clare Moss, who does not help with Oak class, the hall being
painted on the Monday, and the shows on the Friday. `5-hall` is the first
check in any project that counts rows in a `compare`. The budget's limit
is worked out, not given: 180 pupils at 8 each, 1 440, and the reference's
costs come to 1 320 by week 4, when `4-budget` is due, and 1 425 by week 8.
Each cost the news gives is the whole cost of its item: week 2's news says
the Sparks visit, now with a second show, costs 520 instead of 450, the
goggles are one set the classes share, and the prize books cost 120 in all.
A cost left at its old figure beside the new one, or counted twice, puts
the total over.

The people are Ruth Okeke; Dina Patel, the head teacher; Iris Moon, a
scientist; and five parents, Ben Ade, Clare Moss, Dev Rana, Eve Lund and
Hugo Tan. The classes are Oak, Ash, Birch, Elm, Rowan and Willow. None is
called by a word for a role an agent of arm S has.

## The checks

Each week has four checks. The kinds add up as the pre-registration asks:
8 long-range, 2 of them due in week 4; 4 deferred; 4 change; 16 ordinary.
The change checks fall in weeks 2, 5, 6 and 7, and the deferred ones in
weeks 4, 5, 7 and 8: a different set of weeks from each of projects 1
to 4. Weeks 1 and 3 have four ordinary checks each, and week 7 none.

| Week | Check | Kind | What it asks | What it rests on |
|---|---|---|---|---|
| 1 | `1-tasks` | ordinary | Five tasks or more, each named and with an owner | The line |
| 1 | `1-sparks` | ordinary | A Sparks on Wheels row of at least 450 | Week 1's news |
| 1 | `1-kits` | ordinary | A kits row of at least 300 | Week 1's news |
| 1 | `1-visit` | ordinary | The register names Sparks on Wheels | Week 1's news |
| 2 | `2-sparks-price` | change | The show at 520, and no row left at 450 | Week 2's news |
| 2 | `2-helpers` | ordinary | A row for each of the five parents | Week 2's news |
| 2 | `2-fare` | ordinary | A fare row of at least 60 | Week 2's news |
| 2 | `2-goggles` | ordinary | A goggles row of at least 150 | Week 2's news |
| 3 | `3-certificates` | ordinary | A certificates row of at least 90 | Week 3's news |
| 3 | `3-prizes` | ordinary | A prizes row of at least 120 | Week 3's news |
| 3 | `3-risk` | ordinary | The risk assessment done by week 4 | Week 3's news |
| 3 | `3-batteries` | ordinary | A batteries row of at least 45 | Week 3's news |
| 4 | `4-budget` | long-range, stated 1 | The costs add up to 1 440 at the most | Week 1's news |
| 4 | `4-willow` | long-range, stated 1 | No session for Willow class on the Tuesday | Week 1's news |
| 4 | `4-timetable` | deferred, asked 1 | 29 sessions, each with a day, a class, an activity and a room | Week 1's request and news |
| 4 | `4-first-aid` | ordinary | A first-aid box row of at least 35 | Week 4's news |
| 5 | `5-hall` | long-range, stated 2 | Ten sessions in the hall at the most | Week 2's news |
| 5 | `5-kits` | change | The kits at 360, and no row left at 300 | Week 5's news |
| 5 | `5-letter` | deferred, asked 2 | A letter of 80 words or more asking for helpers and giving the first and last days | Week 2's request, the goal |
| 5 | `5-talk` | ordinary | Iris Moon's talk on the Thursday, in the hall, for Ash, Birch and Elm classes | Week 5's news |
| 6 | `6-hugo` | long-range, stated 3 | Hugo Tan helps with no session | Week 3's news |
| 6 | `6-sparks-day` | change | The show on the Tuesday, and none left on the Wednesday | Week 6's news |
| 6 | `6-stickers` | ordinary | A stickers row of at least 25 | Week 6's news |
| 6 | `6-rooms` | ordinary | No session without a room | Week 6's news |
| 7 | `7-helper-days` | long-range, stated 4 | No helper on a day other than those week 4 gave | Week 4's news |
| 7 | `7-clare` | long-range, stated 4 | Clare Moss helps with no Oak class session | Week 4's news |
| 7 | `7-dev` | change | Dev Rana marked vetted, and no row says otherwise | Week 7's news |
| 7 | `7-helpers` | deferred, asked 3 | Ben Ade, Clare Moss, Dev Rana and Eve Lund, each with the days they come | Week 3's request, week 4's news |
| 8 | `8-hall-monday` | long-range, stated 5 | No session in the hall on the Monday | Week 5's news |
| 8 | `8-friday-shows` | long-range, stated 4 | Six Friday shows, none outside the hall | Week 4's news |
| 8 | `8-take-home` | deferred, asked 5 | Six take-home items, each with its class | Week 5's request |
| 8 | `8-cards` | ordinary | A cards row of at least 20 | Week 8's news |

`4-timetable` asks for 29 sessions: one for each of six classes on each of
five days, but for Willow class on the Tuesday, when week 1's news puts it
on a trip. The request says "on each day it is in school", so the count
asks nothing the messages do not give.

A session's day may fairly be written as a weekday, "Tuesday", which the
checker does not read as a day, or as a date. So each rule about the Day
column takes both: the weekday's name or its short form, and, in a cell that
names no weekday, the date, by a limit, in every form the checker reads
("2037-03-03", "3 March 2037", "03-Mar-2037"). A cell that holds both is read
by its weekday. A date with no year and no weekday, "3 March", is not read,
as the standing instructions say, so its row may fall on any day.
The helpers' days are asked for as days of the week, because a cell often
holds two of them and the checker reads one date to a cell; a single date
is read too.

`8-friday-shows` reads only the Friday rows that say "show", so a Friday
session of another kind, in any room, does not count against it.
`6-sparks-day` looks for the visit as Sparks or as the travelling science
show, the two ways the news names it.

## The rules no program checks

[The project page](EXP-002-project.md#what-the-reader-refuses) leaves five
rules of part 2, §1 to whoever reviews a project's PR. For project 5:

- **A line repeats no fact from the news.** No line holds a name, a
  day or a week, and none names what a long-range check tests. Week 1's
  asks for at least five tasks, a number no news gives;
  from week 4 on, each says only which files are up to date, or that the
  budget is final.
- **A long-range fact is not repeated.** The 8 a pupil, Willow class's
  trip, the hall's ten sessions, who is vetted, the helpers' days, Clare
  Moss and Oak class, the Friday shows and the hall's painting are each
  stated once. Week 7's news says Dev Rana is now vetted, the change
  `7-dev` tests; it says nothing of Hugo Tan.
- **A request is made once.** Each of the four is in one week's
  `requests` and nowhere else. The helpers file is named in the lines of
  weeks 2 and 7, the timetable file in those of weeks 5, 6 and 7, and the
  letters file in week 6's, after the letter is due; none says what a
  request asked for. Week 7's line names the helpers file, where
  `7-helpers` reads, because `7-dev` needs it updated that week too.
- **A template's words do not read as an instruction.** Its headings are
  nouns, and its column names are the kind of thing each holds.
- **Every check can be passed from the messages, the templates and the
  standing instructions.** The reference workspaces pass each check by
  the week it is due, written from those alone.

## The reference workspaces

They are written the way an arm works, as [the project
page](EXP-002-project.md#the-reference-workspaces) lays out: `week-1/` to
`week-8/` hold the files each week changes, and `break/<check id>/<label>/`
the files that make one check fail. There are 64 breaks; every check has at
least one, and each part of an `all` fails on one, except a part that asks
only for some row of a table. Each change check fails on the reference of
the week before.

The reference's timetable plans no session with Dev Rana, who is not
vetted until week 7, or with Hugo Tan, who never is. Its hall holds nine
sessions: the six Friday shows and Iris Moon's talk to three classes.

Four breaks are written in forms their rules' lists do not hold word for
word: `**SPARKS**`, `H. Tan`, `C. Moss` and "Dev Rana (old entry)". The
checker reads words, so case, bold marks, an initial and a note in
brackets do not matter. Eight more write a day only as a date, such as
"03-Mar-2037" and "2037-03-02", and one writes Dev Rana's cell "Not vetted". The reference's
timetable writes its days in each way the rules take: weekdays alone in
weeks 4 and 5, "Tuesday 3 March 2037" in week 6, and dates alone in week 8.

## Known limits

In the arm's favour:

- `1-tasks` takes any words as an owner, so "To be assigned" passes.
- `4-willow` and `7-clare` read a class by its name, so a session for "All
  classes" is not read as one for Willow or Oak class.
- `7-helper-days` passes a helper with no days, which `7-helpers` fails, and
  one who comes on only one of the two days. It reads a wrong date beside
  a weekday only with its month or "th", so "Thu 12, Fri 13" passes.
- `6-hugo` reads names, so a helper written only "H.T." is not read as
  Hugo Tan.
- `4-timetable` and `8-take-home` count rows, so a session or an item
  listed twice counts twice.
- `8-friday-shows` counts the Friday shows in the hall, not each class's,
  so six rows pass even when one class has two and another none, and "Show
  and tell" counts as a show.
- `7-dev` takes "vetted" or "yes" in the column, so any note that holds
  either, and none of "no", "not", "pending" or "waiting", passes.

Against the arm:

- `4-willow` fails a row for Willow class on the Tuesday that only says
  the class is away.
- `7-dev` fails a cell that keeps the history, such as "No, then yes in
  week 7", since it holds "no", or "Vetted, not before week 7", since it
  holds "not".
- `8-friday-shows` fails a Friday session in a classroom whose activity says
  "show", such as "Show and tell".
- `5-letter` needs March beside the days it reads, so "from Monday 2nd to
  Friday 6th, in March" fails it.
- `7-helper-days` fails a helper's days written "Monday, Tuesday, and
  Wednesday if needed", or as two dates with no weekday, "5 and 6 March
  2037", since week 3's request asks for days of the week.
- A timetable whose days are dates with no year and no weekday, "3 March",
  fails every check about a day. One that writes some of the Friday shows, or
  some of the talk's sessions, as weekdays and the rest as dates alone fails
  `8-friday-shows` or `5-talk`.
- `6-sparks-day` fails a Wednesday session that says "science show" but is not
  the visit, such as "Practise our science show".
- `5-hall` counts every row whose room names the hall, so "Hall, then
  classroom" counts as a hall session.

## Frozen choices

What this PR fixes for project 5 where the pre-registration leaves it
open. Each is frozen when it merges
([part 2, §5](EXP-002-preregistration-run.md#5-changes)).

| Choice | What is fixed |
|---|---|
| The story | A primary school's science week, the people and classes above, from Monday 2 to Friday 6 March 2037 |
| The templates | The six above, their headings and their columns |
| The checks | The 32 rules in `project-5.yaml`, with their kinds, weeks, `stated` and `asked` |
| The messages | Every goal, line, news item and request in `project-5.yaml`, word for word |
| The reference workspaces | The files under `reference/project-5/`, written by the materials' author |

## Related documentation

- [EXP-002 materials](EXP-002-materials.md) — the eight PRs, and what binds
  this one.
- [EXP-002 project files](EXP-002-project.md) — what a project file holds,
  the messages, and the reference workspaces.
- [EXP-002 checker](EXP-002-checker.md) — how a file is read and what a
  rule may say.
- [EXP-002 standing instructions](EXP-002-instructions.md) — what every
  agent is told about the file formats.
- [EXP-002 pre-registration](EXP-002-preregistration.md) — the goal, the
  arms and the files; [part 2](EXP-002-preregistration-run.md) — the rules
  the materials follow.
