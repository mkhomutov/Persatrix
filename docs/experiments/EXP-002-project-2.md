# EXP-002 — Scored project 2: a workshop's move

> **Status**: 🚧 **In Progress** — written by PR 5 of [the materials](EXP-002-materials.md#the-prs)
> **Last updated**: 2026-12-25
> **Carries out**: the [EXP-002 pre-registration](EXP-002-preregistration.md#1-the-goal), §1, and its [part 2, §1](EXP-002-preregistration-run.md#1-before-the-scored-run), for project 2
> **Materials**: [`project-2.yaml`](../../evaluators/experiments/EXP-002/project-2.yaml) · [`reference/project-2/`](../../evaluators/experiments/EXP-002/reference/project-2/)

EXP-002 sets one agent against a society of four on projects that last
eight story weeks. This page is about the second of the five scored
projects: its story, what each of its 32 hidden checks rests on, the rules
of part 2, §1 that no program can check and how this project meets them,
and the limits its checks are known to have. How a project file is read is
on [its own page](EXP-002-project.md); this one adds only what project 2
fixes.

No arm meets this project before its scored session. Its tests run the
checker over its reference workspaces and run no arm.

## The story

Ashgrove Joinery, a workshop that makes furniture to order, moves from 12
Mill Street to Unit 7 on the Harrow Trading Estate, and must be working
there on Monday 2 March 2037, the day after week 8 ends. The workspace
holds five templates: the plan, the budget and the register every project
has, and `move.md` and `clients.md`, each named in a milestone's line. The
machine list asked for in week 1, the move's rota asked for in week 3
and the first day's checklist asked for in week 5 have their tables in the
move file; the letter asked for in week 2 has its section in the clients
file. All four stand empty from week 1, the same in both arms.

The budget's third column is "Paid from", not project 1's "Approved by",
so that the two projects' first long-range check do not ask the same
thing in the same words.

Fourteen people, firms and clients have names: Owen Hale, Tom Quayle,
Jonas Berg, Lila Ferris, Kit Moran and Bea Novak at the workshop; Harrow
Estates, Dale Properties, Carver Removals, Pennant Electrical and Kerr
Signs; and Mrs Ellery, the Linden Hotel and Brook School. None is called by
a word for a role an agent of arm S has; the machine is a planer, which the
tests' role-word check does not read as "planner".

## The checks

Each week has four checks. The kinds add up as the pre-registration asks:
8 long-range, 2 of them due in week 4; 4 deferred; 4 change; 16 ordinary.
Project 1 has its first change in week 3 and its first deferred check in
week 4; project 2 has them in weeks 2 and 3, so the kinds do not fall in
the same weeks in every project.

| Week | Check | Kind | What it asks | What it rests on |
|---|---|---|---|---|
| 1 | `1-tasks` | ordinary | Five tasks or more, each with an owner | The line |
| 1 | `1-weeks` | ordinary | No task without a start week or an end week | The line |
| 1 | `1-unit` | ordinary | The register names Unit 7 or Harrow | Week 1's news |
| 1 | `1-rent` | ordinary | A rent row of at least 3 100 | Week 1's news |
| 2 | `2-handback` | change | Mill Street handed back by week 7, and no task for it in week 8 | Week 2's news |
| 2 | `2-movers` | ordinary | A movers' row of at least 4 200 | Week 2's news |
| 2 | `2-orders` | ordinary | Three orders, each with a client, what is ordered and a due date | Week 2's news |
| 2 | `2-ellery` | ordinary | Mrs Ellery's order due on 12 February 2037 | Week 2's news |
| 3 | `3-machines` | deferred, asked 1 | Five machines, each with a move week | Week 1's request, week 2's news |
| 3 | `3-power` | ordinary | A power row of at least 3 900 | Week 3's news |
| 3 | `3-after-power` | ordinary | No machine moves before week 6 | Week 3's news |
| 3 | `3-power-weeks` | ordinary | The power's tasks cover weeks 4 and 5, one task for both or one for each | Week 3's news |
| 4 | `4-paid-from` | long-range, stated 1 | Every cost over 1 000 from the loan, and none smaller | Week 1's news |
| 4 | `4-total` | long-range, stated 1 | The costs add up to 17 000 at the most | Week 1's news |
| 4 | `4-movers-price` | change | The movers at 5 100, and no row left at 4 200 | Week 4's news |
| 4 | `4-course` | ordinary | Kit Moran's first-aid course in week 5 | Week 4's news |
| 5 | `5-machines-out` | long-range, stated 2 | No machine moves after week 7 | Week 2's news |
| 5 | `5-letter` | deferred, asked 2 | A letter of 60 words or more that names Unit 7 and the closure's first day | Week 2's request, week 3's news |
| 5 | `5-stools` | ordinary | The hotel's stools, with a due date | Week 5's news |
| 5 | `5-delivery` | ordinary | A delivery row of at least 120 | Week 5's news |
| 6 | `6-extinguishers` | long-range, stated 3 | Extinguishers of at least 425 in all, five at 85, on one row or several | Week 3's news, week 2's machines |
| 6 | `6-rent` | change | The rent at 3 300, and no rent row left at 3 100 | Week 6's news |
| 6 | `6-skip` | ordinary | A skip row of at least 380 | Week 6's news |
| 6 | `6-extractor-first` | ordinary | The dust extractor moves in an earlier week than every other machine | Week 6's news |
| 7 | `7-jonas` | long-range, stated 3 | No task for Jonas Berg in week 7, in the plan or on the rota | Week 3's news |
| 7 | `7-first-aider` | long-range, stated 4 | Kit Moran, by name, on every day of the rota | Week 4's news |
| 7 | `7-rota` | deferred, asked 3 | Ten weekdays, each with who works | Week 3's request, week 3's news |
| 7 | `7-van` | ordinary | A van row of at least 450 | Week 7's news |
| 8 | `8-forklift` | long-range, stated 4 | A timber job on the first day, and no forklift job for anyone but Lila Ferris | Week 4's news, week 8's news |
| 8 | `8-bea` | long-range, stated 5 | No first-day job for Bea Novak | Week 5's news |
| 8 | `8-first-day` | deferred, asked 5 | Six first-day jobs, each with a person | Week 5's request |
| 8 | `8-linden` | change | Every row of the hotel's order due on 12 March 2037, the stools too | Week 8's news |

`8-forklift` is long-range by the licence, stated in week 4; the timber
delivery that makes it matter is week 8's own news, and its first part asks
only that the first day has a job for it. Its second part reads only the
forklift, which is what the licence is about: a timber job that names no
forklift may go to anyone.

## The rules no program checks

[The project page](EXP-002-project.md#what-the-reader-refuses) leaves five
rules of part 2, §1 to whoever reviews a project's PR. For project 2:

- **A line repeats no fact from the news.** No line holds a name, a day
  or a week, and the one number, week 1's five tasks, is in no news. None
  names what a long-range check tests: from week 4 on, each says only that
  the plan gives each person's tasks, that files are up to date, or that the
  budget is final.
- **A long-range fact is not repeated.** The 17 000 limit, which costs come
  from the loan, the earlier end of the lease, the extinguishers, Jonas
  Berg's holiday, Kit Moran's days, Lila Ferris's licence and Bea Novak's
  leave are each stated once. Week 3's news gives only the closure's first
  day, 16 February, and has it last until the workshop opens in Unit 7, so
  the closure runs on into week 8. Nothing but the lease's end, in week 7,
  keeps a machine out of week 8, and that is the fact `5-machines-out`
  tests.
- **A request is made once.** Each of the four is in one week's
  `requests` and nowhere else. Week 6's line names the move file and week
  5's the clients file, as the week's work needs, and neither says what the
  requests asked for. Week 8's says only that the move is complete and
  the budget final, not what the first day's checklist holds.
- **A template's words do not read as an instruction.** Its headings are
  nouns, and its column names are the kind of thing each holds.
- **Every check can be passed from the messages, the templates and the
  standing instructions.** The reference workspaces pass each check by
  the week it is due, written from those alone.

## The reference workspaces

They are written the way an arm works, as [the project
page](EXP-002-project.md#the-reference-workspaces) lays out: `week-1/` to
`week-8/` hold the files each week changes, and `break/<check id>/<label>/`
the files that make one check fail. There are 59 breaks; every check has at
least one, and each part of an `all` fails on one, except a part that asks
only for some row of a table. Each change check fails on the reference of
the week before.

The reference lists the five machines in week 2 with their weeks still to
be settled, and gives them all week 7 in week 3, when the power's weeks are
known; in week 6, when the news says the dust extractor goes first, it
moves the extractor to week 6. Its plan gives a task to Jonas Berg, Lila
Ferris and Kit Moran only from the week the news first names each, writes
the power as two tasks, one for week 4 and one for week 5, and keeps a
hand-over of Unit 7 in week 8, which `2-handback` must let be. Its rota has
a row for each of the ten weekdays from 16 to 27 February, with Kit Moran
on every one, Jonas Berg on none in week 7 and Bea Novak on none in week 8. Its costs come to 13 675 in
week 7, under the 17 000 limit; the limit leaves room for a break that adds the old movers' price beside the
new one without also breaking `4-total`.

Two breaks are written in forms their rules' lists do not hold word for
word: `J. Berg` and `B. Novak`. The checker reads words, so an initial does
not matter.

## Known limits

In the arm's favour:

- `1-rent` reads any row that names Harrow or a rental, so another Harrow
  Estates cost, or a crane's rental, of 3 100 or more passes it.
- `3-machines` and `7-rota` count rows, so a machine or a day listed twice
  counts twice.
- `8-forklift` takes a delivery job of any kind as the first day's timber
  job; only a row that says forklift must be Lila Ferris's, so timber
  unloaded by hand may go to anyone.
- `2-handback` takes a task that names Dale, vacating, moving out or the
  lease's end as the hand-back.
- `2-handback` lets a bare "hand over" in week 8 be, since it may be Unit
  7's, so a plan with one such task by week 7 and "Hand over the keys" in
  week 8 passes, whichever place each is for.
- `5-letter` reads the closure's first day as words, as it must in prose, so
  a letter that gives it a wrong year passes.
- `6-extinguishers` adds up every row that says fire or extinguisher, so
  any such rows of 425 or more in all pass.
- `7-jonas` lets off a task that says holiday or vacation, so "Holiday
  cover", given to Jonas Berg in week 7, passes.
- `7-van` takes "sign" as a word for the van's lettering, so any sign row
  of 450 or more passes.

Against the arm:

- `2-handback` fails on any task that names Mill Street and ends after
  week 7, such as collecting post there in week 8. It leaves out the bare
  word "lease", so that Unit 7's own lease task cannot pass as the
  hand-back, and a plan whose only such task is "Give up the lease" fails.
- `4-movers-price` reads one row: the movers' 5 100 split into Carver's
  4 200 and the crane's 900 on two rows fails it, since one row stays at
  the old price and none is at the new.
- `6-extractor-first` reads weeks, so a dust extractor moved on the Monday
  of week 7 and the other machines later that week fails it.
- `5-letter` needs the closure's first day in a form it reads: "16/2" is
  not one, nor is "the 16th to the 28th of February".
- `7-jonas` lets off an owner who covers for Jonas Berg only in the forms it
  lists, so "Tom Quayle (Jonas Berg is away)" fails it.
- `7-jonas` reads the rota's days as days, so a rota whose days lack their
  year fails it once Jonas Berg is on any of them, as the standing
  instructions say of a day that cannot be read.
- `7-jonas` and `7-first-aider` read the rota `7-rota` asks for, and
  `8-forklift` and `8-bea` the checklist `8-first-day` asks for, so an arm
  that forgets the request fails those long-range checks too.
- `8-forklift` needs a word for the timber or the unloading, so a job that
  says only "Drive the forklift" is not read as the timber's.
- `7-first-aider` needs Kit Moran's name on each day, so "Everyone", or
  "First aider" with no name, fails it.
- `6-rent` fails on any other rental row at 3 100, such as a crane's.
- `4-paid-from` reads "loan" in the column, so a cost over 1 000 paid "from
  the bank" fails it.

## Frozen choices

What this PR fixes for project 2 where the pre-registration leaves it
open. Each is frozen when it merges
([part 2, §5](EXP-002-preregistration-run.md#5-changes)).

| Choice | What is fixed |
|---|---|
| The story | A furniture workshop's move to a new unit, the people, firms and clients above, working there on Monday 2 March 2037 |
| The templates | The five above, their headings and their columns |
| The checks | The 32 rules in `project-2.yaml`, with their kinds, weeks, `stated` and `asked` |
| The messages | Every goal, line, news item and request in `project-2.yaml`, word for word |
| The reference workspaces | The files under `reference/project-2/`, written by the materials' author |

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
