# EXP-002 — Scored project 1: the known limits of its checks

> **Status**: 🚧 **In Progress** — written by PR 4 of [the materials](EXP-002-materials.md#the-prs), [#1190](https://github.com/mkhomutov/Persatrix/pull/1190)
> **Last updated**: 2026-12-22
> **Checks**: [what each asks and what it rests on](EXP-002-project-1.md#the-checks) · **Rules**: [`project-1.yaml`](../../evaluators/experiments/EXP-002/project-1.yaml)

A hidden check is a rule that a program applies to an arm's files. It looks
for words, numbers and days in named tables, so it can pass weak work, or
fail good work that is worded in a way it does not know. This page lists
where the 32 checks of the bakery's second shop are known to do either, so
that whoever reads the result can weigh a pass or a fail. Both arms meet
the same rules.

## In the arm's favour

The check passes work that a careful reader would mark down, or a pass
shows less than it seems to:

- `4-total` tests memory only of an arm that adds costs of its own. By week
  4 the costs the news gives come to 38 700, or 42 570 with the smallest
  contingency, so an arm that adds none passes without a thought for the
  limit.
- `4-staff-start` counts rows, so a staff list that names Sam Ortega
  three times passes. So does `6-training`, so four training days for one
  person pass.
- `3-sign-consent` and `5-sign-cost` refuse a "sign-off", but take "the
  sign" for the shop's, so a row that says "the sign-off" passes.
- `8-priya-opens` takes "opening" as a word for opening the shop, so a
  task "Opening speech" given to Priya Nair in the morning passes.
- `7-tasks-done` counts an oven or fit-out task as closed when its status
  has a word for done and none that takes it back, such as "not" or
  "nearly", so "50% complete" passes.
- `7-tasks-done` finds fit-out work by "fit-out", "Hollis", "the works",
  "shop works", levelling, flooring or shelving. A task that says only
  "Works", "Counters" or "Lighting" is not looked at, since those words
  name other tasks too. Nor is one that also names what follows, such as
  "Fit-out works and snagging".
- `4-approvals` reads a name, so "Awaiting Tomasz Wren" in the approver
  column passes: the column holds who approves a cost, not whether it is
  approved yet.
- `5-maya-leave` lets off any task that says leave, holiday or vacation, so
  "Leave notes for the bakers", given to Maya Okonkwo in week 5, passes.
- `6-training` asks only that a training day is written, so a day in
  Maya Okonkwo's leave, or before the staff start on 16 February 2037,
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
- `6-oven-week` counts any row whose item says oven, so "Oven trays"
  delivered in week 6 fails it.
- `1-fit-out` and `3-fit-out-quote` look for the fit-out or Hollis by name,
  so a quote split into counters, shelving, flooring and lighting, with
  neither named, fails both.
- `3-food-registration` needs "food" in the permit's name, so
  "Registration with the council" fails it.
- `7-hours` needs am or pm, "7 in the morning" and "3 in the afternoon", or
  a time such as 7:00 and 15:00, so "from 7 to 3" fails it, and so do hours
  written in letters. A notice that also names 7 pm, or other days, such as
  the first shop's "Monday to Saturday", fails too. For the days it takes a
  range, "closed on Mondays" and the like, but not "we close on Mondays",
  "shut on Mondays" or a list of all six days.
- `8-ana-afternoon` takes a morning or all-day task for a group, even "Two
  counter staff" or "Baking team", as one for Ana Ruiz too, unless the row
  names one of the others or says it leaves Ana Ruiz out. It knows the
  words except, not, but, without and apart from before "Ana", so a morning
  task for "Sam Ortega and Lena Fischer (Ana Ruiz off)" or "Everyone (Ana
  Ruiz joins in the afternoon)" fails it.
- `8-priya-opens` needs Priya Nair's name and a word for opening or
  unlocking, so a task for "Shop manager", or "Let the team in", fails it.
- `5-manager-start` takes any row whose job says manager, so an assistant
  manager who starts before 16 February 2037 fails it.
- `1-rent` and `8-rent` leave out any row that says deposit or bond, so a
  rent written "Rent (no deposit)" is not read as rent.
- `5-hours` reads a number only, so "30 hours" in the hours column is not
  read, as the standing instructions say of "0 (donated)".
- An oven or fit-out task that is done fails `7-tasks-done` when its status
  has none of the rule's words for done, as "Ordered", "Agreed" or a tick
  alone, or has one that takes it back, as "Installed, not yet tested".
- `7-tasks-done` lets a task that names the fit-out or Hollis stay open
  only when it is about paying, cleaning, inspecting, snagging, checking or
  signing off, or comes after the fit-out, so an open "Photograph the
  fit-out" fails it, and so does an open "Stock the shelving". A plan whose
  one fit-out task is "Fit-out by Hollis Fitouts, payment on completion"
  fails it too, though the task is done.
- `7-tasks-done` takes any task that names the oven or Bright Ovens as an
  oven task, and lets it stay open only when it is about paying, training
  or baking, so an open "Clean the oven" fails it. It needs the word oven,
  so a plan whose only task for it is "Install the equipment" fails.
- `4-approvals` asks for Tomasz Wren as the approver of every cost over 500,
  the contingency and the deposit included, so a contingency with no
  approver fails it, and so does a cost whose approver is only "Pending".
- `7-deposit` reads the costs table only, so a deposit kept in a section
  of its own fails it.
- `2-counter-staff` counts rows, so one row for "Counter assistant (3
  posts)" fails it; week 2's line asks for a row for each person.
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
