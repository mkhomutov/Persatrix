---
id: ISSUE-0291
summary: "Every persona's relationship memory kept a trust score for each peer, seeded from `config/agents.yaml` and never changed in a deployment: the functions that would update and decay it were called only by tests. The strategy review of 2026-12-02 ruled that it is to be retired, and the sequencing Amendment 2026-12-04 ratified that. The retirement's first PR took the score out of the runtime, which no longer seeds, reads or shows it. Still to go: the configuration keys, the two store columns and the documents that describe the score."
status: open
severity: low
area: agents/memory
created: 2026-12-02
refs:
  - agents/memory/relationship.py
  - agents/memory/relationship_mutations.py
  - agents/memory/relationship_queries.py
  - agents/persona_runtime/relationship_section.py
  - evaluators/persona_driver.py
  - evaluators/eval_sets/EVAL-MEMORY-001.yaml
  - evaluators/eval_sets/EVAL-WORKING-001.yaml
  - tests/unit/python/test_cross_session_read_sites.py
  - agents/persona_runtime/state_persistence.py
  - schemas/agent.schema.json
  - config/agents.yaml
  - docs/guides/persona-agents.md
  - docs/ai-glossary.md
  - docs/observability.md
  - docs/project-strategy-review-2026-12-02.md
  - docs/experiments/EXP-002-preregistration-decision.md
---

# ISSUE-0291: The trust score is seeded and stored, and the runtime never changes it

## Summary

