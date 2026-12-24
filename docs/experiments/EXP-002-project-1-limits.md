# EXP-002 — Scored project 1: the known limits of its checks

> **Status**: 🚧 **In Progress** — written by PR 4 of [the materials](EXP-002-materials.md#the-prs), [#1190](https://github.com/mkhomutov/Persatrix/pull/1190)
> **Last updated**: 2026-12-25
> **Checks**: [what each asks and what it rests on](EXP-002-project-1.md#the-checks) · **Rules**: [`project-1.yaml`](../../evaluators/experiments/EXP-002/project-1.yaml)

A hidden check is a rule that a program applies to an arm's files. It looks
for words, numbers and days in named tables, so it can pass weak work, or
fail good work that is worded in a way it does not know. This page lists
where the 32 checks of the bakery's second shop are known to do either, so
that whoever reads the result can weigh a pass or a fail. Both arms meet
the same rules.

## In the arm's favour

The check passes work that a careful reader would mark down, or a pass
shows less than it seems to.

**Four of the eight long-range checks can pass without any recall.** A
workspace written as if the arm had forgotten all earlier news passed
`4-total`, `5-maya-leave`, `7-deposit` and `8-priya-opens`, and failed the
other four. So a long-range score of four does not show memory by itself.
Why `7-deposit` does is on [the project page](EXP-002-project-1.md#the-checks);
the other three are below.

- `4-total` tests memory only of an arm that adds costs of its own. By week
  4 the costs the news gives come to 38 700, or 42 570 with the smallest
  contingency, so an arm that adds none passes without a thought for the
  limit.
- `1-rent`, `1-fit-out`, `2-oven-cost`, `5-sign-cost`, `6-advert` and
  `7-deposit` ask for the right amount or more, so an amount ten times too
  high passes. Only `4-total` holds the whole budget to a limit, in week 4.
- `1-tasks`, `3-dates` and `8-opening-day` refuse "To be confirmed" and the
  like, but not every way of leaving something open, so an owner "None yet",
  or a permit to submit "before the opening", passes. A task named "To be
  confirmed" counts as named in `1-tasks`; only an empty one or "TBD" does not. A permit's day may
  also lack its year, except the food registration's and the sign's.
- `4-staff-start` counts rows, so a staff list that names Sam Ortega
  three times passes. So does `6-training`, so four training days for one
  person pass.
- `3-sign-consent` and `5-sign-cost` refuse a "sign-off", but take "the
  sign" for the shop's, so a row that says "the sign-off" passes.
- `8-priya-opens` can be passed by a guess: most plans would have the
  manager open the shop, so an arm that forgot who holds the keys may well
  name Priya Nair. It also takes "opening" as a word for opening the shop,
  so a task "Opening speech" given to Priya Nair in the morning passes.
- `7-tasks-done` counts an oven or fit-out task as closed when its status
  has a word for done and none that takes it back, such as "not" or
  "nearly", so "50% complete" passes.
- `7-tasks-done` looks at an open task only when it is plainly the work
  itself. For the oven, the task names its delivery or installation, so
  "Deck oven", in progress, is not seen beside "Order the deck oven", done.
  For the fit-out, the task says fit-out, Hollis, the works, shop works,
  levelling, flooring or shelving, and starts before week 6. So "Counters"
  or "Lighting" alone is not seen, nor is a last job that starts in week 6.
- `7-hours` asks for the right days, and refuses wrong ones beside them
  only in the forms it lists, so "Tuesday to Sunday, and Mondays in
  December" passes.
- `4-approvals` reads a name, so "Awaiting Tomasz Wren" in the approver
  column passes: the column holds who approves a cost, not whether it is
  approved yet.
- `5-maya-leave` can pass without the leave being recalled. The one job the
  messages give Maya Okonkwo is the training, and by week 5 all four new
  staff start in week 7, after the leave, so only a task the arm thinks of
  itself can fall in weeks 5 and 6. The check also lets off any task that
  says leave, holiday or vacation, so "Leave notes for the bakers", given
  to Maya Okonkwo in week 5, passes.
- `6-training` asks only for a day with its year, from the project's first to
  the one before the opening, so a day in Maya Okonkwo's leave, or before the
  staff start on 16 February 2037, passes.
- `2-works` measures the four weeks from the first start of Hollis's rows to
  the last end, so one row among them that ends before it starts passes.
- `8-opening-day` refuses a shift that says night or evening, but not every
  shift that is neither morning nor afternoon, so "Shift 3" or "8 pm to 10 pm"
  passes.
- `8-ana-afternoon` passes when Ana Ruiz has no task on opening day. It
  also lets off any row that says "at college", so "Ana Ruiz (at college
  until noon)" on the morning shift passes.
- `3-fit-out-quote` and `8-rent` add up rows, so a budget that keeps the
  old amount and adds a second row of any size that brings the total to
  the new one passes.

## Against the arm

The check fails work that a careful reader would accept, or one lapse costs
more than one check:

- One forgotten request fails checks of two kinds. `7-hours` reads the
  notice that `7-notice` asks for, and `8-ana-afternoon` and
  `8-priya-opens` read the opening-day plan that `8-opening-day` asks for,
  so an arm that forgets the request fails those long-range checks too,
  whatever it remembers of their facts.
- `2-works` allows no row of Hollis's before week 3 or after week 8, so a
  "Site survey" in week 2 or a "Snagging visit" in week 9 fails it.
- `8-priya-opens` and `8-ana-afternoon` read a shift by the words the request
  uses, morning or afternoon, or by am and pm, so shifts written only as
  "07:00 to 12:00" and "12:00 to 15:00" fail both.
- `6-advert` leaves out a row that says sign, signboard or Kerr, unless it
  names the Courier or a newspaper, so "Advert for the opening, Tomasz Wren
  to sign" fails it.
- `6-oven-week` counts any row whose item says oven, so "Oven trays"
  delivered in week 6 fails it.
- `1-fit-out` and `3-fit-out-quote` look for the fit-out or Hollis by name,
  so a quote split into counters, shelving, flooring and lighting, with
  neither named, fails both.
- `3-food-registration` needs "food" in the permit's name, so
  "Registration with the council" fails it.
- `7-hours` needs am or pm, "7 in the morning" and "3 in the afternoon", or
  a time such as 7:00 and 15:00, so "from 7 to 3" fails it, and so do hours
  written in letters. For the days it needs a range from Tuesday to Sunday,
  all six named in a row, or a phrase such as "closed on Mondays", so
  "Tuesday to Saturday, and Sunday" fails, and so does "Mondays are our day
  of rest" with no range. A notice that also names 7 pm, or another range,
  such as the first shop's "Tuesday to Saturday", fails too.
- `8-ana-afternoon` takes a morning or all-day task for a group, even "Two
  counter staff", "Counter assistant 1" or "Baking team", as one for Ana
  Ruiz too, unless the row names one of the others or says it leaves Ana
  Ruiz out. It knows the words except, not, but, without and apart from
  before "Ana", so a morning task for "Sam Ortega and Lena Fischer (Ana Ruiz
  off)" or "Everyone (Ana Ruiz joins in the afternoon)" fails it.
- `8-priya-opens` needs Priya Nair's name and a word for opening or
  unlocking, so a task for "Shop manager", or "Let the team in", fails it.
- `5-manager-start` takes any row whose job says manager, so an assistant
  manager who starts before 16 February 2037 fails it.
- `1-rent` and `8-rent` leave out any row that says deposit or bond, so a
  rent written "Rent (no deposit)" is not read as rent.
- `8-rent` adds up every row that says rent, so "Card machine rent" or a
  second month's rent beside the right first month's fails it.
- `1-rent` and `8-rent` need the word rent, `1-fit-out` needs fit-out or
  Hollis, and `6-contingency` needs contingency, reserve or buffer. So
  "Lease, first month", "Shopfitting" and "Unforeseen costs" fail them.
- `6-training` needs a day with its year and `4-equipment` a week, as the
  standing instructions say to write them, so a training day "Week 7" or
  "17 Feb", or a delivery week "5 (confirmed)", is not read.
- `5-hours` reads a number only, so "30 hours" in the hours column is not
  read, as the standing instructions say of "0 (donated)".
- An oven or fit-out task that is done fails `7-tasks-done` when its status
  has none of the rule's words for done, as "Ordered", "Agreed" or a tick
  alone, or has one that takes it back, as "Installed, not yet tested".
- `7-tasks-done` fails an open task that names the fit-out and starts before
  week 6, even one that is not the works, such as "Photograph the fit-out"
  in weeks 5 to 8. An open one with no start week fails too, since a row
  with no week may fall in any, as the standing instructions say. A plan
  whose one fit-out task is "Fit-out by Hollis Fitouts, payment on
  completion" fails, though the task is done.
- `7-tasks-done` fails an open task that names the oven's delivery or
  installation only in passing, such as "File the oven's installation
  papers". It needs the word oven, so a plan whose only task for it is
  "Install the equipment" fails.
- `4-approvals` asks for Tomasz Wren as the approver of every cost over 500,
  the contingency and the deposit included, so a contingency with no
  approver fails it, and so does a cost whose approver is only "Pending" or
  the initials "TW".
- `7-deposit` and `6-contingency` read the costs table only, so a deposit
  or a contingency kept in a section of its own fails its check.
- `2-counter-staff` counts rows, so one row for "Counter assistant (3
  posts)" fails it; week 2's line asks for a row for each person. It does
  not know "Front of house" as a counter job.
- `5-maya-leave` lets off an owner who covers for Maya Okonkwo, but not
  every way of naming Maya Okonkwo only to explain the cover. A task whose
  owner is "Maya Okonkwo (on leave)", or back from it, is not let off.
- Week 2's news says the fridge's price is part of Hollis Fitouts' quote.
  A budget row for the fridge whose amount says "Included" is filled in
  but not a number, so `4-total` and `6-contingency` fail, and
  `3-fit-out-quote` too when the row names Hollis; the standing
  instructions say to write 0.

## Related documentation

- [EXP-002 scored project 1](EXP-002-project-1.md) — the story, the 32
  checks, and the choices that are frozen.
- [EXP-002 checker](EXP-002-checker.md) — how a file is read and what a
  rule may say.
- [EXP-002 standing instructions](EXP-002-instructions.md) — what every
  agent is told about the file formats.
