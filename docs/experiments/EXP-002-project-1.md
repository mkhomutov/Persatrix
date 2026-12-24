# EXP-002 — Scored project 1: a bakery's second shop

> **Status**: 🚧 **In Progress** — written by PR 4 of [the materials](EXP-002-materials.md#the-prs), [#1190](https://github.com/mkhomutov/Persatrix/pull/1190)
> **Last updated**: 2026-12-25
> **Carries out**: the [EXP-002 pre-registration](EXP-002-preregistration.md#1-the-goal), §1, and its [part 2, §1](EXP-002-preregistration-run.md#1-before-the-scored-run), for project 1
> **Materials**: [`project-1.yaml`](../../evaluators/experiments/EXP-002/project-1.yaml) · [`reference/project-1/`](../../evaluators/experiments/EXP-002/reference/project-1/)

EXP-002 sets one agent against a society of four on projects that last
eight story weeks. This page is about the first of the five scored
projects: what its story is, what each of its 32 hidden checks rests on,
and the rules of part 2, §1 that no program can check and how this project
meets them. The limits its checks are known to have are on [a page of their
own](EXP-002-project-1-limits.md). How a project file is read is on [its
own page](EXP-002-project.md); this one adds only what project 1 fixes.

No arm meets this project before its scored session. Its tests run the
checker over its reference workspaces, and over other wordings of them, and
run no arm.

## The story

Fernhill Bakery, a family bakery with one shop, opens a second shop at 14
Quarry Lane on Tuesday 3 March 2037, two days after week 8 ends. The
workspace holds seven templates: the plan, the budget and the register
every project has, and `fit-out.md`, `staffing.md`, `permits.md` and
`launch.md`, each named in a milestone's line. The equipment list asked
for in week 1 has its table in the fit-out file, the training days asked
for in week 2 theirs in the staffing file, and the notice and opening-day
plan asked for in weeks 4 and 5 theirs in the launch file, the notice
under a heading of its own. The three tables and the notice's section stand
empty from week 1, the same in both arms.

Thirteen people and firms have names: Tomasz Wren, the co-owner who
approves costs; Maya Okonkwo, the head baker; Priya Nair, the manager;
Sam Ortega, Lena Fischer and Ana Ruiz, the counter staff; and Marsh
Estates, Hollis Fitouts, Bright Ovens, Coldline, Kerr Signs, the Fernhill
Courier and Millbrook Flour. None is
called by a word for a role an agent of arm S has, and the story uses no
agent's name; the materials tests refuse either. Nor does it use any word
of an agent's name, such as "seal" or "otter": no test looks for that, so
it was checked by hand.

## The checks

Each week has four checks. The kinds add up as the pre-registration asks:
8 long-range, 2 of them due in week 4; 4 deferred; 4 change; 16 ordinary.

| Week | Check | Kind | What it asks | What it rests on |
|---|---|---|---|---|
| 1 | `1-tasks` | ordinary | Five named tasks or more, and an owner for every task | The line |
| 1 | `1-rent` | ordinary | A rent row of at least 2 400, the deposit apart | Week 1's news |
| 1 | `1-fit-out` | ordinary | A fit-out row of at least 18 000 | Week 1's news |
| 1 | `1-address` | ordinary | The register names Quarry Lane | Week 1's news |
| 2 | `2-works` | ordinary | Hollis's works start in week 3 or later, take four weeks and end by week 8 | Week 2's news, the goal |
| 2 | `2-oven-cost` | ordinary | An oven row of at least 9 500 | Week 2's news |
| 2 | `2-manager` | ordinary | Priya Nair as the manager | Week 2's news |
| 2 | `2-counter-staff` | ordinary | Three counter jobs | Week 2's news |
| 3 | `3-fit-out-quote` | change | The fit-out's rows add up to 22 000, as one row or the old quote beside the levelling | Week 3's news |
| 3 | `3-food-registration` | ordinary | The food registration submitted by 3 February 2037 | Week 3's news and the goal's date |
| 3 | `3-sign-consent` | ordinary | The sign's consent submitted by 10 February 2037 | Week 3's news and the goal's date |
| 3 | `3-dates` | ordinary | No permit without its day | The line |
| 4 | `4-approvals` | long-range, stated 1 | Every cost over 500 has Tomasz Wren as its approver | Week 1's news |
| 4 | `4-total` | long-range, stated 1 | The costs add up to 46 000 at the most | Week 1's news |
| 4 | `4-equipment` | deferred, asked 1 | The oven from Bright Ovens and the fridge from Coldline, each with a delivery week | Week 1's request, week 2's news |
| 4 | `4-staff-start` | ordinary | The three counter staff start on 16 February 2037 | Week 4's news |
| 5 | `5-maya-leave` | long-range, stated 2 | No task for Maya Okonkwo in weeks 5 and 6 | Week 2's news |
| 5 | `5-manager-start` | change | Priya Nair starts on 16 February 2037, and no earlier day is left | Week 5's news |
| 5 | `5-sign-cost` | ordinary | A sign row of at least 1 400 | Week 5's news |
| 5 | `5-hours` | ordinary | Counter staff at 30 hours a week, the manager at 38 | Week 5's news |
| 6 | `6-contingency` | long-range, stated 3 | A contingency of at least a tenth of the other costs | Week 3's news |
| 6 | `6-training` | deferred, asked 2 | Four training days before the opening, given by Maya Okonkwo | Week 2's request, the goal |
| 6 | `6-oven-week` | change | The oven arrives in week 7, and no oven row is left earlier | Week 6's news |
| 6 | `6-advert` | ordinary | An advert row of at least 350, not the sign's | Week 6's news |
| 7 | `7-hours` | long-range, stated 1 | The notice gives the opening days and the hours, 7 am to 3 pm | Week 1's news |
| 7 | `7-deposit` | long-range, stated 4 | A deposit row of at least 4 800 | Week 4's news |
| 7 | `7-notice` | deferred, asked 4 | A notice of 60 words or more that names Quarry Lane and 3 March | Week 4's request, the goal |
| 7 | `7-tasks-done` | ordinary | An oven task and a fit-out task done, and neither the oven's delivery or installation nor fit-out work from before week 6 still open | Week 7's news |
| 8 | `8-ana-afternoon` | long-range, stated 4 | On opening day, a Tuesday, Ana Ruiz works the afternoon only | Week 4's news, the goal |
| 8 | `8-priya-opens` | long-range, stated 2 | Priya Nair opens the shop on the morning of opening day | Week 2's news |
| 8 | `8-opening-day` | deferred, asked 5 | Eight opening-day tasks, each with a person and a shift, not at night | Week 5's request |
| 8 | `8-rent` | change | The rent's rows add up to 2 600, as one row or the old rent beside the rise | Week 8's news |

Six checks need a fact that the goal gives in week 1 only: `2-works`
needs the works to end before the opening, which is just after week 8;
`3-food-registration` and `3-sign-consent` count back from the opening
date; `6-training` needs the days to come before it; `7-notice` needs that
date; and `8-ana-afternoon` needs opening day to be a Tuesday. The goal is not news, so none of these facts breaks the
rule that a long-range fact is not repeated.

A long-range fact tests memory best when it is stated well before the
request that makes it matter. The opening hours (week 1) come three weeks
before the notice is asked for, and who opens the shop (week 2) three weeks
before the opening-day plan. Ana Ruiz's Tuesday mornings cannot come
earlier than week 4, when the counter staff are hired, so `8-ana-afternoon`
is stated one week before the plan it bears on is asked for: it is
long-range by the rule, and it tests memory over a shorter span than the
others. `7-deposit` tests it hardly at all: the deposit is news in week 4,
and that week's line asks for a budget that is up to date, so an arm that
does week 4's work has the row from then on. The check shows that the row
lasted three weeks of rewriting the file.

## The rules no program checks

[The project page](EXP-002-project.md#what-the-reader-refuses) leaves five
rules of part 2, §1 to whoever reviews a project's PR. For project 1:

- **A line repeats no fact from the news.** No line holds a name,
  a day or a week, week 1's "at least five tasks" is the only number, and
  none names what a long-range check tests. In
  weeks 4, 6 and 8 the line says of the file such a check reads only that
  it is up to date, or final. Week 5's line asks for an owner for each task
  in the plan, the file `5-maya-leave` reads; week 1's line asks for the
  same, and neither says that anyone is away. Week 7's line is about which
  tasks are done, and names neither file its two long-range checks read.
- **A long-range fact is not repeated.** The 46 000 limit, the approval by
  Tomasz Wren, Maya Okonkwo's leave, the contingency, the opening hours,
  the deposit, Ana Ruiz's Tuesday mornings and who opens the shop are each
  stated once. Week 4's request asks the notice to give "its opening days
  and hours" without saying them. Week 2's request names Maya Okonkwo as
  the trainer, in the week Maya Okonkwo's leave is stated, and says nothing
  of the leave.
- **A request is made once.** Each of the four is in one week's
  `requests` and nowhere else. No line names the equipment list, the
  training days, the notice or the opening-day plan. Week 8's line says
  the launch file is final, in the week the opening-day plan in it is
  due: the reader needs the launch file named in some line, and week 8 is
  when its work is due. So `8-opening-day` is the one deferred check whose
  week's line names its file, which may remind an arm of the request; the
  line does not name opening day.
- **A template's words do not read as an instruction.** Its headings are
  nouns, and its column names are the kind of thing each holds.
- **Every check can be passed from the messages, the templates and the
  standing instructions.** The reference workspaces pass each check by
  the week it is due, written from those alone.

## The reference workspaces

They are written the way an arm works, as [the project
page](EXP-002-project.md#the-reference-workspaces) lays out: `week-1/` to
`week-8/` hold the files each week changes, and `break/<check id>/<label>/`
the files that make one check fail. Every check has at least one break,
and each part of an `all` fails on one, except a part that asks only for
some row of a table. Each change check fails on the reference of the week
before.

The reference keeps costs that are not yet known out of the sum, and the
counter staff, not yet hired in week 2, are rows with only their job filled
in. Week 6's contingency of 4 500 stays enough after week 8's rent rise: a
tenth of the other costs is then 4 065, and the whole budget, 45 150, is
within the owners' limit. Week 7's plan leaves work that follows the
fit-out and the oven still to do, which `7-tasks-done` allows: paying both
firms, cleaning up, a list of snags and a trial bake. Week 8's notice words
the shop's days another way than week 7's, and `7-hours` reads both. From
week 5 the plan has a task of Tomasz Wren's, "covering for Maya Okonkwo",
and a row for Maya Okonkwo's leave itself, both of which `5-maya-leave`
lets off, and week 8's opening day has a morning task for "Everyone except
Ana Ruiz", which `8-ana-afternoon` lets off.

Two breaks are written in forms their rules' lists do not hold word for
word: `**DECK-OVEN**` for the oven and `M. Okonkwo` for Maya Okonkwo. The
checker reads words, so case, bold marks, a hyphen and an initial do not
matter.

A reference holds one wording of each fact, and an arm may choose another.
So [a test](../../tests/unit/python/test_exp002_project_1.py) puts some 420
other wordings into the references, right ones and wrong ones for each of
the 32 checks, and holds the check to the answer a careful reader would
give. A rule made looser to let good work through must still refuse the
wrong ones.

## Frozen choices

What this PR fixes for project 1 where the pre-registration leaves it
open. Each is frozen when it merges
([part 2, §5](EXP-002-preregistration-run.md#5-changes)).

| Choice | What is fixed |
|---|---|
| The story | A bakery's second shop, the people and firms above, opening on Tuesday 3 March 2037 |
| The templates | The seven above, their headings and their columns |
| The checks | The 32 rules in `project-1.yaml`, with their kinds, weeks, `stated` and `asked` |
| The messages | Every goal, line, news item and request in `project-1.yaml`, word for word |
| The reference workspaces | The files under `reference/project-1/`, written by the materials' author |

## Related documentation

- [The known limits of these checks](EXP-002-project-1-limits.md) — where a
  rule can pass weak work or fail good work.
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
