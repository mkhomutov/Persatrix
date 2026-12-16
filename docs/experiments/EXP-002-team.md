# EXP-002 — The team and the arms' settings

> **Status**: 🚧 **In Progress** — written by PR 3 of [the materials](EXP-002-materials.md#the-prs), [#1188](https://github.com/mkhomutov/Persatrix/pull/1188)
> **Last updated**: 2026-12-16
> **Carries out**: the [EXP-002 pre-registration](EXP-002-preregistration.md#2-the-arms), §2
> **Code**: [`team.py`](../../evaluators/exp002/team.py), [`settings.py`](../../evaluators/exp002/settings.py) · **Materials**: [`team.yaml`](../../evaluators/experiments/EXP-002/team.yaml)

EXP-002 sets one agent, arm O, against a society of four, arm S, on the same
projects. For the comparison to be fair, the two must differ only in how the
work is shared out. This page says who works in each arm, what each agent is
told, where each setting of the pre-registration is written, and what was
chosen where the pre-registration leaves a choice open.

## Who works in each arm

| Arm | Agent | Duties | In the channel |
|---|---|---|---|
| **O** | Ripple Pika | Lead, planner, treasurer and checker | Answers every message, without a bid |
| **S** | Flux Seal | Lead | Chair |
| **S** | Lunar Yak | Planner | Participant |
| **S** | Neon Weasel | Treasurer | Participant |
| **S** | Plasma Otter | Checker | Participant |

The names came from the repository's nickname generator, five at once:

```bash
make generate-persona-nickname COUNT=5 SEED=2027
```

They were then given out by alphabet, in the order the pre-registration
names the duties, with the last for arm O. The order matters. All members of
a new channel join at one moment, and the product then offers them the floor
in the order of their ids, so **a nickname decides who speaks first** after
each message of the operator's. Had the names been given out as the generator
printed them, the treasurer would have come first, the checker would have
looked at the work before the planner did any, and the lead would have come
last. The reader refuses ids in another order. A round that an agent's own
message starts goes the same way without that agent, and a message that
mentions agents offers the floor to those agents only.

## What each agent is told

Each duty is written once in `team.yaml`, and an agent only names the duties
it has. So arm O's agent cannot have them in other words than arm S's
agents:

| Duty | Its words |
|---|---|
| Lead | As the lead, you run the work: you set out what has to be done, and see that it gets done. You keep the register of decisions, and you say when the week's work is finished. |
| Planner | As the planner, you keep the plan: what each task is, who does it and when. You also write the project's other documents, apart from the budget and the register of decisions. |
| Treasurer | As the treasurer, you keep the budget: what each thing costs, and whether the money covers it. |
| Checker | As the checker, you check the work: you read the project's files, look for what is wrong or missing, and see that it is put right. |

The words follow four rules:

- **They are true in both arms.** They say nothing of a team, a discussion
  or a chair, which O does not have.
- **Each file has one keeper.** When two agents write one file at the same
  moment, the earlier write is lost. The pre-registration names that as a
  tilt toward O, and corrects nothing. A keeper for each file makes it less
  likely, which helps S, and the result has to say so. Nothing stops an agent
  from writing a file another keeps.
- **They do not say how to do the work well.** They name no milestone,
  request or earlier week, since such a sentence would point at what the
  hidden checks measure.
- **They give the lead no power over the others.** The society tested has no
  authority between its members. The lead sets out the work; nothing makes
  another agent follow.

Of an agent's prompt, `team.yaml` sets these parts, in this order: its name;
its title and role, which are the names of its duties; its background, which
is its duties' words and then the
[standing instructions](EXP-002-instructions.md); and how it behaves, which
is the product's default for every agent. The words go in the background
because that is the product's field for who an agent is, and because the
`instructions` field that other agents have is refused for a persona agent.
Of all this, a bid is given only the name and the role. Every agent's prompt
also lists the channel's members by name and role, so S's agents know who
the lead is.

The product adds the rest by the same rules in both arms: that the agent is
not the user, its present state, the date, what it remembers, and fixed text
on safety, on when and how to reply, on its notes, on speaking as a
colleague among peers, and on voting to end a discussion. So O is told how
to vote too, though it has no discussion to end.

No agent has a goal, a quirk, a field of knowledge or a timezone of its own.
Such a line would be one more difference between the arms.

## Where each setting is written

`team.yaml` writes each setting with the name and the shape the product's own
config gives it, where it has one.

| The pre-registration's §2 says | In `team.yaml` |
|---|---|
| One model for every call; `quality` at effort `low` with prompt caching; `fast` and `summarizer` with thinking off, no caching and the default effort | `settings.models` |
| `file_read`, `file_write` and the built-in note tools; files in the workspace only; no shell tool, HTTP tool or verbatim channel recall | `settings.agent`: `tools` and `permissions`. A permission not listed is denied |
| The commitment tools of [RFC 0021](../rfcs/0021-persona-temporal-awareness.md), in both arms, if the build offers them | Not written. This PR's build does not offer them, and [the list below](#what-the-harness-must-do-with-teamyaml) says what happens once one does |
| A message window of 32 000 tokens | `settings.agent.conversation_window` |
| Memory as shipped, the audience gate and cross-channel recall included; 1 500 tokens of it in a prompt | `settings.agent.memory`, `settings.memory_budget` |
| S's channel: the lead its chair, bids, four votes within 8 messages, 8 rounds, depth 5, 2 000 000 tokens, 120 seconds on the floor, an empty agenda | `arms.S.channel` |
| O's channel: not autonomous, no bid, no vote, round, depth or token limit | `arms.O.channel`, which states none |
| A turn's limits as shipped: ten model calls, 4 096 tokens, 300 seconds; the closing summary's 120 seconds; the idle close after 600 | `settings.as_shipped` |
| The clock at 10:00 UTC on the session's Monday | `settings.clock` |
| Between sessions, a restart, and the saved state back at its defaults | `settings.between_sessions` |
| The dollar limits and the rate limiter off | `settings.spending_limits`, `settings.rate_limiter` |
| A session's $2.00, its 30th "Please continue.", its two hours, and when work has settled | `settings.session` |

The prices are not here: [part 2, §4](EXP-002-preregistration-run.md#4-dollars)
fixes them for the harness. Nor is what is not one value, such as how a
session ends in each arm, which the harness carries out.

The same values stand a second time in `settings.py`. The reader compares the
two and refuses a setting that is missing, unknown or different, so a slip
in the file is found when it is read, not after a scored run. A value of
another kind is refused too, such as `1` where `true` is meant.

## What the tests show

For [condition 10](EXP-002-preregistration-run.md#1-before-the-scored-run),
tests compare what each agent is told with the words in the file, and render
it with the product's own prompt code. They show that O's duties are S's
four, word for word and in the same order; that the same standing
instructions follow in every agent's background; and that the rest of who an
agent is differs only in its name, title and role. The tools, the permissions
and the other settings stand once, for every agent of both arms, and the
reader refuses an arm or an agent given any of its own.
No role or background matches a pattern the runtime flags as an attempt to
redirect an agent.
A practice run shows the same on the prompts and tools a running agent
sends.

Other tests show that the product's own schemas accept the agents, the
channels, the models, the memory budget and the spending limits; the other
settings have no schema, and the harness carries them out. They show too
that the file permissions allow the workspace and nothing beside it, and
that each limit left as shipped is still what ships. If a change to the
product moves such a limit before the scored run, a test fails. A change the
experiment does not want is then seen before it is run; once the scored run
has ended, those tests can go.

By hand, once, the orchestrator's own loader read both channels and accepted
them, and a store made from them offered the floor in the order above. Both
checks used code from `internal/channels/`, with no model call.

## What the harness must do with `team.yaml`

- Take each agent's entry in `agents.yaml` from `Team.entry`, which gives
  each agent a copy of its own. It adds only where the agent's memory is
  kept.
- Turn the rate limiter off with `SECURITY_RATE_LIMIT_ENABLED=false` in the
  orchestrator's environment, as EXP-001's harness did. No config file has a
  setting for it, so `rate_limiter: "off"` written into one turns nothing off.
- Give each session's channel a name that says nothing of the project, and
  nothing else: no description and no topic.
- Keep the two fleet limits a channel falls back on, the token limit and the
  replies each agent may post, at the shipped 0, which is no limit. O's
  channel states neither.
- Give both arms the commitment tools if the build the runs use offers them.
  They come with permissions of their own, which the reader refuses today. So
  once they are on `main`, and before the last practice run, a PR adds them
  to `settings.agent`. That carries out what the pre-registration says, and
  changes none of it. A test fails when the product gains a permission, so
  that their arrival is not missed.
- Leave what `settings.as_shipped` lists alone. It is there to be checked,
  not written into a config.
- Read the session's numbers from `settings.session`, not keep its own.

## Frozen choices

What this PR fixes where the pre-registration leaves it open. Each is
frozen when it merges ([part 2, §5](EXP-002-preregistration-run.md#5-changes)).
The settings the pre-registration states are not in this table: they change
only through a strategy review.

| Choice | What is fixed, and why |
|---|---|
| The names | The five above, from seed 2027, given out by alphabet so that the operator's message is offered to the lead, then the planner, the treasurer and the checker |
| The duties' words | The text above. The lead keeps the register, the planner the plan and the other documents, the treasurer the budget; the checker keeps no file. One keeper for each file makes a lost write in S less likely |
| Title and role | Both are the duties' names. The product requires a title |
| Where the words stand | In the agent's background: its duties, a blank line between two, then the standing instructions |
| Behaviour, goals and the rest | The product's default behaviour; no goals, quirks, knowledge or timezone |
| "Thinking off" | `thinking: between_tools`. Claude Sonnet 5.5 refuses `disabled`, and this is its lowest setting |
| Temperature | None is set. Claude Sonnet 5.5 takes none; EXP-001's model ran at 0.7 |
| The window's messages | At most 200, as in EXP-001. The pre-registration fixes the tokens only |
| File permissions | Everything under the workspace, to read and to write, with no exception |
| Notes | The four lines the shipped personas have, as EXP-001's arm D used: on, 500 at most, and two counts. Only the 500 changes anything an agent sees in this build |
| Autonomy | `reactive`, with no timer, as in EXP-001: an agent acts only on a message |
| Settings with no effect here | Not written: the retries, the time limit, the actions a tick and the idle ticks that EXP-001 gave each agent. Nothing reads them for an agent that acts only on a message |
| The operator | The member `operator`, an observer, as in EXP-001 |
| The channel's classification | `internal`, the shipped default, in both arms |
| The convener | The checker. The product asks an autonomous channel for one other than the chair. It acts only on Convene or an agenda, and neither is used |
| The discussion's goal | "Answer the operator's latest message.", as in EXP-001's arm C. It reaches only the lead's closing summary |
| Topic and description | None, in either arm. The operator's message says what the project is |
| The session's numbers | Written in `team.yaml` beside the settings, so that the harness has one place to read them |
| Role words in a story | No message or template of a scored project uses the words lead, planner, treasurer or checker at all, whatever they mean there. A test refuses one |

The last row is stricter than [the materials page](EXP-002-materials.md#what-prs-2-to-8-must-do-with-each-hidden-check)
asked, so that a test can hold it. The practice project keeps the word
"lead", for whoever runs a repair station at the fair. It names each of them
by name, it is never scored, and changing it would change merged material
for no result.

## Related documentation

- [EXP-002 standing instructions](EXP-002-instructions.md) — what every
  agent is told about the files, the messages and the closing line.
- [EXP-002 materials](EXP-002-materials.md) — the eight PRs.
- [EXP-002 pre-registration](EXP-002-preregistration.md#2-the-arms) — the
  arms, and the settings written here.
- [EXP-001 harness choices, meetings](EXP-001-harness-choices-meetings.md) —
  how the first experiment deployed its agents.
- [Model request settings](../guides/model-request-settings.md) — effort,
  thinking and caching.
