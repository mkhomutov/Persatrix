# Persona Agents & Memory — User Guide

A practical walkthrough of what you can do with v0.2 persona agents: declaring
one in config, the three-tier memory system, and the cost budgets that keep a
persona from running away with your API bill.

> **Spec-level detail** lives in [RFC 0005](../rfcs/0005-persona-agent-memory.md)
> (persona runtime + memory system),
> [RFC 0006](../rfcs/0006-efficiency-execution-limits.md) (execution limits,
> budgets, and defaults), and
> [RFC 0016](../rfcs/0016-human-participant-chat-interface.md)
> (the human chat surface introduced in v0.2.1). v0.3.0 layers three new
> shapes onto the persona runtime — see the callouts in §2 (interactions
> are not messages — [RFC 0020](../rfcs/0020-interaction-lifecycle.md)),
> §2 (now-anchor + relative-time — [RFC 0021](../rfcs/0021-persona-temporal-awareness.md))
> and the new §6 (externally-inspectable prompt sections — [RFC 0022](../rfcs/0022-persona-prompt-section-templating.md)).
> v0.3.1 adds two more — see the §2 callouts on the declarative facts
> tier ([RFC 0026](../rfcs/0026-declarative-facts-tier.md)) and the
> persona conversation window ([RFC 0034](../rfcs/0034-persona-conversational-working-memory.md)).
> This guide is deliberately non-exhaustive and points into those RFCs for
> design rationale.

---

## 1. Declaring a persona

Personas are declared in [config/agents.yaml](../../config/agents.yaml)
alongside v0.1 task agents. The schema is
[schemas/agent.schema.json](../../schemas/agent.schema.json) — run
`make validate` after any edit to this file.

### Persona vs. task agent, in one sentence

A **task agent** (`type: task`) needs an `instructions` system prompt and runs
only when the orchestrator assigns it a workflow step. A **persona agent**
(`type: persona`) needs `persona` / `autonomy` / `memory` blocks and runs as a
long-lived gRPC service with a tick-driven event loop of its own.

