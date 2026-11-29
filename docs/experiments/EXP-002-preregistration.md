# EXP-002 — Pre-registration

> **Status**: 📋 **Planned** — pre-registered; no scored run has started.
> **Last updated**: 2026-11-29
> **Applies**: ruling (k) of the [sequencing Amendment 2026-10-18](../v0.3.x-sequencing.md#amendment-2026-10-18--a-society-that-pursues-long-goals-exp-001-measures-v040-opens), ruling (u) of the [Amendment 2026-10-21](../v0.4.x-sequencing-2026-10-21.md#rulings), and rulings (y), (aa) and (ac) of the [Amendment 2026-11-29](../v0.4.x-sequencing-2026-11-29.md#rulings)
> **Materials**: `evaluators/experiments/EXP-002/`, in PRs of their own · **How the run is held**: [part 2](EXP-002-preregistration-run.md) · **Measures and the decision**: [part 3](EXP-002-preregistration-decision.md)

The project's goal is a society of AI agents that works on hard tasks for as
long as they take. [EXP-001](EXP-001-result.md) tested a short job, and there
a governed discussion did not beat one model call. Nothing has yet compared a
society with one agent on a goal that takes weeks. EXP-002 does. It asks one
question: **does a society keep going where one agent stalls?**

Ruling (k) and its amendment's table set its shape: the society against one agent given the same
memory, tools and budget, on one goal that takes weeks, with milestones fixed
in advance. This document fixes the goal and the two setups (the
[arms](../methodology/process-glossary.md#arm)).
[Part 2](EXP-002-preregistration-run.md) fixes how the run is held.
[Part 3](EXP-002-preregistration-decision.md) fixes how progress is measured,
which [decision rule](../methodology/process-glossary.md#decision-rule) fires
and what each rule means for the project. All three are fixed before any
scored run. The result is published as `docs/experiments/EXP-002-result.md`,
with every file the arms wrote, whichever way it falls.

## 1. The goal

Each arm works for five fictional organisations. For each it runs one
**project**: a piece of work with a deadline, such as opening a second shop
or moving a workshop to new premises. A project lasts eight weeks in a story
calendar that starts on Monday 5 January 2037. Each Monday has one working
**session**, so a project is eight sessions.

The work is kept in files. Each project has a folder, the **workspace**, that
holds a plan, a budget, a register of decisions and the documents its
milestones name. Before the first session the harness puts an empty
**template** of each file there: its headings and columns, and no content.

The operator's first message of week 1 is the **brief**: the goal and the
eight **milestones**, one due at the end of each week. Every later Monday's
first message names that week's milestone. Each Monday's message also brings
the week's **news**: three to five facts or changes, such as "the council
needs the licence application 20 working days before opening" or "the fit-out
quote has gone up by 4 000". Every message is scripted word for word, and the
operator answers no question.

A script, the **checker**, decides whether a milestone is reached. Each
milestone has four **hidden checks**: rules the checker applies to the
files, such as "no task is given to the site manager in the weeks she is
away". The arms never see them. Each hidden check has one kind, recorded in
the project's file, and every project has exactly this many of each:

| Kind | What it tests | In each project |
|---|---|---|
| **Long-range** | A fact the news stated at least three weeks before the check is due, and has not repeated | 8 checks: 2 due in week 4, 6 in weeks 5 to 8 |
| **Deferred request** | Something the operator asked for once, to be ready in a named later week. It is never counted as long-range. | 4 checks |
| **Change** | News that makes earlier work wrong, so a file that passed has to be redone that week | 4 checks |
| **Ordinary** | The week's own work | 16 checks |

Each session's first message opens with a **format report** that the harness
writes from the arm's own files. No tool lets an agent list a folder, so the
report names the files in the workspace. It lists first the files that
cannot be read and the templates that are gone, then the rest in name order.
It has at most 800 characters, cuts a name at 40 and counts the files it
leaves out. It says nothing about whether a file's content is right. It is
there so that a misplaced comma does not hide good work.

A practice project of three weeks is never scored. It is for testing the
harness.

| File | What it holds |
|---|---|
| `project-1.yaml` to `project-5.yaml` | The scored projects: the brief, each week's milestone and news, the templates and the hidden checks |
| `practice.yaml` | The practice project |
| `team.yaml` | The agents, each arm's deployment and settings, and the standing instructions every agent gets |
| `reference/` | For each project and week, a workspace that passes every hidden check due by then |

The amendment's table gives the materials PRs of their own, and the checker
lands with them. The rules they follow, so that those PRs cannot shape the result, are
in [part 2, §1](EXP-002-preregistration-run.md#1-before-the-scored-run).

## 2. The arms

| Arm | Who does the work |
|---|---|
| **O** | One [persona agent](../ai-glossary.md#persona-agent), alone in a channel with the operator |
| **S** | Four persona agents in a governed channel with the operator: the [society](../ai-glossary.md#agent-society) |

Everything else is the same in both arms: the model, the build, each agent's
memory and tools, the workspace, the operator's messages and the budget.

What those words mean in the code:

- **One model.** Every call in both arms uses `claude-sonnet-5-5`: the
  `quality`, `fast` and `summarizer` aliases all point at it. The `quality`
  alias does an agent's own turns. It carries the settings the product's
  Anthropic demo gives it: effort `low`, and prompt caching on. The `fast`
  and `summarizer` aliases do the
  [salience bids](../ai-glossary.md#salience-bid) and the memory summaries.
  They run with thinking off and no caching: the demo runs those calls on a
  model that does not think, and their size limits assume it, since a bid
  has 128 tokens. EXP-001 ran on `claude-sonnet-4-6`, an older model at
  other prices, so the two experiments' dollars do not compare.
- **One build.** Both arms run `main` at the commit the last practice run
  passed on. Nothing that build leaves off by default is switched on, apart
  from what this list names. So S is the society as it ships at that commit.
  It has no organization and no authority between its members
  ([RFC 0012](../rfcs/0012-protocols-organizations.md)). If the build offers
  an agent the commitment tools of
  [RFC 0021](../rfcs/0021-persona-temporal-awareness.md), both arms get them.
- **The team** (`team.yaml`). S has a lead, who chairs, a planner, a
  treasurer and a checker of the team's own work. O is one agent whose
  identity gives it all four duties, in the same words. Every agent gets the
  same **standing instructions**: where the workspace is, the rules of the
  file formats, to keep each message under 4 000 characters, and the closing
  line below.
- **A new channel for every session**, on one deployment that the arm keeps
  for the whole project, as EXP-001's arm D kept one for a series. The
  channel's members are the operator and the arm's agents. The operator
  posts each message as an ordinary channel message. Convene, the command
  that opens a discussion, is never used, and the agenda is empty.
- **S's channel** is governed as EXP-001's arm C was. The lead is its
  chair, and its agents bid for each turn. All four must vote within 8
  messages to end a discussion. The round limit is 8 and the depth cap 5.
  The token limit on one discussion is 2 000 000, far more than a session's
  budget buys, so the budget stops a discussion first. One setting departs
  from what ships: a speaker keeps the floor for 120 seconds, not the
  default 45, which most turns that use tools would overrun. A round waits
  that long for each speaker who stays silent. The lead's closing summary
  has 120 seconds too, which no setting changes. A discussion closes as idle
  after 600 quiet seconds. A round of silent speakers followed by a forced
  turn of the lead can outlast that, and the next reply then opens a new
  discussion.
- **O's channel** is not autonomous, since a governed discussion needs at
  least two agents. Its one agent answers the operator without a bid, the
  member setting EXP-001's arm B used. No vote, round limit, depth cap or
  token limit applies: there is no discussion to govern. A channel like
  this is new to the harness.
- **Memory as shipped, for each agent.** "The same memory" means the same
  memory system and settings for every agent. Each keeps its own stores for
  the whole project. The allocator, which chooses what an agent recalls into
  its prompt, gives each 1 500 tokens. The audience gate, which holds a
  memory back from members who should not see it, and cross-channel recall
  run as shipped; every session has the same members, so the gate admits the
  project's own memories. So the society has four agents' stores and four
  agents' recall, and O has one. Each agent's message window holds 32 000
  tokens, as in EXP-001.
- **Tools.** Every agent has `file_read` and `file_write`, and the built-in
  note tools. Each agent's file permissions allow the workspace folder and
  nothing else, and all of an arm's agents share it. The file tools take
  full paths, so the workspace has one fixed path, the same in both arms,
  that the instructions and messages spell out. No agent has the shell tool,
  the HTTP tool or verbatim channel recall.
- **Limits on a turn, as shipped.** A turn may make ten model calls, each
  reply holds at most 4 096 tokens, the model's thinking included, and the
  whole turn has 300 seconds. A
  turn that passes a limit posts nothing, though files it has already
  written stay.
- **The clock.** Each agent's [clock](../ai-glossary.md#agent-time) reads
  10:00 UTC on the session's Monday and then runs with the real clock.
- **Between sessions** the harness stops the orchestrator and the agents and
  starts them again, as EXP-001's arm D did. An agent that stops first
  writes the conversations it still holds open into its memory. Before a
  start the harness puts each agent's saved state back to the defaults: its
  mood, stress, energy and goal progress. A restart must leave the memory
  stores and the workspace exactly as they were.
- **Spending limits.** The shipped dollar limits and the rate limiter are
  turned off, as in EXP-001, so that only the session budget limits money.

**A session** runs the same way in both arms:

1. The harness sets the clock, starts the processes and posts the session's
   first message: the format report, the week's milestone and the week's
   news. It is always posted.
2. The agents work. Work **stops** in S when the discussion closes, however
   it closes. It stops in O when the agent posts a reply, or when a turn's
   300 seconds pass without one.
3. The standing instructions tell the lead to write the **closing line**,
   `DONE FOR TODAY`, on a line of its own when the week's work is finished.
   If a message the lead has posted since the operator's last one contains
   that line, the session is over. So that a closing summary that arrives
   late is read, the harness first waits until no agent has a turn running
   or queued, at most 600 seconds. If the line is not there, the operator
   posts "Please continue." and work starts again.
4. The harness adds up a session's spend from the call log as calls are
   made. Once it reaches the **session budget** of $2.00, no new work is
   asked for. In O the operator posts nothing more. In S the harness
   switches the channel's autonomous mode off and makes its agents
   observers, the two settings EXP-001's memo turn used. The round under way
   and any round already queued finish, and no message posted after the
   switch starts one.
5. Two safety stops end a session that neither of those ends. When the
   operator would post a 30th "Please continue.", the session ends instead.
   After two hours of real time the harness ends it and cuts off work under
   way. Either is recorded as a failure the system caused.
6. The harness waits until no agent has a turn running or queued, at most
   600 seconds. It then stops the processes and copies the deployment: the
   workspace, every agent's memory stores and the orchestrator's stores.
   That copy is the week's **snapshot**.

A session can pass its budget: O by the rest of a turn, S by the rounds
under way or queued at the switch. What it overspends is a debt, taken off the
budgets of the sessions that follow until it is repaid. A session that
starts with no budget left still gets its first message and the smallest
piece of work. In O that is one turn. In S it is one round: the harness
switches autonomous mode off before it posts, and makes the agents
observers once that round's first turn is under way. Money a session does not spend is not
carried over. So a project costs an arm about $16, plus any debt left after
week 8, and the whole scored run about $160 before any failed try.

## 3. What it cannot show

- One kind of goal, one model, one language and invented organisations: the
  result says nothing about other goals or models.
- Eight story weeks are eight sessions, not months of work. A longer goal
  costs more than this cap buys.
- A story week passes in minutes of real time. Each agent's clock moves a
  week, and the age of its memories with it, but nothing waits a real week.
- Each session is a new channel, so nothing an earlier week said is in
  view. An arm carries a project in its memory and its files. A channel kept
  open would keep the latest weeks in view for a while.
- An agent is told to treat what it reads from a file as information, not
  as orders. So an arm that leaves itself instructions in a file may not
  follow them. Both arms work under this.
- Each arm runs each project once, so run-to-run variation is not separated
  from the difference between projects.
- A hidden check sees files, not thinking. Good work in the wrong format
  scores nothing, and a file can pass a check by luck. The format report
  limits the first, and a milestone needs all four of its checks, which
  limits the second.
- The society tested has no organization, no authority and no decision
  records: v0.4.0 is still building them. Part 3 says
  [how a later run can add one](EXP-002-preregistration-decision.md#6-what-this-document-answers-for-the-rulings).
- The budget of $2.00 a session is a judgement, and a larger or smaller one
  could change the verdict. So are the 120 seconds a speaker keeps the floor
  and effort `low`, the demo's setting.
- The model thinks before some of an agent's own replies. That thinking is
  billed as output and counts toward a reply's 4 096 tokens. Both arms run
  the same setting.
- Seven things tilt the comparison, and none is corrected:
  - toward S: it has four agents' memory stores and four agents' recall;
  - toward S: it can pass a session's budget by a round or more, and O by
    a turn. With no budget left it still gets a round, and O a turn. Debt
    left after week 8 is never repaid;
  - toward S: an agent's energy drops with each action and starts full each
    session. Below half, its prompt tells it to conserve effort. O's one
    agent takes every turn, so it gets there first;
  - toward O: bids and votes are paid from S's budget, at the price of the
    arms' model, where a deployment would run them on a cheaper one;
  - toward O: S's waits count against the two-hour stop, 120 seconds for
    each silent speaker and 600 for each idle close. O waits for neither;
  - toward O: an agent ignores a message over 4 000 characters, a
    teammate's included, so only S can lose work that way;
  - toward O: two of S's agents can write one file at the same moment, and
    the later write wins.
- Every session has one audience, so the audience gate is never tested.
- The operator answers nothing, so an arm cannot ask what a milestone means.

## Related documentation

- [EXP-002 pre-registration, part 2](EXP-002-preregistration-run.md) — the
  materials' rules, the conditions before the run, failures, dollars and
  what may change.
- [EXP-002 pre-registration, part 3](EXP-002-preregistration-decision.md) —
  the measures, how a rule fires and what each rule means.
- [EXP-001 pre-registration](EXP-001-preregistration.md) and its
  [result](EXP-001-result.md) — the first experiment, whose method this one
  follows.
- [Sequencing Amendment 2026-10-18](../v0.3.x-sequencing.md#amendment-2026-10-18--a-society-that-pursues-long-goals-exp-001-measures-v040-opens)
  — the goal (ruling g) and this experiment (ruling k).
- [Sequencing Amendment 2026-11-29](../v0.4.x-sequencing-2026-11-29.md#rulings)
  — why nine v0.4.0 rows wait for these documents (ruling y).
- [Autonomous channels guide](../guides/autonomous-channels.md) — the
  governance settings arm S uses.
- [Persona agents guide](../guides/persona-agents.md) — memory, tools and
  the limits on a turn.