A persona agent keeps a [trust level](../ai-glossary.md#trust-level) for
each peer: a number from 0 to 1 on a row of its relationship memory. The
guides describe it as something that moves as agents work together. In a
deployment it does not move. It is set once from the configuration, and the
code that would raise, lower or decay it is reached only by tests. One line
of a persona's prompt can show it, and only in a case a group channel
never meets.

The [strategy review of 2026-12-02](../project-strategy-review-2026-12-02.md#3-the-maintainers-rulings)
ruled that it is to be retired, as
[ruling (ac)](../v0.4.x-sequencing-2026-11-29.md#rulings) said that review
would unless EXP-002's pre-registration named a comparison that isolates the
score. This issue holds the evidence and lists what goes.

## Context

Where the score lives:

- **The column.** `relationships.trust_score`, default 0.5, in each
  persona's memory store.
- **The seed.** A `relationships` entry in `config/agents.yaml` may carry
  `trust_level`. The shipped file sets five. `seed_trust`
  (`agents/memory/relationship_mutations.py`) writes them when the agent
  starts, each as a row between two agents.
- **The decay rate.** The agent schema has a key for it,
  `memory.relationship.decay_rate`. Nothing reads the key.
- **The note.** `relationships.notes` holds the reason for the latest
  change of trust. `update_trust` is its only writer, and a persona's prompt
  shows it on a `Notes:` line.

What would change it, and does not:

- `update_trust` moves the score by a bounded step, and `apply_decay`
  (`agents/memory/relationship_decay.py`) pulls it back toward 0.5 over
  time. `RelationshipMemory` wraps both (`agents/memory/relationship.py`),
  and nothing calls either wrapper outside the tests. A committed test
  holds that: `tests/unit/python/test_cross_session_read_sites.py` fails
  when either gains a caller in `agents/`.

What reads it:

- **A prompt line.** `agents/persona_runtime/relationship_section.py` adds
  `Trust: 0.85` to a persona's prompt when two things hold: the agent has at
  least one recorded interaction with that peer in the current session, and
  the score differs from 0.5 by more than 0.01. Only a closed direct message records an
  interaction, and the only thing that opens one is the chat endpoint. A
  seed names an agent, and a person who chats is recorded as a user. So the
  line appears only when a chat caller declares itself an agent under a
  seeded id. In a group channel it does not appear.
- **The eval driver.** `get_all_relationships` orders its rows by the score,
  and its only caller is `evaluators/persona_driver.py`, which copies each
  score into an eval's end state. Five eval sets seed a score, and two
  check it: `EVAL-MEMORY-001` and `EVAL-WORKING-001` each check that the
  seeded score is above zero. Each one's comment leaves the check for a
  score that rose to a live run. No live run would raise it either.
- `get_trust` has no caller outside the tests.

What describes it as live:

- The [glossary](../ai-glossary.md#trust-level) says the score is "updated
  as interactions accumulate".
- The [persona agents guide](../guides/persona-agents.md) says the action
  loop calls `update_trust`, and walks through a score that rises.
- [Observability](../observability.md) names `get_trust()` and
  `update_trust()` as the calls behind two spans, and lists a `trust.new`
  attribute. No deployment makes either call.
- The [README](../../README.md) says a persona is "building trust with
  people it talks to often" and remembers "how much they trust you". A
  person's row stays at 0.5, and no prompt shows 0.5.

How this was checked: a fixed-string search for each function's call, over
`agents/`, `evaluators/` and `scripts/` with the tests left out. `git grep
-E` was not used for it, since it drops `\b` without an error. No Go code,
proto message, CLI command or web console page reads the score.

## Impact

- A reader of the guides plans around trust that grows with good work. It
  does not grow.
- An operator who sets `trust_level` changes nothing a person chatting with
  the persona can see, and nothing in a group channel.
- The memory package carries the column through every rebuild of the
  relationships table, with the update, decay and read paths and their
  tests, for a value that is constant in use.
- [EXP-002](../experiments/EXP-002-preregistration-decision.md#6-what-this-document-answers-for-the-rulings)
  could name no comparison for it: an arm with the score and an arm without
  it would send the model the same prompts.

## Proposed fix / investigation path

Retire the score, in PRs of their own:

1. **The runtime.** Remove the prompt line, `update_trust`, `apply_decay`,
   `get_trust`, `seed_trust` and the score's field on the relationship
   records. `get_all_relationships` needs another order: the peer's id
   already breaks its ties. The test that pins "no caller" goes with them.
2. **The configuration.** Remove `trust_level` and
   `memory.relationship.decay_rate` from `schemas/agent.schema.json`, and
   the five seeds from `config/agents.yaml`. A file that still sets either
   then fails `make validate`, so the changelog and the release's upgrade
   notes say so.
3. **The store.** A migration drops the column. The earlier migrations stay
   as they are, since they describe stores of their time. No plan names
   this migration, so the amendment does: see the note of 2026-12-04.
4. **The eval driver.** Both its seeding and its end state know one family
   of keys, and that family is the trust score. Five eval sets seed with it
   and two check it; the eval-set schema and the evaluators guide use it as
   their example. The driver needs another family, or those checks go. The
   six goldens are keyed by a hash of the request, so a prompt that
   changed would mean recording them again. The v0.4.0 plan lets only
   rows A2 and D2 do that: see "A prompt that changes" below.
5. **The documents.** The glossary's Trust Level entry and the three other
   entries that name it, the persona agents guide, the sessions and auth
   guides, the memory architecture diagram, the manual tests' README, six
   ROADMAP lines, the two observability rows with their `trust.new`
   attribute, and the manual tests that read a score (`MT-MEMORY-002` and
   `MT-CHAT-004` name it most). The README's two lines change with the
   README's rewrite
   ([ruling (v)](../v0.4.x-sequencing-2026-10-21.md#rulings)), unless the
   amendment lets these PRs correct them. It does: see the note of
   2026-12-04.

Open for the first PR to settle:

- **The note.** With `update_trust` gone, `relationships.notes` and the
  prompt's `Notes:` line have no writer. They go with the score, or they
  get one.
- **The `relationships` block.** `seed_trust` is the only code that uses
  it, and it reads `agent_id` and `trust_level`. An entry's `type` and
  `notes` are read by nothing. `PersonaAgent.relationships` returns the
  block and has no caller. Without the seed the block passes
  `make validate` and does nothing, as a workflow step's `condition` does
  ([ISSUE-0202](ISSUE-0202-workflow-condition-and-approval-validate-then-do-nothing.md)).
  The PR removes the block or says what reads it. EXP-001's harness
  copies an empty block from its `panel.yaml` into the agent config it
  writes, so a schema without the block refuses that config.
- **What rests on the score and is not built.** `query_inbound_trust` in
  `agents/memory/society_facade.py` is a stub for
  [RFC 0029](../rfcs/0029-personal-society-storage-split.md)'s
  `bonds_inbound` projection, which is unslotted and designed around
  `update_trust`. The PR removes the stub and marks that part of the RFC,
  or says why not. The schema's `memory.relationship` object is left
  empty once `decay_rate` goes.
- **A prompt that changes.** The `Trust:` line is the only trace of a seed
  in a prompt, so the PR compares a prompt from the one case that shows it,
  before and after. It also replays the goldens. If a request hash moves,
  it stops before it merges and says so: the v0.4.0 plan lets only rows A2
  and D2 record them again.

## Notes

> 2026-12-02 — filed with the strategy review of that day, which ruled
> the retirement. Nothing binds until the sequencing amendment that
> ratifies the review has merged. The PRs start then, and are meant to
> land outside v0.4.0's rows and before its tag. Whether the tag waits
> for them is the amendment's to say. The severity is proposed here, not
> ruled; that amendment is the place to rule it. At filing, 34 test
> files under `tests/` and `agents/tests/` name `trust_score`,
> `update_trust`, `apply_decay`, `get_trust` or `seed_trust`. With
> `trust_level` it is 35, and with the evals' `trust.scores` key 38.
>
> 2026-12-04 — [ruling (af)](../v0.4.x-sequencing-2026-12-04.md#rulings)
> of the sequencing Amendment 2026-12-04 ratified the retirement. It
> holds these answers of the maintainer:
>
> - **Severity** is `low`, as proposed.
> - **How it lands.** This issue stays unslotted. Its PRs land between
>   v0.4.0's rows, and no plan gains a row for them.
> - **The migration.** No plan names the migration that drops the
>   column, so the ruling does. It is forward only, drops
>   `relationships.trust_score` and moves no other data. The memory
>   store refuses no store newer than its build, so an older agent
>   build fails on a migrated store, and the release's Upgrade Notes
>   say so.
> - **The tag.** No release is tagged between the merge of the first of
>   those PRs and the merge of the PR that closes this issue. Once
>   started, the retirement is finished or reverted before the last
>   core PR starts the release gate. If it has not started by then, or
>   has been reverted, neither the gate nor the tag waits: it starts
>   after the tag, and the release's Known Gaps name this issue.
> - **The plan.** The lines these PRs add to a plan are not its
>   release's scope. If they take the plan past its word cap, it takes
>   the file-size allowlist entry, and the tag PR drops it.
> - **The README.** These PRs may correct its two lines on trust and
>   change nothing else in the README; its pitch still waits for the
>   rewrite.
>
> How these PRs carry that out is the drafter's, not an answer:
>
> - **Order.** The migration is the last PR and closes this issue,
>   after the code that reads the column has gone, so a revert never
>   meets a migrated store. If the first PR settles that the note goes
>   too, its column goes in the same migration.
> - **Who writes which line.** The first PR adds a box for the tag rule
>   to the release checklist of the plan then open. The migration's PR
>   adds the migration to that plan's Upgrade Note 1, with the line on
>   older agent builds. The PR that removes the configuration keys adds
>   the Upgrade Notes line that says so, and a changelog entry. If the
>   retirement has not started when the release gate starts, the PR
>   that runs the gate adds the Known Gaps row. If v0.4.0 is tagged
>   first, the next release's plan carries these lines from its
>   opening.
> - **The goldens.** CI replays them on every PR. A PR that moves a
>   request hash does not record them again: it stops, and the next
>   amendment rules.
>
> 2026-12-04, the first PR — it took the score out of the runtime
> (item 1) and settled the four points left open above. The Context
> describes the tree before it; `agents/memory/relationship_decay.py` is
> deleted.
>
> - **The note** goes with the score. Its field on the relationship
>   record and the prompt's `Notes:` line are removed. `update_trust` was
>   the only writer, and a new writer would be a new feature that needs
>   its own rule on who may read the note. The `relationships.notes`
>   column goes in the migration that drops `trust_score`.
> - **The `relationships` block** is no longer read. Starting an agent
>   seeds nothing, and `PersonaAgent.relationships` is removed. Until the
>   configuration PR (item 2) the block still passes `make validate` and
>   does nothing. A persona whose configuration sets it logs one
>   warning that says so, each time it starts. The eval driver starts
>   a persona from the shipped file for each recipe it runs, so a
>   replay of the goldens prints the warning once per recipe. An agent
>   that is not a persona logs nothing: its block was never read. That
>   PR removes the warning with the block. It removes the whole block
>   from the schema and the shipped file, not `trust_level` alone, and
>   stops EXP-001's harness writing the empty block into the config it
>   builds (`evaluators/exp001/deployment.py`). The harness's
>   `panel.yaml` is recorded material and keeps its line.
> - **`query_inbound_trust`** is removed, and
>   [RFC 0029](../rfcs/0029-personal-society-storage-split.md) carries a
>   dated note that its `bonds_inbound` projection needs a new design.
>   The schema's `memory.relationship` object goes with `decay_rate` in
>   the configuration PR.
> - **The prompt.** In the one case that showed the line, the prompt
>   before and after differs by `Trust: 0.90` and nothing else. The six
>   goldens replay, and no request hash moved.
>
> Item 4 landed with it, since the eval driver called what item 1
> removes. The driver seeds nothing now, and its end state holds
> `persona:<id>:relationship.interactions.<peer>`, the number of
> interactions recorded with a peer. `EVAL-MEMORY-001` checks that
> count. `EVAL-WORKING-001`'s check is removed: its one interaction
> never closes, so nothing is recorded. The five seeds are removed.
>
> The test that pinned "no caller" went with the functions. In its
> place `test_cross_session_read_sites.py` lists each caller that
> writes a person's identity, the one text left on the row, with the
> check it makes before it writes.
>
> Still open: items 2, 3 and 5. `test_validate_persona.py` checks the
> two schema keys and goes with item 2. With the functions gone, item
> 5's documents are false where they were misleading: the snippets in
> `MT-MEMORY-002` call methods that no longer exist. Also for item 5,
> beyond its list:
>
> - `MT-EPOCH-001`, and the PR plans of RFCs 0016 and 0044.
> - `MT-SESSION-001` and `MT-MEMORY-MULTIUSER-001`. Each names a row
>   seeded from the configuration, and speaks of a peer's trust. No
>   start-up writes such a row now.
> - [ISSUE-0197](ISSUE-0197-zero-row-write-keeps-the-memory-write-lock.md),
>   which names the deleted decay module.
> - The old eval key, `trust.scores.<peer>`. Two tests of the eval
>   engine (`test_eval_runner.py`, `test_eval_set_loader.py`) and RFCs
>   0042 and 0044 use it as an example. The engine does not read it.
>
> The first PR carries a changelog entry and an Upgrade Notes row of
> its own, for what an operator can see: the two prompt lines, the
> block that is no longer read and its warning, the removed methods
> and the eval key. The configuration PR still adds its own entry, and
> changes that row where it says `make validate` accepts the block.
>
> 2026-12-04, what a revert of the first PR leaves — found in that
> PR's review. A revert brings the seed back, and the seed never
> writes over a row that exists (`INSERT OR IGNORE`). While the seed is
> off, a peer's row is first written without a score and takes the
> column's default, 0.5. After a revert the seed skips that row for
> good, so the peer never gets the score its configuration gives it.
> A row written before the first PR merged keeps its score, since
> nothing writes the column in between.
>
> - **Which rows.** A seed names an agent, and the seed only ever
>   wrote under the principal and epoch the agent starts under. A
>   principal or epoch set for one request never had a seeded row,
>   so a revert changes nothing for it. With the seed off, an agent's
>   row is first written when a direct message closes whose caller
>   declared itself an agent under that id, or when that peer's
>   identity is stored. Two cases leave a seeded peer's row under
>   that principal and epoch at 0.5. One is a store, or a principal
>   or epoch the agent starts under, that is first used while the
>   seed is off. The other is an entry added to the configuration,
>   or first given a `trust_level`, while the seed is off: before,
>   the next start would have seeded it ahead of any direct message.
> - **What it changes.** After a revert, that peer's prompt has no
>   `Trust:` line where it would have shown the seeded score, in the
>   one case that shows the line at all.
> - **What a revert also does.** Its description names these rows, and
>   says which of two things it does: set each to its seed, or leave
>   it at 0.5. They cannot be told from a row the seed always skipped,
>   one whose seed was added to the configuration after the row
>   existed, so setting them changes those rows too.
