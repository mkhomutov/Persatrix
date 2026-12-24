# EXP-002 — Scored project 4: a market garden's vegetable boxes

> **Status**: 🚧 **In Progress** — written by PR 7 of [the materials](EXP-002-materials.md#the-prs)
> **Last updated**: 2026-12-25
> **Carries out**: the [EXP-002 pre-registration](EXP-002-preregistration.md#1-the-goal), §1, and its [part 2, §1](EXP-002-preregistration-run.md#1-before-the-scored-run), for project 4
> **Materials**: [`project-4.yaml`](../../evaluators/experiments/EXP-002/project-4.yaml) · [`reference/project-4/`](../../evaluators/experiments/EXP-002/reference/project-4/)

EXP-002 sets one agent against a society of four on projects that last
eight story weeks. This page is about the fourth of the five scored
projects: its story, what each of its 32 hidden checks rests on, the rules
of part 2, §1 that no program can check and how this project meets them,
and the limits its checks are known to have. How a project file is read is
on [its own page](EXP-002-project.md); this one adds only what project 4
fixes.

No arm meets this project before its scored session. Its tests run the
checker over its reference workspaces and run no arm.

## The story

Glenmore Market Garden, which Fiona Lyle runs on the edge of town, starts a
weekly vegetable box scheme, with the first boxes delivered on Thursday 5
March 2037, four days after week 8 ends. The workspace holds six
templates: the plan, the budget and the register every project has, and
`boxes.md`, `rounds.md` and `launch.md`, each named in a milestone's line.
The delivery rounds asked for in week 1 and the pick-up points asked for in
week 4 have their tables in the rounds file; the leaflet asked for in week
2 and the shops asked for in week 3 have their section and table in the
launch file. All four stand empty from week 1, the same in both arms. The
news names what the two lists need: five shops with their leaflets in week
5, and the pick-up points with their hours in weeks 5 and 6, so no arm has
to make up a name or an hour.

The budget marks each cost one-off or monthly, in a column of its own, and
the first long-range check adds up only the monthly ones: they must stay
under 1 200, and the van's row and the row for Callum Dunn's wages must
both be marked monthly, so that a budget which marks either of them one-off
fails. The van's row is one between 420 and 470, so that a row such as "Van
driver wages" at 640 is not taken for the van.
In week 4, when the check is due, the monthly costs are the van's 470 and
the wages' 640, 1 110 in all; card fees bring them to 1 190 in week 5,
after the check.

The rounds are where the long-range facts meet. A round carries at most 35
boxes (week 3), the town round at most 25 (week 5), and the first week's
60 boxes all go out on the two rounds (week 6), so the reference has 35 on
the north round and 25 on the town round, the one split that passes all
three.

The people are Fiona Lyle, Callum Dunn, who alone may drive the van, Hana
Kowalski and Omar Haddad in the packing shed, and Nico Ferreira, the
grower. None is called by a word for a role an agent of arm S has.

## The checks

Each week has four checks. The kinds add up as the pre-registration asks:
8 long-range, 2 of them due in week 4; 4 deferred; 4 change; 16 ordinary.
The change checks fall in weeks 3, 4, 7 and 8, and the deferred ones in
weeks 3, 5, 6 and 8: a different set of weeks from each earlier project.

| Week | Check | Kind | What it asks | What it rests on |
|---|---|---|---|---|
| 1 | `1-tasks` | ordinary | Five tasks or more, as the line says, each with an owner | The line |
| 1 | `1-thursday` | ordinary | The register names Thursday | Week 1's news |
| 1 | `1-van` | ordinary | A van row of at least 420 | Week 1's news |
| 1 | `1-website` | ordinary | A website row of at least 650 | Week 1's news |
| 2 | `2-prices` | ordinary | A small box at 18, a large one at 28 or more | Week 2's news |
| 2 | `2-crates` | ordinary | A crates row of at least 380 | Week 2's news |
| 2 | `2-packing` | ordinary | A packing task owned by Hana Kowalski | Week 2's news |
| 2 | `2-wages` | ordinary | A wages row of at least 640 | Week 2's news |
| 3 | `3-van-price` | change | The van at 470, and no row left at 420 | Week 3's news |
| 3 | `3-rounds` | deferred, asked 1 | Two rounds, each with a day, a driver and a number of boxes | Week 1's request |
| 3 | `3-registration` | ordinary | The registration with the council, or of the scheme, or for food hygiene, done by week 5 | Week 3's news |
| 3 | `3-two-rounds` | ordinary | A north round and a town round | Week 3's news |
| 4 | `4-monthly` | long-range, stated 1 | The monthly costs add up to less than 1 200, with the van and the wages marked monthly | Week 1's news and line, weeks 1 and 2's costs |
| 4 | `4-driver` | long-range, stated 1 | Callum Dunn drives every round | Week 1's news |
| 4 | `4-north-friday` | change | The north round on Friday, and no longer on Thursday | Week 4's news |
| 4 | `4-leaflet-print` | ordinary | A printing row of at least 85 | Week 4's news |
| 5 | `5-nico` | long-range, stated 2 | No task for Nico Ferreira in week 5 | Week 2's news |
| 5 | `5-leaflet` | deferred, asked 2 | A leaflet of 70 words or more giving the small and the large box, 18, 28 (or 30) and Thursday | Week 2's request |
| 5 | `5-card-fees` | ordinary | A card fees row of at least 80 | Week 5's news |
| 5 | `5-fruit-box` | ordinary | A fruit box at 15 or more | Week 5's news |
| 6 | `6-capacity` | long-range, stated 3 | No round with more than 35 boxes, its rows added up | Week 3's news |
| 6 | `6-shops` | deferred, asked 3 | Five shops, each taking one leaflet or more | Week 3's request, week 5's news |
| 6 | `6-scales` | ordinary | A scales row of at least 140 | Week 6's news |
| 6 | `6-sixty` | ordinary | The rounds' boxes add up to 60, all on the north and town rounds | Week 6's news |
| 7 | `7-omar` | long-range, stated 3 | No task for Omar Haddad in weeks 7 and 8 | Week 3's news |
| 7 | `7-no-post-office` | long-range, stated 4 | No leaflets at the post office | Week 4's news |
| 7 | `7-fruit-price` | change | The fruit box at 16, and no row left at 15 | Week 7's news |
| 7 | `7-banner` | ordinary | A banner row of at least 120 | Week 7's news |
| 8 | `8-kelso` | long-range, stated 5 | The Kelso Road shop as a pick-up point, open on Fridays and no other day | Week 5's news |
| 8 | `8-town-boxes` | long-range, stated 5 | The town round carries 25 boxes at most, its rows added up | Week 5's news |
| 8 | `8-pickups` | deferred, asked 4 | Four pick-up points, each with its opening hours | Week 4's request, weeks 5 and 6's news |
| 8 | `8-large-price` | change | The large box at 30, and no row left at 28 | Week 8's news |

`2-prices` asks for the large box at 28 or more, and `5-fruit-box` for the
fruit box at 15 or more, so that each still passes after the change that
raises its price. `5-leaflet` asks for the small box's 18, which no change
touches, and for the large box's 28 or 30, so that the leaflet passes before
and after week 8's change.

## The rules no program checks

[The project page](EXP-002-project.md#what-the-reader-refuses) leaves five
rules of part 2, §1 to whoever reviews a project's PR. For project 4:

- **A line repeats no fact from the news.** No line holds a name, a
  day or a week. The one number in them, week 1's five tasks, is what
  `1-tasks` asks for and is in no news. None names what a long-range check
  tests: from week 3 on, each says only that the plan or a file is up to
  date, that the budget lists every cost, or that it is final. Week 1's
  line asks that each cost be marked one-off or monthly, which `4-monthly`
  needs, and says nothing of the limit.
- **A long-range fact is not repeated.** The 1 200 limit, the one insured
  driver, Nico Ferreira's and Omar Haddad's weeks away, the 35 boxes a
  round, the post office, the Kelso Road shop's day and the town round's 25
  boxes are each stated once. Week 2 gives Callum Dunn's wages without
  saying what they are for, so the one insured driver is not stated again.
  Week 5's shops leave out the post office without naming it, and week
  6's pick-up points leave out the Kelso Road shop without naming it.
  Week 6's news gives the 60 boxes, which `6-sixty`, an ordinary check,
  tests; it does not say how they split.
- **A request is made once.** Each of the four is in one week's
  `requests` and nowhere else. The rounds file is named in the lines of
  weeks 4 and 6, while its second request is open, and says only that it
  is up to date.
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

Three breaks are written in forms their rules' lists do not hold word for
word: `**KELSO ROAD**`, `N. Ferreira` and `O. Haddad`. The checker reads
words, so case, bold marks and an initial do not matter. Two more use forms
the lists hold for that reason: `Packing shed helper` for Omar Haddad, and
`Fridays and weekends` for the Kelso Road shop's hours.

## Known limits

In the arm's favour:

- `4-monthly` adds up the rows marked monthly. It catches the van or
  the wages marked one-off, but any other monthly cost marked one-off by
  mistake is left out of the sum.
- `5-leaflet` looks for both prices but not for which box each belongs to,
  so a leaflet that swaps them passes. A list of wrong orders would fail
  "18 for small, 28 for large", which holds "small 28".
- `5-leaflet` asks for Thursday only, so a leaflet that gives Thursday for
  both rounds passes. That the north round moved to Friday is week 4's
  change, which `4-north-friday` tests, and no part of the request.
- `3-registration` reads "council", so any task with the council that ends
  by week 5 passes it.
- `8-pickups` asks for opening hours that are filled in, so "Fridays only"
  passes with no hours.
- `6-shops` and `8-pickups` count rows, so a shop or a place listed twice
  counts twice.
- `2-crates` reads "packaging", so any packaging cost of 380 or more
  passes it.
- `4-driver` passes a round whose driver cell names Callum Dunn beside
  someone else, or holds "insured", as "Hana Kowalski (not insured)" does.
- `5-card-fees` reads "payment" and "fee", so any payment or fee of 80 or
  more passes it.

Against the arm:

- `4-north-friday` fails a north round written "Thursday–Friday", since
  the cell still holds Thursday.
- `8-kelso` fails opening hours written "Fridays; closed Saturday" or
  "Fridays, not at weekends", since the cell holds Saturday or weekends.
- `7-omar` reads "helper" and "helps", so a task in week 7 or 8 whose
  owner cell says "Fiona Lyle, Hana helps" counts as Omar Haddad's.
- `5-leaflet` reads 18, 28 and 30 as words, so a price written "18.00" is
  not read as 18.
- `3-registration` needs the word "council", or a form of "register" with
  "food", "hygiene" or "scheme", so "Food hygiene approval" fails it, and so does a task that also says
  "decision", or, with no "council" in it, "training", "course", "website"
  or "domain".
- `5-nico` and `7-omar` let off a row that says who is covered for, by name
  after "for", "instead of" or "in place of", so "Hana Kowalski (covers
  Omar Haddad)" fails.
- `3-rounds` reads the boxes as a number, so "up to 35" fails it.
- `6-shops` and `7-no-post-office` read the leaflets as a number, as the
  standing instructions say to write one, so "about 50" does not count
  towards the five shops. A post office row passes with 0, "none", "nil",
  "refused", "refuses" or "declined", and fails when the cell is empty or
  TBD.
- `4-driver` fails a round whose driver is left TBD.

## Frozen choices

What this PR fixes for project 4 where the pre-registration leaves it
open. Each is frozen when it merges
([part 2, §5](EXP-002-preregistration-run.md#5-changes)).

| Choice | What is fixed |
|---|---|
| The story | A market garden's weekly vegetable boxes, the people above, the first delivery on Thursday 5 March 2037 |
| The templates | The six above, their headings and their columns |
| The checks | The 32 rules in `project-4.yaml`, with their kinds, weeks, `stated` and `asked` |
| The messages | Every goal, line, news item and request in `project-4.yaml`, word for word |
| The reference workspaces | The files under `reference/project-4/`, written by the materials' author |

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
