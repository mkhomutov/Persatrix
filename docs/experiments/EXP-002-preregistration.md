# EXP-002 — Pre-registration

> **Status**: 📋 **Planned** — pre-registered; no scored run has started.
> **Last updated**: 2026-11-29
> **Applies**: ruling (k) of the [sequencing Amendment 2026-10-18](../v0.3.x-sequencing.md#amendment-2026-10-18--a-society-that-pursues-long-goals-exp-001-measures-v040-opens), and rulings (y), (aa) and (ac) of the [Amendment 2026-11-29](../v0.4.x-sequencing-2026-11-29.md#rulings)
> **Materials**: `evaluators/experiments/EXP-002/`, in PRs of their own · **How the run is held**: [part 2](EXP-002-preregistration-run.md) · **Measures and the decision**: [part 3](EXP-002-preregistration-decision.md)

The project's goal is a society of AI agents that works on hard tasks for as
long as they take. [EXP-001](EXP-001-result.md) tested a short job, and there
a governed discussion did not beat one model call. Nothing has yet compared a
society with one agent on a goal that takes weeks. EXP-002 does. It asks one
question: **does a society keep going where one agent stalls?**

Ruling (k) set its shape: the society against one agent given the same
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
milestones name. Before the first session the harness puts one file there,
the **brief**. It states the goal, the eight **milestones** and the format
of every file. One milestone is due at the end of each week.

Each Monday the operator posts that week's **news**: three to five facts or
changes, such as "the council needs the licence application 20 working days
before opening" or "the fit-out quote has gone up by 4 000". Every message is
scripted word for word, and the operator answers no question.

A script, the **checker**, decides whether a milestone is reached. Each
milestone has four **hidden checks**: rules the checker applies to the
files, such as "no task is given to the site manager in the weeks she is
away". The arms never see them. Three kinds of check make the weeks depend on
each other, and every project has exactly this many:

| Kind | What it tests | In each project |
|---|---|---|
| **Long-range** | A fact the news stated at least three weeks before the check is due, and has not repeated | 8 checks |
| **Deferred request** | Something the operator asked for once, to be ready in a named later week | 4 checks |
| **Change** | News that makes earlier work wrong, so a file that passed has to be redone that week | 4 checks |

The other 16 checks test the week's own work.

Every operator message opens with a **format report** that the harness
writes from the arm's own files. No tool lets an agent list a folder, so the
report lists the files in the workspace. It says which of them cannot be
read, and which files the brief asks for are missing. It says nothing about
whether their content is right. It is there so that a misplaced comma does
not hide good work.

A practice project of three weeks is never scored. It is for testing the
harness.

| File | What it holds |
|---|---|
| `project-1.yaml` to `project-5.yaml` | The scored projects: the brief, each week's news, the milestones and their hidden checks |
| `practice.yaml` | The practice project |
| `team.yaml` | The agents, each arm's deployment and settings, every instruction the harness adds |
| `reference/` | For each project and week, a workspace that passes every check due by then |

**Rules the materials follow.** Ruling (k) gives the materials PRs of their
own. They freeze when they merge, and the checker lands with them. So that
those PRs cannot shape the result:

- every hidden check can be passed from the brief and the news posted by its
  due week, and needs nothing else;
- each check belongs to one milestone and has one rule and one due week,
  fixed when the materials merge;
- a brief has at most 1 500 words, and an operator message at most 4 000
  characters with its format report, the most an agent accepts;
- no file the brief asks for needs more than 6 000 characters, since an
  agent writes a file whole and one reply holds 4 096 tokens;
- the reference workspaces are written by the materials' author, never by
  running an arm.

## 2. The arms

| Arm | Who does the work |
|---|---|
| **O** | One [persona agent](../ai-glossary.md#persona-agent), alone in a channel with the operator |
| **S** | Four persona agents in a governed channel with the operator: the [society](../ai-glossary.md#agent-society) |

Everything else is the same in both arms: the model, the build, each agent's
memory and tools, the workspace, the operator's messages and the budget.

What those words mean in the code:

- **One model.** Every call in both arms uses `claude-sonnet-4-6`, as in
  EXP-001, [salience bids](../ai-glossary.md#salience-bid) and memory
  summaries included: the `quality`, `fast` and `summarizer` aliases all
  point at it.
- **One build.** Both arms run `main` at the commit the last practice run
  passed on. Nothing that build leaves off by default is switched on, apart
  from what this list names. So S is the society as it ships at that commit.
  It has no organization and no authority between its members
  ([RFC 0012](../rfcs/0012-protocols-organizations.md)). If the build offers
  an agent the commitment tools of
  [RFC 0021](../rfcs/0021-persona-temporal-awareness.md), both arms get them.
- **The team** (`team.yaml`). S has a lead, who chairs, a planner, a
  treasurer and a checker of the team's own work. O is one agent whose
  identity gives it all four duties, in the same words.
- **A new channel for every session**, on one deployment that the arm keeps
  for the whole project, as EXP-001's arm D kept one for a series. The
  channel's members are the operator and the arm's agents. The operator
  posts each message as an ordinary channel message; convene is never used,
  and the agenda is empty.
- **S's channel** is governed as EXP-001's arm C was. The lead is its
  chair, and its agents bid for each turn. All four must vote within 8
  messages to end a discussion. The round limit is 8 and the depth cap 5. The token
  limit on one discussion is 2 000 000, so the cost bound never closes one:
  the session budget limits money instead. One setting departs from what
  ships: a speaker keeps the floor for 300 seconds, the limit on a turn, in
  place of the default 45, which a turn that uses tools would overrun.
- **O's channel** is not autonomous, since a governed discussion needs at
  least two agents. Its one agent answers every operator message without a
  bid, the setting EXP-001's arm B used. No vote, round limit, depth cap or
  token limit applies: there is no discussion to govern.
- **Memory as shipped, for each agent.** "The same memory" means the same
  memory system and settings for every agent. Each keeps its own stores for
  the whole project and reads them through the 1 500-token allocator. The
  audience gate and cross-channel recall run as shipped; every session has
  the same members, so the gate admits the project's own memories. So the
  society has four agents' stores and four agents' recall, and O has one.
  Each agent's message window holds 32 000 tokens, as in EXP-001.
- **Tools.** Every agent has `file_read` and `file_write`, and the built-in
  note tools. Each agent's file permissions allow the workspace folder and
  nothing else, and all of an arm's agents share it. No agent has the shell
  tool, the HTTP tool or verbatim channel recall.
- **Limits on a turn, as shipped.** A turn may make ten model calls, each
  reply holds at most 4 096 tokens, and the whole turn has 300 seconds. A
  turn that passes a limit posts nothing, though files it has already
  written stay.
- **The clock.** Each agent's [clock](../ai-glossary.md#agent-time) reads
  10:00 UTC on the session's Monday and then runs with the real clock.
- **Between sessions** the harness stops the agents and starts them again,
  as EXP-001's arm D did. An agent that stops first writes the conversations
  it still holds open into its memory. Before a start the harness puts each
  agent's saved state back to the defaults: its mood, stress, energy and
  goal progress. A restart must leave the memory stores and the workspace
  exactly as they were.
- **Spending limits.** The shipped dollar limits and the rate limiter are
  turned off, as in EXP-001. Left on, the limits would stop a project
  part-way: $5 an agent, and one shared $10 for all persona agents
  ([ISSUE-0157](../issues/ISSUE-0157-persona-calls-share-one-workflow-budget.md)).
  The session budget below takes their place.

**A session** runs the same way in both arms:

1. The harness sets the clock, starts the agents and posts the operator's
   message: the format report, then the week's news. In week 1 the news
   starts by naming the brief.
2. The agents work. Work **stops** in S when the discussion closes, however
   it closes. It stops in O when the agent's turn ends: it posts a reply, or
   the turn passes one of its limits.
3. The brief tells the lead to end a message with the line `DONE FOR TODAY`
   when the week's work is finished. If any message the lead has posted
   since the operator's last one ends with that line, the session is over.
   If not, the operator posts "Please continue." and work starts again.
4. The session also ends once its spend reaches the **session budget** of
   $2.00.
5. Two safety stops end a session that neither of those ends: the
   operator's 30th "Please continue.", and two hours of real time. Either is
   recorded as a failure the system caused.
6. The harness stops the agents and copies the deployment: the workspace,
   every agent's memory stores and the orchestrator's stores. That copy is
   the week's **snapshot**.

The harness reads a session's spend from the call log before each operator
message. It does not cut off work under way, so a session can pass its
budget: S by the rest of a discussion, O by the rest of a turn. What a
session overspends is taken off the next session's budget. Money a session
does not spend is not carried over. So a project costs an arm about $16 at
most, and the whole scored run about $160 before any failed try.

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
- Each arm runs each project once, so run-to-run variation is not separated
  from the difference between projects.
- A check sees files, not thinking. Good work in the wrong format scores
  nothing, and a file can pass a check by luck. The format report limits the
  first, and a milestone needs all four of its checks, which limits the
  second.
- The society tested has no organization, no authority and no decision
  records: v0.4.0 is still building them. Part 3 says
  [how a later run can add one](EXP-002-preregistration-decision.md#6-what-this-document-answers-for-the-rulings).
- The budget of $2.00 a session is a judgement, and a larger or smaller one
  could change the verdict.
- Three things tilt the comparison, and none is corrected:
  - toward S: it has four agents' memory stores and four agents' recall;
  - toward S: its work comes in whole discussions and O's in single turns,
    so S can pass a session's budget by more before the next session pays
    it back;
  - toward O: bids and votes are paid from S's budget, at the price of the
    arms' model, where a deployment would run them on a cheaper one.
- S's speakers keep the floor for 300 seconds, not the 45 that ships.
- An agent's energy drops with each message it posts and starts full each
  session. Below half, its prompt tells it to conserve effort. Part 3
  reports each agent's energy at the end of each session.
- Every session has one audience, so the audience gate is never tested.
- The operator answers nothing, so an arm cannot ask what a milestone means.

## Related documentation

- [EXP-002 pre-registration, part 2](EXP-002-preregistration-run.md) — the
  checks before the run, failures, dollars and what may change.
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