The schema enforces this distinction with conditional validation: a `persona`
agent must declare the `persona` block, a `task` agent must declare
`instructions`, and an agent that declares any persona-only field without
setting `type` is rejected
([schemas/agent.schema.json:73–109](../../schemas/agent.schema.json#L73-L109)).

### Naming policy for personas

Use nickname-style persona names and IDs, not human-like names, to avoid
accidentally matching real people.

- Good: `ember-owl`, `orbit-kite`, `nova-sparrow`
- Avoid: first-name + last-name IDs

Generate candidates with:

```bash
make generate-persona-nickname COUNT=5
```

For reproducible output (useful in docs/tests), pass a seed:

```bash
make generate-persona-nickname COUNT=3 SEED=42
```

### A worked example

The repository ships with `ember-owl`, a "VP of Engineering" persona (the
`ember-owl` entry in [config/agents.yaml](../../config/agents.yaml)):

```yaml
- id: "ember-owl"
  type: "persona"
  name: "Ember Owl"
  role: "Engineering leadership and technical oversight"
  model: "quality"
  temperature: 0.7
  capabilities: [architecture_review, sprint_planning, team_management]
  tools: [file_read, mcp:github]
  max_retries: 2
  timeout_seconds: 300

  persona:
    title: "VP of Engineering"
    background: |
      15 years in software engineering. Former tech lead at a Series B startup.
      Values pragmatism over perfection.
    behavior:
      directness: direct           # indirect | balanced | direct
      detail_focus: big-picture    # big-picture | balanced | detail-focused
      formality: professional      # casual | professional | formal
      risk_tolerance: moderate     # cautious | moderate | bold
      expressiveness: reserved     # reserved | moderate | expressive
    quirks:
      - "Starts every Monday with 'Alright, what's on fire?'"
      - "Hates meetings longer than 30 minutes"
    goals:
      primary: "Ship v2.0 on time with acceptable quality"
      secondary: ["Reduce tech debt by 20%"]
      hidden: "Prove the team can self-organize"
    knowledge:
      domains: ["system design", "team management", "Go"]
      limitations: ["frontend/CSS", "ML internals"]

  autonomy:
    level: "semi-autonomous"       # passive | reactive | semi-autonomous
    tick_interval_seconds: 60
    max_actions_per_tick: 3
    idle_after_ticks: 10

  memory:
    db_path: "data/memory.db"
    notes:
      enabled: true
      max_notes: 500
      auto_reflect_after: 5
      inject_recent_notes: 3
```

An agent entry has no `relationships` block. Until 2026-12-05 one seeded a
[trust level](../ai-glossary.md#trust-level) for each peer it named. The
trust level is retired
([ISSUE-0291](../issues/ISSUE-0291-trust-score-is-seeded-and-stored-and-the-runtime-never-changes-it.md)),
and `make validate` now refuses a file that sets the block or
`memory.relationship`.

Neither tool on that `tools` line works for ember-owl yet. `mcp:github` gives
it no tools: the [MCP bridge](../ai-glossary.md#mcp-bridge) is planned but not
built. `file_read` is offered to the model, but every call returns
"Permission denied: filesystem:read": permissions are deny-by-default, and
ember-owl's `permissions` block (not shown above) grants memory and channel
recall, not `filesystem` access.

Launch it once the orchestrator is running:

```bash
make run-agent AGENT=ember-owl
```

### What each block controls

**`persona`** shapes the agent's voice and decisions. The five-dimension
`behavior` block replaces free-text personality traits — it renders into
structured prompt fragments at event time
([agents/persona_behavior.py](../../agents/persona_behavior.py)). Valid
values for each dimension are enumerated in
[schemas/agent.schema.json:142–203](../../schemas/agent.schema.json#L142-L203);
the natural-language descriptions rendered into the prompt live in
[prompts/runtime/persona/sections/behavior-dimensions.yaml](../../prompts/runtime/persona/sections/behavior-dimensions.yaml).

**`model`** names a logical alias (a role like `quality` / `fast` /
`summarizer`), not a vendor model ID — it resolves to a concrete
`(provider, model, pricing)` record in
[config/optimization.yaml](../../config/optimization.yaml) at call time, so a
vendor retirement or a provider swap is a one-line edit there. See the
[model providers & aliases guide](model-providers.md) for the four providers
(Anthropic / OpenAI / Ollama / mock) and how to swap between them.

**`autonomy`** controls when and how the persona wakes. Only three of the
five enum `level` values are wired today — `passive`, `reactive`, and
`semi-autonomous`. `autonomous` and `supervisor` parse but are deferred to a
later RFC ([config/agents.yaml:174–177](../../config/agents.yaml#L174-L177)).
The remaining fields govern the wake schedule (`timers`, or the legacy
`tick_interval_seconds`), parallelism (`max_actions_per_tick`), and back-off
after inactivity (`idle_after_ticks`).

> **v0.3.3 — the autonomy loop is event-driven, not polled.** Under
> [RFC 0024](../rfcs/0024-event-driven-scheduling.md) the persona runtime no
> longer spins a fixed-interval poll. Each agent owns an `asyncio.Queue` of
> wake events ([agents/event_loop.py](../../agents/event_loop.py)) and parks
> on `queue.get()` until something wakes it: an **inbound** event — an RPC, a
> `persatrix chat` turn, or a channel-message delivery (`InboundEventWake`);
> a **scheduled** timer firing on its configured cadence (`ScheduledWake`);
> or a **salience-triggered** memory write that crosses the salience
> threshold (`SalienceWake`, default-off — see §2). A persona with
> `autonomy.timers: []` and no inbound traffic parks indefinitely: no SQLite
> recall, no `_inject_memory_context`, no provider call, no wallet lease.
> That is the v0.3.3 "idle is truly idle" promise, enforced by the
> bored-persona cost-regression CI gate.
>
> **`autonomy.timers`** replaces the single `tick_interval_seconds` cadence
> with an explicit per-agent list. Each entry is `id` (stable name, unique
> within the persona, surfaced as `timer_id` on the `agent.wake.scheduled`
> counter) plus `interval_seconds` (period in seconds, floor `1.0`) plus
> `kind` (an operator-chosen callback label such as `reflection` or
> `memory_consolidation`, carried as `callback_kind` on the wake), with an
> optional `jitter_max_seconds` that draws each fire's delay from
> `[interval − jitter, interval + jitter]` to de-synchronise fleets of
> identically-configured personas that restart together:
>
> ```yaml
> autonomy:
>   level: "semi-autonomous"
>   timers:
>     - id: "reflect"
>       interval_seconds: 300
>       kind: "reflection"
>       jitter_max_seconds: 30
>   max_actions_per_tick: 3
>   idle_after_ticks: 10
> ```
>
> `agents.yaml` is the source of truth; on startup the list is rebuilt into a
> per-agent SQLite `scheduled_wakes` cache that restores each timer's
> `next_fire_at_ms`, so a persona restarted mid-jitter-window resumes its
> schedule instead of re-randomising. Orphaned rows are pruned on the next
> startup — no operator action.
>
> **Back-compat.** `tick_interval_seconds` continues to work: it is
> synthesised into a single `ScheduledWake(timer_id="legacy_tick",
> callback_kind="tick")` at the same cadence. If both `tick_interval_seconds`
> and `timers` are set, **`timers` wins** — the legacy field is ignored with
> a one-time INFO log. An absent block means `timers: []`. The
> `tick_interval_seconds` deprecation **warning** is RFC 0024 Phase 5
> (unslotted); its removal is Phase 6 (v0.5+). The `agent.wake.*` counters and
> the two salience knobs (`autonomy.salience_threshold`,
> `autonomy.salience_rate_max_per_sec`) are documented in
> [observability.md §10.5](../observability.md#105-persatrix-specific-attribute-namespace).

**`memory`** configures per-agent memory behaviour — see §2. Omit the block
entirely to accept every default.

**`relationships`** is not a key any more. Nothing is seeded when an agent
starts: a peer's relationship row appears with the first interaction recorded
with that peer, or when the persona first stores who the peer is (see §2).

---

## 2. The three memory tiers

Every persona has three tiers of memory, composed on every event by
[agents/persona_runtime/memory_context.py](../../agents/persona_runtime/memory_context.py):

| Tier | Module | Persistence | Rough purpose |
|------|--------|-------------|--------|
| **Episodic** | [agents/memory/episodic.py](../../agents/memory/episodic.py) | SQLite (`memory.db_path`) | "What happened, and did it work?" |
| **Relationship** | [agents/memory/relationship.py](../../agents/memory/relationship.py) | SQLite (same DB) | "Who have I dealt with, how often, and who are they?" |
| **Working** | [agents/memory/working.py](../../agents/memory/working.py) | In-process | "What fits in this prompt?" |

On each event, `_inject_memory_context` clears stale sections, queries each
tier, truncates content to per-tier character caps, and writes the result
into working memory at a priority that controls how it's included in the
prompt
([agents/persona_runtime/memory_context.py:221](../../agents/persona_runtime/memory_context.py#L221) recalls and gates the tiers; since the v0.3.16 D1 split, [memory_assembly.py:51](../../agents/persona_runtime/memory_assembly.py#L51) stages the admitted sections in priority order).

> **v0.2.2 — bounded memory injection.** A per-event `MemoryBudget` allocator
> (default 1500 tokens; since v0.3.16 retuned with `memory_budget.tokens` in
> `config/optimization.yaml`, read once at persona start — `0` disables
> injection and, via the TICK skip below, silences idle ticks too; an absent
> key means the default) caps the combined relationship + channel-history +
> facts + episodic + notes context (admitted in that priority order) into a
> single event, and `recall` /
> `recall_notes` accept
> a `min_score` relevance floor, a share of the best match's relevance, that
> drops weak matches before truncation.
> When an autonomous TICK fires with zero admitted memory, no active goal,
> and no pending conversation turn, the LLM call is skipped entirely and
> `idle_count` is incremented — see
> [RFC 0017 §B](../rfcs/0017-persona-memory-injection-budget.md#b-memory-budget-allocator)
> and [§F](../rfcs/0017-persona-memory-injection-budget.md#f-empty-context-tick-short-circuit)
> for the spec.

> **v0.3.0 — conversations are interactions, not messages.** Multi-turn
> dialogues no longer write one episodic entry per inbound event. Instead,
> [`InteractionTracker`](../../agents/memory/interactions.py) opens a scope
> on the first turn, accumulates turns via `add_turn`, and on close — either
> a quiescence timeout or an explicit close signal — collapses the whole
> exchange into **one** episodic record summarised by
> [`agents/persona_runtime/summarize_close.py`](../../agents/persona_runtime/summarize_close.py).
> A janitor on the tick cadence drives stale interactions to close. The
> `interaction_id` is the lookup key for per-channel and per-DM scoping;
> `recall_with_scope_filter` ([agents/memory/scope_recall.py](../../agents/memory/scope_recall.py))
> is the read-side dual. See [RFC 0020](../rfcs/0020-interaction-lifecycle.md)
> for the full lifecycle (`open → multi-turn → close → summarize`) and
> [`docs/diagrams/persona-runtime.md`](../diagrams/persona-runtime.md) for
> where the stages sit in the runtime.

> **v0.3.0 — what time is it?** A persona now anchors every prompt with a
> `now-anchor` line ([prompts/runtime/persona/sections/now-anchor.md](../../prompts/runtime/persona/sections/now-anchor.md))
> and renders episode and relationship timestamps as relative time
> ("yesterday", "3 days ago", "just now") instead of raw epoch seconds.
> Wall-clock reads route through the [`Clock`](../../agents/clock.py)
> Protocol — `AgentClock` in production, `FrozenClock` in tests — and the
> rendering helpers ([agents/temporal/rendering.py](../../agents/temporal/rendering.py))
> are pure functions. The persona's clock and its memory stamps both read
> [agent time](../ai-glossary.md#agent-time): real time, unless
> `PERSATRIX_CLOCK_START=<ISO-8601 instant with a zone>` starts the agent at
> another moment, as EXP-001 does to put each adviser on its meeting's date. This is Phase 1 only; structured commitment tracking,
> scheduled callbacks, and conversation-thread temporal grounding land in
> Phases 2–4 ([RFC 0021](../rfcs/0021-persona-temporal-awareness.md);
> Phase 2 in v0.4.0, Phases 3–4 unslotted).

> **v0.3.1 — stated facts are remembered.** When you tell a persona
> something durable about yourself or a named entity — "my daughter
> Mira is 7", "I prefer async updates over calls" — the close-path
> summariser extracts it as a `(subject, predicate, object)` fact and
> persists it to a `facts` table in `memory.db`. On later interactions
> the persona recalls those facts directly into its prompt via
> [`facts_section.py`](../../agents/persona_runtime/facts_section.py),
> so it references them without keyword-overlap seeding. Facts are
> reinforced when restated. A later conversation in the same channel
> that speaks about the same subject and predicate replaces that
> channel's earlier facts; facts taken from one interaction are kept
> side by side, except a second name, age, home or topic owner, which
> replaces the first. A group channel closes one interaction per speaker
> heard, so two speakers' facts under one subject and predicate still
> replace each other there. Recall is
> on by default; `memory.facts.enabled: false` turns off fact recall
> and prompt injection per-agent — the close-path extractor still
> writes facts regardless. See [RFC 0026](../rfcs/0026-declarative-facts-tier.md).

> **v0.3.1 — the persona follows the current conversation.** On every
> persona turn in a DM channel the runtime rebuilds the LLM `messages`
> array from the channel store, so the model sees the in-progress
> conversation as a transcript instead of a single isolated message.
> The persona can answer "what did you just ask?" and resolve
> referential follow-ups ("I like it") within a session. v0.3.1 ships
> DM channels only — group channels keep today's single-message
> behaviour until RFC 0034 Phase 2. The window is bounded by
> `conversation_window.max_turns` / `max_tokens`; the operator escape
> hatch is `conversation_window.enabled: false`. See
> [RFC 0034](../rfcs/0034-persona-conversational-working-memory.md).

> **v0.3.7 — the conversation window reads group channels too.** On a
> multi-peer group channel the runtime now reconstructs the transcript
> with **per-peer attribution**: every replayed peer turn is prefixed
> inline `[<peer_id>]: ` so the persona sees *who said what* this round
> and can attribute and build on a *specific* peer's contribution — the
> group-channel residual of ISSUE-0052 the DM-only Phase 1 left open.
> The persona's own turns map to `assistant` and stay unprefixed; the
> §D delimiter escape still wraps every replayed turn. Same `max_turns`
> / `max_tokens` bounds and the same `conversation_window.enabled: false`
> escape hatch apply. (*Which* members reply to an `@`-mention is the
> separate RFC 0030 relevance-gate surface, not the working memory.) See
> [RFC 0034 §G](../rfcs/0034-persona-conversational-working-memory.md#g-group-channel-handling)
> and [MT-PERSONA-CONVERSATION-002](../manual-tests/MT-PERSONA-CONVERSATION-002.md).

> **v0.3.10 — the conversation window is instrumented and bounded.** The
> per-turn transcript fetch is fronted by an in-process cache (RFC 0034
> §F). Phase 3 closes two gaps the earlier phases deferred. First, the
> cache is now a **bounded LRU** — it can no longer grow without bound
> over a long-lived orchestrator that serves many channels. The bound is
> a process-global constant (`DEFAULT_WINDOW_CACHE_CAPACITY`, 256 entries,
> in
> [`agents/persona_runtime/_conversation_window_cache.py`](../../agents/persona_runtime/_conversation_window_cache.py)),
> a one-line retune like the `max_turns` default — not a per-agent knob,
> because the cache is shared across personas in a process. Second, the
> window now emits OTEL metrics so the `max_turns` / `max_tokens` defaults
> and the cache bound can be re-tuned **from data** rather than guessed:
> `conversation_window.cache_access` (charted `result=hit|miss`; hit rate
> = hit / (hit + miss)), `conversation_window.cache_evictions` (a
> sustained rate means the bound is undersized and thrashing),
> `conversation_window.fetch_duration` (the per-turn fetch cost the cache
> avoids), and `conversation_window.fallback` (`reason=fetch_failed|
> fetch_none` — the silent degrade-to-current-event-only that §F warned
> could mask a history-endpoint outage). The `max_turns` / `max_tokens`
> defaults and the `conversation_window.enabled: false` escape hatch are
> unchanged; the data-driven retune is a follow-up gated on collecting
> this telemetry. See
> [RFC 0034 §Phase 3](../rfcs/0034-persona-conversational-working-memory.md#phase-3-instrumentation-and-tuning).

> **v0.3.8 — *whether* the persona speaks on the open floor: the salience
> bid.** A persona's role on a group channel is its **disposition** (the
> channel-config `respond` field). A `participant`/`chair` admitted on an
> un-addressed open-floor message first runs one cheap `fast`-model
> **salience bid** ([agents/salience_bid.py](../../agents/salience_bid.py)):
> reading the in-round transcript above, it answers "do I have something
> genuinely new to add?" and stays **silent** unless the score clears its
> `threshold` — the no-pile-on win. An **unset** threshold biases to silence
> (only a decisive score speaks); a free-text invitation ("let's hear from
> X") *nudges* the bar but is never a hard filter. A **`chair`** is a
> `participant` with a low default threshold — it clears the bid readily and
> keeps a discussion moving, but **cannot close, wrap up, or terminate** a
> conversation in v0.3.8 (that moderator half is Layer 5, unslotted). The bid is
> downstream of the free Tier A directedness gate and leased like any LLM
> call (fails closed to silence on a denied lease). See the
> [channels guide §2](channels.md#per-membership-respond-dispositions) and
> [MT-CHANNEL-RELEVANCE-002](../manual-tests/MT-CHANNEL-RELEVANCE-002.md).

> **v0.3.2 — the memory facade is frozen as `MemoryStore`.** The single
> entry point to every memory tier above is the `MemoryStore` class
> ([agents/memory/store.py](../../agents/memory/store.py)) — promoted
> from the v0.3.1 `MemoryFacade` name as the **public read/write
> surface** ahead of the v0.4.0 personal/society split
> ([RFC 0029 Phase 1](../rfcs/0029-personal-society-storage-split.md)).
> Direct construction of `EpisodicMemory` / `RelationshipMemory` /
> `NotesStore` outside `agents/memory/` emits a `DeprecationWarning`;
> direct `import aiosqlite` outside `agents/memory/` fails CI under a
> new lint rule (personal-tier reads must go through the facade so the
> Phase 2 backend swap stays a single-call-site change). `MemoryFacade`
> remains as an alias re-export for one minor version — removal lands
> in v0.3.3. Society-tier methods raise `SocietyBackendUnavailable` —
> single-agent mode never opens Postgres.

> **v0.3.9 — verbatim recall vs. the summary tiers.** The three tiers
> above are the persona's *own summary* of what happened — what it
> concluded, whom it has dealt with, what fits in the prompt. The **`recall_channel_messages`**
> tool ([agents/tools/recall.py](../../agents/tools/recall.py)) is the
> verbatim sibling: it answers *what was literally said*, returning the
> exact `{message_id, channel_id, sender, timestamp, content}` rows from
> past conversations. It is **not a fourth memory tier** — it does not go
> through the `MemoryStore` facade and reads nothing from the persona's
> `memory.db`. The search runs **server-side in the channel store** (an
> FTS5 index over `messages`), and the access rule is enforced in SQL: a
> join against the RFC 0035 `membership_intervals` ledger restricts every
> result to the channels and stints the persona was actually a member of,
> so a persona added → removed → re-added recalls *both* stints and
> neither the pre-join period nor the removal gap. Results are
> `epoch_id`-hard-filtered (run isolation) but span sessions within the
> epoch. The scope participant is **closure-bound** to the calling
> persona (sent as the endpoint path segment) — the model supplies only
> `query` / `channel_id` / `sender` / `limit` and can never widen or
> redirect the scope. The tool is gated by a distinct **`channels:recall`**
> permission (deny-by-default — absent ⇒ unavailable), every call is
> audited server-side, and each recalled row is delimiter-escaped inside
> the RFC 0009 `<external_data>` envelope so quoted text cannot inject the
> prompt. Recall reads the *live* `messages` table, so cap-pruned or
> deleted messages are gone (no total-recall promise). See
> [RFC 0036](../rfcs/0036-persona-message-recall.md) and
> [RFC 0035](../rfcs/0035-channel-membership-interval-ledger.md).

> **v0.3.12 — memory that travels.** A persona now carries what it learns
> across the rooms it belongs to, governed by classification instead of a
> recall wall ([RFC 0049](../rfcs/0049-memory-consolidation-gradient.md)
> Phases 0–1 on the [RFC 0037](../rfcs/0037-memory-confidentiality-channel-classification.md)
> keystone). Three pieces: **capture** — the close-path extractor also
> proposes *topic* facts under the closed `topic.*` predicate namespace
> ("Atlas ships Friday" → `(atlas, topic.has_deadline, …)`), and an inbound
> turn that names a known topic seeds its recall deterministically, as
> does every turn in a channel whose description names it
> ([0026 amendment](../rfcs/0026-amendment-topic-subject-predicates.md));
> **facts cross rooms** — fact recall is cross-room by default
> ([0031 fact-scope amendment](../rfcs/0031-amendment-fact-scope-by-consolidation-level.md)),
> so a fact taught in a DM is a candidate in the standup; **episodic is
> room-first ranked** — same-room episodes are boosted, other-room episodes
> admissible but demoted ([L1 amendment](../rfcs/0049-amendment-l1-cross-room-availability.md)).
> Every memory row carries a `protection_level` inherited from the room it
> was learned in, and every candidate — cross-room or not — passes the
> deterministic RFC 0037 §D gate against the *acting* channel's
> classification before injection, so a `restricted`-room fact never
> surfaces in an `internal` room; channel-less turns (ticks) act at the
> public floor and see only public-stamped memory. Both widenings shipped
> shadow-first and were promoted on a green golden-trace verdict; the
> per-tier knobs `memory.facts.cross_room` / `memory.episodic.cross_room`
> (`live | shadow | off`, default `live`) are the rollback levers. The
> `epoch` and `principal` walls stay absolute. The gate's blunt withhold
> also has two shipped refinements: a protected interaction's close emits
> **§E projections** — one-line lower-level summaries served in place of
> the withheld original, so a `public`-acting turn can be *informed by*
> a `restricted` memory without disclosing it (#787) — and the **§G
> tripwire** logs a metadata-only audit record
> (`channel.confidentiality_tripwire`) if a withheld entry's verbatim
> text ever appears in an outbound channel message (#788; observability,
> not blocking). Live acceptance:
> [MT-MEMORY-CROSSROOM-001](../manual-tests/MT-MEMORY-CROSSROOM-001.md)
> (the carry half) +
> [MT-PERSONA-CONFIDENTIALITY-001](../manual-tests/MT-PERSONA-CONFIDENTIALITY-001.md)
> (the confidentiality half).

### Episodic memory

Episodes are ranked, searchable records of past interactions. The agent calls
`store_episode(summary, context, outcome, importance=0.5, tags=None)` after
a decision or interaction, and `recall(query, limit=10, min_importance=0.0)`
to retrieve ranked matches.

- **Ranking** uses FTS5 BM25 combined with `importance × access_count × recency`
  when both a query string and FTS5 are available. If the query syntax is
  malformed (`recall_fts5` raises) the code falls back to a LIKE search
  with the same `importance × access_count × recency` ordering; if FTS5 is
  unavailable on the SQLite build, LIKE is used directly; and when no
  query string is supplied, the ordering is `importance × access_count ×
  recency` alone via `recall_recency`
  ([agents/memory/episodic_queries.py:103–191](../../agents/memory/episodic_queries.py#L103-L191)).
- **Retention**: `memory.episodic.retention_days` (default 90) applies to
  compressed episodes only. Raw (uncompressed) episodes are preserved until
  they have been summarised — the compression pass is a separate explicit
  step, not a silent drop
  ([agents/memory/episodic.py:372–400](../../agents/memory/episodic.py#L372-L400)).

### Relationship memory

Relationship memory records whom a persona has dealt with, when and how
often, and who each person is. It keeps one row for each peer, agent or
person
([agents/memory/relationship.py](../../agents/memory/relationship.py)).

- `record_interaction(other, type, outcome, sentiment)` adds a row to the
  interaction history and raises the peer's interaction count. The runtime
  calls it once for each direct-message conversation that closes
  ([agents/persona_runtime/record_close.py](../../agents/persona_runtime/record_close.py)).
- `upsert_identity(other, fields)` stores who the peer is: a name, a role,
  stable preferences. A later call is merged into what is stored.
  `get_identity(other)` reads it back, the same from every session.
- `get_relationship_summary(other)` returns the interaction count, the first
  and last time the two dealt with each other, and up to 10 recent
  interactions. The runtime uses this when assembling context for a message
  from that peer.

Relationship context reaches a prompt only when there is something to show:
at least one interaction recorded with the peer in the current session, or a
stored identity. The section then holds what there is of an `Identity:` line,
the interaction count, a `Last seen:` line and a `Cadence:` line
([agents/persona_runtime/relationship_section.py](../../agents/persona_runtime/relationship_section.py)).

Relationship memory kept a [trust level](../ai-glossary.md#trust-level) for
each peer until 2026-12-05, with `update_trust`, `apply_decay` and a
`memory.relationship.decay_rate` key. Nothing outside the tests called them, so
the number never moved. The runtime keeps no trust level now: the two calls and
the key are removed
([ISSUE-0291](../issues/ISSUE-0291-trust-score-is-seeded-and-stored-and-the-runtime-never-changes-it.md)).

### Working memory

Working memory is the in-process buffer that assembles the next LLM
prompt. It holds `ContextSection` entries with a `priority` (higher = kept
longer) and a rough `token_count`.

- `build_context()` returns sections in priority order, dropping from the
  lowest-priority end once cumulative tokens exceed `max_tokens`
  ([agents/memory/working.py:99–136](../../agents/memory/working.py#L99-L136)).
- `compress_if_needed(llm_client)` kicks in when the buffer overflows.
  It walks compressible sections in ascending-priority order and asks
  Claude Haiku to summarise each one, stopping as soon as the total fits
  within `max_tokens`. A replacement is only kept if the summary is
  strictly shorter than the original, which guards against a model
  producing longer output and prevents retry loops
  ([agents/memory/working.py:160–245](../../agents/memory/working.py#L160-L245)).

Priorities used by the runtime for the `ContextSection` entries injected
into working memory: relationship context = 8, episodic recall = 7, notes
= 6
([agents/persona_runtime/memory_assembly.py:68–69](../../agents/persona_runtime/memory_assembly.py#L68-L69); channel history and facts sit at 7 beside episodic).
The system prompt and persona description are assembled as a plain string
by `_build_system_prompt()` in
[action_loop.py:327–345](../../agents/persona_runtime/action_loop.py#L327-L345)
and concatenated with the retrieved memory sections before the LLM call —
they are not stored as `ContextSection` objects and therefore do not
appear in the priority ordering above. User events are passed as a
separate `messages` list and are likewise outside working memory.

### A minimal walkthrough

A single wake of `ember-owl` after receiving a pull-request event from
`iron-fox`:

1. **Wake fires** — the inbound pull-request event is enqueued as an
   `InboundEventWake` and the parked event loop dequeues it (a configured
   `timers` entry firing on cadence would instead enqueue a `ScheduledWake`).
2. **Episodic recall** — `_inject_memory_context` queries
   `episodic_memory.recall("code review iron-fox", limit=10)`.
   BM25 returns the top matches. Once the gate and the budget below have
   chosen what the prompt carries, the episodes it carries get
   `access_count + 1`, so frequently used memories outrank stale ones on
   later queries. That is the default `cross_room: live` read; the walled
   read under `off` or `shadow` still counts every row it returns
   ([ISSUE-0163](../issues/ISSUE-0163-withheld-episodes-reinforced-before-the-gate.md)).
3. **Relationship context** — `relationship_memory.get_relationship_summary("iron-fox")`
   returns the interaction count and recent interactions, and
   `get_identity("iron-fox")` returns who `iron-fox` is, if that is stored.
   With either to show, the section is injected at priority 8.
4. **LLM call** — the action loop
   ([agents/persona_runtime/action_loop.py](../../agents/persona_runtime/action_loop.py))
   runs up to `max_llm_calls` turns (see §3), subject to the budget check.
5. **Record outcome** — this wake records no interaction with `iron-fox`.
   One is recorded only when a direct-message conversation closes: the close
   path then
   calls `record_interaction(peer, "conversation", outcome=<the summary>)`.
6. **Compression (if needed)** — if working memory is now over budget,
   `compress_if_needed` summarises the oldest conversation section before
   the next tick.

---

## 3. Cost budgets

Cost control in v0.2 has three parts: **execution limits** (how many LLM
calls, how many tokens per call), **USD budgets** (daily total, per-workflow,
per-agent), and the **`/api/v1/cost/summary`** endpoint for observability.

### Execution limits — three-level cascade

For every workflow step, the orchestrator resolves
`max_llm_calls`, `max_tokens`, and `timeout_seconds` from three sources, in
order of precedence
([internal/scheduler/budget.go:27–89](../../internal/scheduler/budget.go#L27-L89)):

1. **Workflow step config** (highest priority) — set per step in the
   workflow YAML.
2. **Agent config** — set per agent in `config/agents.yaml` (the
   `max_llm_calls` and `max_tokens` fields at the top of the agent entry).
3. **System defaults** — defined in
   [internal/defaults/defaults.go](../../internal/defaults/defaults.go):

   - `DefaultMaxLLMCalls = 5`
   - `DefaultMaxTokens = 8192`
   - `DefaultTimeoutSeconds = 60`

> **Upgrade note from v0.1.** The `max_llm_calls` default was lowered from
> `10` to `5` in v0.2. Agents that rely on deeper tool-use loops must set
> `max_llm_calls` explicitly on the agent entry. See
> [CHANGELOG.md](../../CHANGELOG.md) and RFC 0006 Section B.

A zero value at any level means "not configured" and the resolver falls
through to the next level. Negative values produce a warning log and are
treated the same way.

### USD budgets

Daily, per-workflow, and per-agent USD caps are declared in
[config/optimization.yaml](../../config/optimization.yaml):

```yaml
# Per-token prices live on the model-alias entries (RFC 0033). The Go cost
# pipeline's pricing table (cost.pricing.models, keyed by physical id) is a
# checked-in projection of these entries: when an alias's model or price
# changes, regenerate that block from the alias map — a lock-step test
# (TestShippedCostPricingDerivedFromAliases) rejects drift. Agents and
# budgets reference the alias, not a vendor id.
models:
  aliases:
    quality: { provider: anthropic, model: claude-sonnet-5-5, input_per_1m_tokens: 2.00, output_per_1m_tokens: 10.00 }
    fast:    { provider: anthropic, model: claude-haiku-4-5,  input_per_1m_tokens: 1.00, output_per_1m_tokens:  5.00 }

cost:
  budgets:
    global:
      max_daily_usd: 100.00
      alert_at_percent: [50, 80, 95]
      on_exceed: "pause_and_alert"   # NOTE: placeholder in v0.2 — currently logged and treated as "fail"
    per_workflow:
      default_max_usd: 10.00
    per_agent:
      default_max_usd: 5.00
```

A limit of `0`, or one left out, means no limit at that scope. The
`cost.budgets` block itself must be there. The orchestrator refuses an
`optimization.yaml` without it, and one whose `cost` block holds a key it
does not know, so a misspelled key cannot turn a limit off; `make validate`
refuses those files too. To set no limit at all, write `budgets: {}`: a
`budgets:` key with nothing under it is refused like a missing one. A limit
must be a finite number, so `.inf` is refused; `0` is how "no limit" is
written. The orchestrator does not start on a refused file, nor on a config
folder with no `optimization.yaml` in it: it logs
`refusing to start: the cost config did not load, and without it there is no wallet, so no agent could call a model`
at `FATAL`, with the file and the reason in the line's `error` field, and
exits with status 1. Until that fix
([ISSUE-0204](../issues/ISSUE-0204-grpc-server-starts-only-if-the-log-buffer-did.md))
it logged a warning and ran on with no wallet service, so every agent's
model call failed behind a health check that said ok.
When the file loads and no limit is above zero, start-up logs the warning
`no spending limit is set: every limit under cost.budgets is 0 or left out, so nothing caps what agents spend`.

Before every gRPC dispatch the orchestrator calls
`BudgetEnforcer.CheckBudget` with a worst-case cost estimate (pricing table
× estimated output tokens). All three scopes are read in a single atomic
snapshot to avoid torn reads; if any scope would be exceeded the dispatch is
rejected **before** the LLM is called
([internal/cost/cost.go:260–336](../../internal/cost/cost.go#L260-L336)).

A rejection today causes the workflow step to fail with
`ErrBudgetExceeded`. The failure is visible in the step status
([internal/scheduler/stage_runner.go:152–158](../../internal/scheduler/stage_runner.go#L152-L158))
and on the OTEL span (`span.RecordError` + `codes.Error`). The
`BudgetError` struct carries the offending scope plus spent / limit /
estimated-cost numbers — for example:

```text
global budget exceeded: spent=87.500000, limit=100.000000, estimated=25.000000
```

A structured HTTP 429 response to REST clients is planned but not yet
wired; the mapping is deferred to a follow-up PR noted in
[internal/scheduler/budget.go:21](../../internal/scheduler/budget.go#L21).

### Reading cost — `GET /api/v1/cost/summary`

```bash
curl http://localhost:8080/api/v1/cost/summary
```

Returns a global summary plus top agents by spend. The handler is
[internal/server/cost_handlers.go](../../internal/server/cost_handlers.go) —
note that it returns **503** if the cost reporter is not wired, i.e. cost
tracking is optional and the rest of the orchestrator degrades gracefully
when it is absent.

Each completed step also records cost metadata (`EstimatedCostUSD`,
`TokensUsed`, `LLMCallCount`, `RetryCount`, `CacheHit`, `WallTimeMs`) that
is visible through the workflow-run APIs and OTEL spans
([internal/scheduler/budget.go:226–240](../../internal/scheduler/budget.go#L226-L240)).

> **v0.3.2 — cost is gated by a per-call wallet lease.** Every LLM call
> the system issues — workflow task, `persatrix chat` turn, autonomous
> TICK, sub-agent spawn, and channel-message reply — first acquires a
> server-issued lease from the orchestrator-side `WalletService` and
> settles the provider-reported actuals afterwards
> ([RFC 0023](../rfcs/0023-llm-call-leasing.md)). The wallet refuses the
> lease *before* the provider call when it would breach a configured
> budget; on refusal the agent surfaces a `BudgetExceededError` — chat
> replies as HTTP 200 with `reply_status="error"` carrying the wallet's
> `LeaseDenied.message`, autonomous TICKs short-circuit to `DO_NOTHING`
> with `agent.persona.tick.idle{idle_reason="budget_denied"}` instead of
> contacting the provider, and workflow tasks fail with
> `error_type=budget_exceeded`. This closes the v0.2.3 chat-bypass
> known limitation: daily / per-workflow USD caps now apply uniformly
> to `persatrix chat` traffic. The TTL reaper settles leases that the
> agent never finalised (TTL default 60 s) so an agent crash mid-call
> neither leaks a provisional hold nor frees spend. The operator-visible
> `wallet:` block in `config/optimization.yaml` and the lifecycle log
> shape are documented in [observability.md §10.5](../observability.md#105-persatrix-specific-attribute-namespace)
> and the new [Wallet lease lifecycle](../observability.md#107-wallet-lease-lifecycle-rfc-0023) section.

---

## 4. Chatting with a persona agent

v0.2.1 adds a synchronous human-to-agent chat surface so you can talk to a
persona agent from a terminal instead of authoring a workflow. The CLI
command is `persatrix chat <agent_id>`. It calls the orchestrator's
`POST /api/v1/agents/{id}/chat` endpoint, which posts your message to your
[DM channel](../ai-glossary.md#chat-as-dm) with the agent and returns the
agent's reply.

> **Spec-level detail** for the chat surface lives in
> [RFC 0016](../rfcs/0016-human-participant-chat-interface.md). The
> manual tests exercising it are
> [MT-CHAT-001](../manual-tests/MT-CHAT-001.md) through
> [MT-CHAT-004](../manual-tests/MT-CHAT-004.md).

### Starting the stack

Chat needs the orchestrator and the target persona agent both running.

> **Prerequisite — `ANTHROPIC_API_KEY`.** Chat is a live LLM round-trip, not
> a stub, so the agent process must see `ANTHROPIC_API_KEY` in its
> environment. Export it in the shell that launches the agent (host path)
> or pass it through to the agent container (Docker path) before running
> the commands below — otherwise the agent will start but every chat turn
> will fail.

The simplest local stack is Docker. Provider choice is config-driven — the base
config ships **no default provider**, so a bare `docker compose up` fails loud at
startup; pick one with a `make demo-*` target, which rebuilds the images
(`--build`) and brings up the orchestrator + all agents declared in
`config/agents.yaml`:

```bash
make demo-anthropic   # on Claude — needs ANTHROPIC_API_KEY (live chat is a real LLM round-trip)
make build-cli        # → cli/target/release/persatrix
```

For a keyless `$0` stack use `make demo-offline`; `make demo-ollama` runs a free local model.

If you would rather run the orchestrator and an agent on the host:

```bash
make run                                 # orchestrator on :8080
make run-agent AGENT=ember-owl PORT=50051  # in a second terminal
```

The orchestrator binds to `:8080` by default; override with `--server` on
the CLI if you have it elsewhere.

### Resetting state between test runs

Persona memory persists across `docker compose down` via the
`ember-owl-data` named volume (mounted at `/app/data/memory.db`). A
second test run with the same `--user` identity inherits prior episodes,
relationships, and person-facts — useful for long-running scenarios,
disruptive when you want a clean slate.

For a hard reset, use `make reset` — `docker compose down -v` plus a
one-line confirmation. This drops the orchestrator channels store
(`orchestrator-data`), the ember-owl persona memory volume
(`ember-owl-data`), and the shared agent scratch volume (`workspace`,
mounted into the orchestrator and all agent containers) in one
command — `docker compose down -v` removes every named volume the
compose project declares, not only the memory stores. Idempotent (the
second invocation finds nothing to remove). Restart the stack with
`make docker-up` afterwards.

> **`make reset` wipes volumes; it is not the run-isolation tool — epoch is.**
> For a clean rerun that inherits *nothing*, set a fresh **epoch**:
> `PERSATRIX_EPOCH=<id>` (or `--epoch <id>`) isolates the run across every
> persona-memory tier — episodes, relationships, *and* person-facts — at
> once, the residue a fresh channel name alone leaves behind. See the
> [epochs operator guide](epochs.md). `make reset` (`docker compose down -v`)
> drops the whole stack — the `ember-owl-data` memory volume, the
> `orchestrator-data` channels store, and `workspace` — i.e. **all** epochs
> across **all** sessions; reach for it only when you want everything gone.
>
> The two axes are orthogonal: a **session is room continuity** (`(agent,
> channel)`, *accumulating*) — `persatrix session new` switches to a fresh
> continuity room but does **not** purge participant-keyed state; **epoch** is
> the strict-equality per-run isolation axis. Both shipped in v0.3.5
> ([RFC 0031](../rfcs/0031-per-session-namespacing-channels.md): session-scoped
> recall + the `persatrix session …` CLI in Phases 2–4, see the
> [sessions operator guide](sessions.md); the epoch axis in Phase 3b,
> [ISSUE-0085](../issues/ISSUE-0085-epoch-axis-run-isolation.md)). The original
> F-3 finding is closed as
> [ISSUE-0051](../issues/ISSUE-0051-per-session-memory-namespacing-channels.md)
> (surfaced as F-3 in
> [docs/v0.3.0-test-findings-pr-plan.md](../v0.3.0-test-findings-pr-plan.md)).

### Opening a chat

```bash
persatrix chat ember-owl
```

The REPL connects to `http://localhost:8080/api/v1/agents/ember-owl/chat`
and prints a banner, then prompts for input:

```text
Connected to ember-owl. Type exit or Ctrl-C to quit.
You: How would you triage a flaky integration test?
ember-owl: ...
```

Flags:

- `--user <id>` — the participant identity to attribute messages to.
  Defaults to your OS username, normalized to the resource-ID format
  (lowercase alphanumeric + hyphens). The resolver reads `USERNAME`
  (Windows) then `USER` (POSIX) and falls back to `local` if neither is
  set, so minimal containers without those env vars get a usable default
  rather than an error
  ([cli/src/main.rs:240–250](../../cli/src/main.rs#L240-L250)). The same
  resource-ID rules are enforced server-side and on the CLI before any
  request is sent
  ([cli/src/commands/chat.rs:22](../../cli/src/commands/chat.rs#L22)).
- `--server <url>` — orchestrator base URL. Defaults to
  `http://localhost:8080`.

Type `exit`, send EOF (Ctrl-D on Unix, Ctrl-Z + Enter on Windows), or hit
Ctrl-C to quit. The REPL handles Ctrl-C gracefully via a shared flag rather
than crashing.

### Session persistence

The REST contract carries a `chat_session_id` field on every request and
reply (renamed from `session_id` in v0.3.1 to disambiguate from RFC
0031's operator-namespace `session_id` — see
[RFC 0016 §Amendments](../rfcs/0016-human-participant-chat-interface.md#amendments)).
The first request from the REPL sends an empty `chat_session_id`; the
server allocates a new one and returns it on the response. Subsequent
requests reuse that ID for the lifetime of the REPL process, so the
agent sees one continuous conversation per `persatrix chat` invocation.

`chat_session_id` is currently used as a client-side conversation token
only — it is recorded into `event.metadata["chat_session_id"]` and flows
into episodic memory records, but no agent-side logic branches on it.
Cross-session threading and session-scoped memory queries land via the
RFC 0031 phases (Phase 2+; see
[RFC 0031](../rfcs/0031-per-session-namespacing-channels.md)).

### Relationship memory evolution

User messages are processed by the persona runtime as `CHANNEL_MESSAGE`
events with `participant_type: "user"` in the event metadata (the event
name was `MESSAGE_RECEIVED` prior to RFC 0011 PR 4a-ii-α; the
`participant_type` metadata path is unchanged under either name). The
relationship memory tier (§2) treats the user as a first-class participant
thanks to the v0.2.1 generalization — `RelationshipMemory` now keys on
`(participant_id, participant_type)` pairs rather than agent-only entity
IDs.

Once a conversation with `--user alice` has closed you can inspect the
interaction count the same way you would for an agent–agent relationship
(see [MT-CHAT-004](../manual-tests/MT-CHAT-004.md) for the recorded
procedure). The count rises by one for each closed conversation, not for
each message. The runtime keeps no trust level for a person or for an agent
([ISSUE-0291](../issues/ISSUE-0291-trust-score-is-seeded-and-stored-and-the-runtime-never-changes-it.md)).

User identity itself is persisted in a new `users` table in the agent
SQLite database via `UserStore`
([agents/participant.py](../../agents/participant.py)), so the same
`--user` ID is recognised across agent restarts.

### Known limitations

The v0.2.1 chat surface was deliberately small. The table lists what it
left out (matched against
[RFC 0016 §Non-goals](../rfcs/0016-human-participant-chat-interface.md#non-goals))
and what has happened to each since:

| Area | v0.2.1 behaviour | What happened since |
|------|------------------|---------------------|
| Concurrency | Single `UserParticipant` per session | Shipped in v0.3.0 (RFC 0011): a group channel can hold several people and agents at once. `persatrix chat` is still one person talking to one agent |
| Authentication | Sessions are local; `--user` is caller-supplied | Human logins: v0.3.12 ([RFC 0039](../rfcs/0039-user-accounts-authentication.md), off by default). Agent identity tokens: RFC 0009 Phase 4, slotted for v0.4.0 |
| Streaming | Synchronous request-response, no SSE | Not built. The chat endpoint still returns the whole reply at once. `persatrix channel watch` (v0.3.0) and the web console (v0.3.6) check for new messages every few seconds instead |
| Agent-initiated messages | No notification path; agents can only reply within an active session | Partly. Since v0.3.0 a persona with a timer can post on its own in its channels; the shipped personas have had no timers since v0.3.3. Since v0.3.11 personas can also hold a whole discussion with no person present (RFC 0052), started by an operator ([how to convene](autonomous-channels.md)) or by a timer ([setup](autonomous-channels.md#standing-channels--convening-on-a-schedule)). Nothing notifies anyone of a new message; people see it when they next read the channel. Channel bridges to Slack, Discord and email are planned for v0.5.0 (RFC 0011) |
| Channel routing | Point-to-point user ↔ agent only | Shipped in v0.3.0 (RFC 0011): group channels, DMs and threads. `persatrix chat` now runs over a DM channel between you and the agent |
| Chat history API | No `GET /chat/history` endpoint; inspect via memory tools | Shipped in v0.3.6 with the web console (RFC 0048): `GET /api/v1/agents/{id}/chat/history` returns a user's saved conversation with an agent. The CLI has no command for it, but `persatrix channel history dm:<a>:<b>` (your ID and the agent's, in alphabetical order) shows the same messages. With logins off (the default `auth.mode: disabled`), anyone who can reach the orchestrator can read any user's history |
| Rate limiting | No per-user rate limit on the chat endpoint | Still none. Since v0.3.0 (RFC 0009) the limit is per agent ID; `persatrix chat` sends none, so it shares one limit with every other caller that sends none |
| Web / GUI | CLI only | Shipped in v0.3.6: the [web console](web-console.md) (RFC 0048). It is off unless the orchestrator is started with `--enable-ui`; the Docker demo turns it on |

> **Operational warning — no authentication by default.** Under the
> default `auth.mode: disabled`, `--user` is caller-supplied and the chat
> endpoint checks no identity, so do not expose the orchestrator on a
> network shared with untrusted callers. `auth.mode: enabled` (RFC 0039,
> v0.3.12) makes people log in, and the chat endpoint then uses the
> logged-in account instead of `--user`. That alone does not make
> exposure safe: the fleet needs
> [its enrollment secret](agent-credentials.md#give-the-fleet-the-enrollment-secret),
> and beyond localhost you need
> [HTTPS](auth.md#https-is-required-beyond-localhost). See the
> [auth guide](auth.md#the-switch-authmode).

The chat endpoint enforces a 4000-character message ceiling (counted in
runes, not bytes, so emoji and CJK text are measured consistently) and
rejects unknown agent IDs with `404`. Both behaviours are exercised by
[MT-CHAT-001](../manual-tests/MT-CHAT-001.md).

### Reasoning before posting (v0.3.10)

In a multi-persona group channel, personas **think before they speak**: on an
open-floor turn a persona privately decides *whether* the turn is worth a post
before paying for the reply. If it would only be agreeing, restating, or piling
on, it **stays silent with a reason** rather than posting; if it does post, it
can compose under a private *plan* so the message reads as considered rather than
reflexive. This is [RFC 0051](../rfcs/0051-reasoning-before-posting.md),
generalizing the RFC 0030 Tier-B salience bid; it runs on the same leased `fast`
model (the idle path stays free) and the private trace is **walled** — never a
channel message, never persisted as one, never visible to another persona; the
audit sees only the decision and its code, and the silence `reason_note` alone
has an opt-in operator egress, the agent log at `DEBUG` (below).

It is tuned per channel with the `reasoning` knob on the
[RFC 0050](../rfcs/0050-extensible-channel-configuration.md) config surface — a
monotonic `off → bid → plan` ladder, live-editable with no restart (the same
`persatrix channel config` / web `ChannelSettings` mechanics as every other
governance knob):

| `reasoning.mode` | Behaviour |
|------------------|-----------|
| `off` | The prior RFC 0030 scalar **score gate** (the per-member `threshold` governs). The one-flip **kill switch**. |
| `bid` | **Semantic silence** — the structured `{ should_post }` verdict supersedes the numeric score; a turn with nothing to add ends in silence *with a reason*. **The default once a channel is governed.** |
| `plan` | `bid` **plus** a private `CompositionPlan` (intent / key points / addressed-to / avoid-restating) threaded into the compose. A per-channel operator **opt-in**. |

Companion sub-knobs: `reasoning.model` (the deliberation model; default `fast` —
`quality` is accepted but warns, as it defeats the cheap-pass economics),
`reasoning.depth` (`shallow`; `deep` native extended-thinking is deferred and
**rejected at validate**), and `reasoning.revise` (`0|1|2`, default `0`) — the
opt-in **reflexion** loop: under `mode: plan`, a cheap critic re-reads the draft
against the plan and a quality revise rewrites it if weak, bounded and fail-soft
(a hiccup keeps the last good draft; the post is never blocked). `validate`
gates `revise ≥ 1` to `mode: plan`.

> **Default flip on upgrade.** A channel with a `participant`/`chair` member
> gains `reasoning.mode: bid` out of the box — open-floor turns get semantic
> silence. An **ungoverned** channel is unchanged (the knob is inert there). To
> keep the old numeric score gate and honour per-member `threshold` floors, pin
> `reasoning.mode: off`. Upgrade the orchestrator together with (or before) the
> agents — the resolved rung rides the wire as additive fields.

The operator-observable behaviour (the semantic-silence verdict, the
plan-threaded post, the walled trace, the reflexion opt-in, and the kill switch)
is exercised by [MT-REASON-001](../manual-tests/MT-REASON-001.md). The **reason**
a turn went silent is observable at **`reason_code`** granularity — the closed-set
code on the `agent.deliberated` audit log line and on the
`deliberation.suppressed{reason_code, mode}` metric label. The free-text
`reason_note` the model may attach egresses **once**, since v0.3.16: an
`agent.deliberation.reason_note` record at **`DEBUG`** in the agent log on each
suppressed turn
([ISSUE-0108](../issues/ISSUE-0108-reasoning-reason-note-no-operator-egress.md)).
Silent at the default `INFO` level; at `DEBUG` it is an ordinary agent-log
line — verbatim (the RFC 0018 redaction hook is a no-op in every shipped
build) and forwarded off-host with the rest when the log shipper is on,
though the orchestrator drops it (a channel turn carries no execution id), so
read it in the agent's container log. From v0.3.10 to v0.3.15 it had no egress at all (the OQ 6(a)
operator-reveal surface was cut), and the web-console reveal is still unbuilt.

### Autonomous channels — the anti-collapse cadence (v0.3.11)

The bias-to-silence above is exactly right *with a human in the loop* — but a
channel can also run **with no human at all** ([RFC 0052](../rfcs/0052-autonomous-agent-channels.md);
the operator-facing arming/convening how-to is the [autonomous channels
guide](autonomous-channels.md)). There the same think-before-you-speak pressure
has a failure mode: every persona reasons "the others can cover this", all stay
silent, and an unattended discussion dies to a near-empty transcript. From the
**persona side**, two things are worth knowing:

- **Semantic silence is not weakened.** An autonomous channel does **not** lower
  your silence threshold — a turn with nothing to add still ends in silence *with
  a reason*, exactly as on a human channel. The keep-alive pressure works by
  giving the room something concrete to discuss, never by forcing low-value "I
  agree" turns. So a persona on an autonomous channel behaves identically to one
  on a human channel; nothing about *your* compose changes.
- **The convener carries the agenda.** One roster member is the channel's
  `autonomous.convener` (a role **distinct** from the escalation chair). It
  authors the opening turn, and — when a round **stalls** with the agenda not yet
  worked through — the orchestrator forces the convener to **advance to the next
  agenda item** (or re-pose an item the room passed on the first quiet round).
  Each agenda item draws **at most one** such convener turn and the agenda only
  moves forward, so the discussion is nudged through the whole agenda without ever
  looping on one item. When the agenda is exhausted the shipped chair escalation
  takes over and proposes synthesis-and-close.

The two forces stay cleanly separated: **bias-to-silence for human channels,
keep-alive pressure for autonomous ones**, gated on `autonomous.enabled` — a
human channel's behaviour is byte-for-byte unchanged. The persona-observable arc
(a collapse-prone roster worked through a multi-item agenda by convener pressure,
never re-inviting one item more than once) is
[MT-AUTONOMOUS-002](../manual-tests/MT-AUTONOMOUS-002.md); the cadence turns are
metered on `channel.conversation.convener_advance{outcome}`.

---

## 5. Observability (v0.2.3)

v0.2.3 ships [RFC 0018](../rfcs/0018-structured-logging-framework.md)
(structured JSON logging) and
[RFC 0019](../rfcs/0019-opentelemetry-completion.md) (OpenTelemetry
completion) together. Persona agents emit the resulting signals without
any per-agent configuration — the `observability.tracing` and
`observability.logging` modules initialise on agent startup.

- **Structured JSON logs** on a versioned schema (`schema_version: "1"`).
  Every log line from the agent tick loop, event handler, and memory
  store carries the reserved correlation IDs (`execution_id`, `agent_id`,
  `workflow_id`, `step_id`) populated from gRPC metadata, plus
  `trace_id` / `span_id` when a span is active. Set
  `PERSATRIX_LOG_FORMAT=pretty` for a human-readable console renderer
  while developing. Full schema: [docs/observability.md](../observability.md).
- **Distributed traces** across the Go orchestrator and the Python
  agent. Each tick fires an `agent.persona.tick` span; each inbound
  event fires an `agent.persona.event` span; memory operations produce
  `agent.memory.episodic.{recall,remember}` and
  `agent.memory.relationship.{lookup,update}`; LLM calls emit
  `agent.llm.call` with OTEL
  [Gen-AI semantic conventions](../observability.md#10-span-conventions-rfc-0019-pr-2)
  (`gen_ai.system`, `gen_ai.request.model`, `gen_ai.usage.*`). Open
  <http://localhost:16686> and search by tag
  `persatrix.workflow_id=<your-workflow>` to see the full trace tree.
- **`persatrix logs <execution_id>`** snapshots or tails a specific run
  — `--follow` for live SSE streaming, `--trace <trace_id>` to pull
  every record emitted under a specific trace ID across processes.
  Details in
  [docs/observability.md § 12](../observability.md#12-operations-persatrix-logs-rfc-0018-pr-6).

The signal-flow overview — log shipper, OTLP pipeline, and baggage
propagation across the gRPC boundary — is drawn in
[docs/diagrams/observability-stack.md](../diagrams/observability-stack.md).

---

## 6. Inspecting and customising the persona prompt (v0.3.0)

Every fragment that gets concatenated into a persona's system prompt lives
in a discrete file under
[`prompts/runtime/persona/sections/`](../../prompts/runtime/persona/sections/).
You can read them, diff them, swap them, or template them without touching
Python ([RFC 0022](../rfcs/0022-persona-prompt-section-templating.md)).

| Section | File | What it controls |
|---------|------|------------------|
| Identity | [`identity.md`](../../prompts/runtime/persona/sections/identity.md) | Who the persona is — name, role, title |
| Background | [`background.md`](../../prompts/runtime/persona/sections/background.md) | Persona's narrative history |
| Behavior | [`behavior.md`](../../prompts/runtime/persona/sections/behavior.md) + [`behavior-dimensions.yaml`](../../prompts/runtime/persona/sections/behavior-dimensions.yaml) | Rendering of the five-dimension `behavior` block |
| Quirks | [`quirks.md`](../../prompts/runtime/persona/sections/quirks.md) | How quirks are introduced into the prompt |
| Goals | [`goals.md`](../../prompts/runtime/persona/sections/goals.md) | How `goals.{primary,secondary,hidden}` are surfaced |
| Current state | [`current-state.md`](../../prompts/runtime/persona/sections/current-state.md) | Stamina / energy / idle state surfaced at prompt time |
| Now-anchor † | [`now-anchor.md`](../../prompts/runtime/persona/sections/now-anchor.md) | RFC 0021 Phase 1 temporal anchor — current time + last interaction |

Rows above are listed in the order the section-table loop renders them
(`_PERSONA_SECTIONS` in
[`agents/persona_runtime/prompt_assembly.py`](../../agents/persona_runtime/prompt_assembly.py)).

† **`now-anchor` lives in the same directory but is assembled outside the
section-table loop** — RFC 0021's temporal-rendering helpers load it via
`load_persona_section("now-anchor")` and splice it into the prompt directly,
so it does not appear in `_PERSONA_SECTIONS`. It is still part of the
public surface; third-party tools that re-render the prompt should treat
it the same as the other section files.

The wins:

- **Auditable** — `git log -- prompts/runtime/persona/sections/` is the
  history of every persona-prompt change since v0.3.0.
- **Diffable across versions** — promotes prompt edits out of code review
  bikeshed and into a reviewable surface.
- **Hot-swappable per persona** — alternate sections can be referenced
  per-persona in `config/agents.yaml` without re-rendering or re-deploying.

Prompt sections **are part of the public surface** — third-party tools that
inspect or override prompt assembly should pin against this directory
shape.

---

## 7. Where to go next

- **RFC 0005 — Persona Agent & Memory System**:
  [docs/rfcs/0005-persona-agent-memory.md](../rfcs/0005-persona-agent-memory.md).
  Design rationale for the tick loop, behaviour dimensions, and memory tiers.
- **RFC 0006 — Efficiency & Execution Limits**:
  [docs/rfcs/0006-efficiency-execution-limits.md](../rfcs/0006-efficiency-execution-limits.md).
  Design rationale for the three-level cascade, budget enforcement, response
  cache, and derived deadlines.
- **RFC 0016 — Human Participant & Chat Interface**:
  [docs/rfcs/0016-human-participant-chat-interface.md](../rfcs/0016-human-participant-chat-interface.md).
  Design rationale for the `Participant` Protocol, the chat REST/gRPC surface,
  and the v0.2.1 non-goals.
- **Manual tests** exercising the persona and memory surfaces:
  [docs/manual-tests/README.md](../manual-tests/README.md) — in particular the
  `MT-PERSONA-*`, `MT-MEMORY-*`, and `MT-COST-*` suites.
- **Architecture diagrams** for persona runtime and memory tier interaction:
  [docs/diagrams/persona-runtime.md](../diagrams/persona-runtime.md) and
  [docs/diagrams/memory-architecture.md](../diagrams/memory-architecture.md)
  (see [docs/diagrams/README.md](../diagrams/README.md) for the full index).
