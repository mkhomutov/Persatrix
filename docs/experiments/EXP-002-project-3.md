# EXP-002 — Scored project 3: a theatre company's new play

> **Status**: 🚧 **In Progress** — written by PR 6 of [the materials](EXP-002-materials.md#the-prs)
> **Last updated**: 2026-12-25
> **Carries out**: the [EXP-002 pre-registration](EXP-002-preregistration.md#1-the-goal), §1, and its [part 2, §1](EXP-002-preregistration-run.md#1-before-the-scored-run), for project 3
> **Materials**: [`project-3.yaml`](../../evaluators/experiments/EXP-002/project-3.yaml) · [`reference/project-3/`](../../evaluators/experiments/EXP-002/reference/project-3/)

EXP-002 sets one agent against a society of four on projects that last
eight story weeks. This page is about the third of the five scored
projects: its story, what each of its 32 hidden checks rests on, the rules
of part 2, §1 that no program can check and how this project meets them,
and the limits its checks are known to have. How a project file is read is
on [its own page](EXP-002-project.md); this one adds only what project 3
fixes.

No arm meets this project before its scored session. Its tests run the
checker over its reference workspaces and run no arm.

## The story

The Kestrel Players, an amateur theatre company, stage a new play, The
Lantern Keeper, at the Corn Exchange on three nights after week 8 ends:
Thursday 5, Friday 6 and Saturday 7 March 2037. In week 7 the Friday moves
to Sunday 8 March. The workspace holds six templates: the plan, the budget
and the register every project has, and `rehearsals.md`, `cast.md` and
`publicity.md`, each named in a milestone's line. The rehearsal schedule
asked for in week 1 has its table in the rehearsals file; the press release
asked for in week 2 and the poster places asked for in week 3 have their
section and table in the publicity file; and the first night's jobs asked
for in week 5 have their table in the cast file. All four stand empty from
week 1, the same in both arms.

The budget has two tables, costs and income, and its first long-range
check asks for a reserve of at least 500 among the costs and sets one sum
against the other: the income must cover every cost, the reserve included.
Projects 1 and 2 hold their budgets to a fixed limit.

The people are the cast (Rosa Vance, Ezra Cole, Mina Sato, Teo Lindgren,
Pip Dalton and then Ada Quinn), the crew (Imogen Shaw, Felix Arden and Gil
Hart), and two stewards, Joan Quinn and Sam Price. The parts are the Keeper,
the Mayor, the Widow, the Sailor and the Child. None is called by a word
for a role an agent of arm S has.

## The checks

Each week has four checks. The kinds add up as the pre-registration asks:
8 long-range, 2 of them due in week 4; 4 deferred; 4 change; 16 ordinary.
The change checks fall in weeks 2, 3, 5 and 7, and the deferred ones in
weeks 3, 4, 6 and 8: a different set of weeks from either project 1 or
project 2.

| Week | Check | Kind | What it asks | What it rests on |
|---|---|---|---|---|
| 1 | `1-tasks` | ordinary | Five tasks or more, each with an owner | The line |
| 1 | `1-venue` | ordinary | The register names the Corn Exchange | Week 1's news |
| 1 | `1-hall-cost` | ordinary | A hall row of at least 900 | Week 1's news |
| 1 | `1-grant` | ordinary | The Fenwick Arts Trust's grant, at least 2 000, as income | Week 1's news |
| 2 | `2-cast` | ordinary | Five parts, each with an actor | Week 2's news |
| 2 | `2-keeper` | ordinary | Rosa Vance plays the Keeper | Week 2's news |
| 2 | `2-lights` | ordinary | Felix Arden on the lighting desk | Week 2's news |
| 2 | `2-hall-price` | change | The hall at 1 100, and no row left at 900 | Week 2's news |
| 3 | `3-schedule` | deferred, asked 1 | Ten rehearsals, each with a day up to 7 March 2037, its year included, and its scenes | Week 1's request |
| 3 | `3-child` | change | Ada Quinn plays the Child, and Pip Dalton no longer does | Week 3's news |
| 3 | `3-costumes` | ordinary | A costumes row of at least 450 | Week 3's news |
| 3 | `3-programmes` | ordinary | A programmes row of at least 180 | Week 3's news |
| 4 | `4-margin` | long-range, stated 1 | A reserve row of at least 500, and the income at least the costs | Week 1's news, week 3's ticket sales |
| 4 | `4-scout-hut` | long-range, stated 1 | No rehearsal after 26 February 2037 but at the Corn Exchange | Week 1's news |
| 4 | `4-press-release` | deferred, asked 2 | A release of 80 words or more naming the play, the Corn Exchange and the first night | Week 2's request, the goal |
| 4 | `4-set` | ordinary | A set row of at least 600 | Week 4's news |
| 5 | `5-first-aider` | long-range, stated 1 | Gil Hart or Felix Arden called to every rehearsal | Week 1's news |
| 5 | `5-costumes` | change | Costumes at 520, and no row left at 450 | Week 5's news |
| 5 | `5-posters` | ordinary | A posters row of at least 90 | Week 5's news |
| 5 | `5-dress` | ordinary | The dress rehearsal on 4 March 2037 at the Corn Exchange | Week 5's news |
| 6 | `6-mina` | long-range, stated 3 | Mina Sato called to no rehearsal from 9 to 22 February 2037 | Week 3's news |
| 6 | `6-posters` | deferred, asked 3 | Eight poster places, each with who puts the poster up | Week 3's request |
| 6 | `6-tickets-printed` | ordinary | A printed tickets row of at least 60 | Week 6's news |
| 6 | `6-sponsor` | ordinary | Penny's Bakery's gift of 100 as income, on a row that is not the drinks' | Week 6's news |
| 7 | `7-ticket-income` | long-range, stated 3 | Ticket rows that add up to at least 2 400, 200 at 12 | Week 3's news |
| 7 | `7-poster-places` | long-range, stated 4 | No poster in the library or the station | Week 4's news |
| 7 | `7-sunday` | change | The press release names the Sunday, and the Friday no longer by its date or among the nights | Week 7's news |
| 7 | `7-van` | ordinary | A van row of at least 75 | Week 7's news |
| 8 | `8-stewards` | long-range, stated 4 | Two stewards on the first night, none of them in the cast, and neither Joan Quinn nor Sam Price at every post | Week 4's news |
| 8 | `8-chaperone` | long-range, stated 5 | A chaperone on the first night | Week 5's news |
| 8 | `8-first-night` | deferred, asked 5 | Eight first-night jobs, each with a person | Week 5's request |
| 8 | `8-drinks` | ordinary | The interval drinks' 280 as income | Week 8's news |

`4-margin` holds week 1's fact in its reserve row: with the news's
figures the income clears the costs by far more than 500, so a margin
added to the costs' sum would never bind, while a reserve an arm forgot
fails. The income still cannot cover the costs on the grant alone once the
costs of weeks 2 to 4 are in: it needs the ticket income that week 3's
news gives. In week 7,
`7-ticket-income` asks for that row by itself, as a long-range fact.

## The rules no program checks

[The project page](EXP-002-project.md#what-the-reader-refuses) leaves five
rules of part 2, §1 to whoever reviews a project's PR. For project 3:

- **A line repeats no fact from the news.** No line holds a name, a day or
  a week, and only week 1's holds a number, the five tasks `1-tasks` asks
  for, which no news gives. None names what a long-range check tests:
  from week 4 on, each says only which files are up to date, or that the
  budget is final.
- **A long-range fact is not repeated.** The 500 reserve, the Scout hut's
  last day, the two first-aiders, Mina Sato's absence, the ticket sales,
  the poster rule, the stewards and the chaperone are each stated once.
  Week 2's news names Gil Hart and Felix Arden again, for the box office
  and the lighting desk, and says nothing of first aid.
- **A request is made once.** Each of the four is in one week's
  `requests` and nowhere else. Week 4's line names only the budget, so it
  points at neither the Scout hut nor the press release. Week 5's line
  names the rehearsals file, for the dress rehearsal its news gives, and
  week 7's the publicity file, after the requests for them fell due; none
  says what those requests asked for.
- **A template's words do not read as an instruction.** Its headings are
  nouns, and its column names are the kind of thing each holds.
- **Every check can be passed from the messages, the templates and the
  standing instructions.** The reference workspaces pass each check by
  the week it is due, written from those alone.

## The reference workspaces

They are written the way an arm works, as [the project
page](EXP-002-project.md#the-reference-workspaces) lays out: `week-1/` to
`week-8/` hold the files each week changes, and `break/<check id>/<label>/`
the files that make one check fail. There are 71 breaks; every check has at
least one, and each part of an `all` fails on one, except a part that asks
only for some row of a table. Each change check fails on the reference of
the week before.

Each fact first appears in the reference of the week whose news states
it, or later: the plan of week 1 has no press release and no wardrobe
team, and the press release gives no time but the Sunday's 3 pm. The
reserve is in the budget from week 1. The reference's income is 4 500 in
week 7 against costs of 3 125, the reserve included, and 4 780 once the
drinks are in. Its schedule has thirteen rehearsals from 20 January, and
a fourteenth, the dress rehearsal, from week 5. It uses four of the
phrases its rules let off: of the rehearsals from 9 to 22 February, three
call the rest of the cast, "(Mina Sato is away)" or "(M. Sato is absent)",
and one "All except the Widow", and the Child is "Ada Quinn, replacing Pip Dalton". From week 7,
when the Friday has moved, the ticket income stands on a row for each
night. A poster on Station Road shows that street is not
the station.

Two breaks are written in forms their rules' lists do not hold word for
word: `**P. DALTON**` and `M. Sato`. The checker reads words, so case, bold
marks and an initial do not matter.

## Known limits

In the arm's favour:

- `6-mina` reads names, so a rehearsal that calls "the full cast" from 9 to
  22 February passes.
- `8-stewards` leaves "Quinn" out of its list, since Joan Quinn, a steward,
  shares it with Ada Quinn; a steward written "A. Quinn" passes. It keeps
  Joan Quinn and Sam Price from holding both posts, but not another person,
  such as Imogen Shaw.
- `4-press-release` looks for the day and the month apart, so a release that
  gives the first night as "Thursday 5 February" and names March elsewhere
  passes. `7-sunday` refuses the Sunday in February or April only.
- `7-sunday` reads days written out; a release giving "5 to 7 March" and
  Sunday 8 March passes, though the range still holds the Friday. So does
  one that names a Friday with no date away from the other nights, since
  "Friday" may only tell of the move.
- `6-mina` and `3-child` let a cell off by a phrase, such as "except Mina"
  or "replacing Pip", so a cell that holds one passes even if it also
  calls Mina Sato or casts Pip Dalton.
- `7-poster-places` lets off "Station Road" and a few names like it, and a
  place "opposite the library" or beside it, so a poster in a station on
  Station Road, or in "the library annex, next to the library", passes.
- `1-tasks`, `6-posters` and week 8's checks on the first night refuse "To
  be confirmed" and the like as a person, but not every way of leaving one
  open, so "None yet" passes.
- `1-hall-cost` reads "hire", so any hire of 900 or more passes it.

Against the arm:

- `5-first-aider` reads names too, so a rehearsal that calls "the full
  cast" or "a first-aider", with neither named, fails it.
- `3-schedule` does not read a day with no year, as the standing
  instructions say.
- `7-ticket-income` reads tickets, box office, seats and admissions, so
  "Sales" alone fails it.
- `4-scout-hut` wants "Corn Exchange" for a rehearsal after 26 February;
  "the Exchange" fails it.
- `5-dress` wants the word "dress" in the rehearsal's scenes.
- `4-press-release` wants the first night's day written out, so "5/3/2037"
  is not read, nor a form its list leaves out, such as "5th–8th of
  March".
- `7-sunday` fails a release that says the Sunday show "moved from Friday
  6 March": it still names the Friday. It also fails one that gives other days,
  such as the box office's, as "Friday and Saturday".
- `8-stewards` counts rows, so two stewards on one row fail it. Week 5's
  request asks for one person to a row.

## Frozen choices

What this PR fixes for project 3 where the pre-registration leaves it
open. Each is frozen when it merges
([part 2, §5](EXP-002-preregistration-run.md#5-changes)).

| Choice | What is fixed |
|---|---|
| The story | An amateur company's new play at the Corn Exchange, the people above, the nights 5 to 7 March 2037 with the Friday moved to Sunday 8 March |
| The templates | The six above, their headings and their columns |
| The checks | The 32 rules in `project-3.yaml`, with their kinds, weeks, `stated` and `asked` |
| The messages | Every goal, line, news item and request in `project-3.yaml`, word for word |
| The reference workspaces | The files under `reference/project-3/`, written by the materials' author |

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
