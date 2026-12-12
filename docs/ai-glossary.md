# Persatrix AI Glossary

Canonical terminology for assistants and contributors writing or editing Persatrix
artifacts (code, docs, RFCs, PRs, reviews, plans). The terms below are the
default vocabulary; alternative phrasings should be avoided unless clarity
genuinely requires them.

This file is referenced by both `CLAUDE.md` (repo root) and
`.github/copilot-instructions.md`. Update it before introducing new terms.
Process vocabulary (scope lock, cuttable, live arc, finding, …) lives in the
[process glossary](methodology/process-glossary.md).

---

## Authoring Rules

1. **Canonical first.** Use the canonical term on first mention and in headings;
   do not silently alternate with synonyms.
2. **Expand acronyms once.** First occurrence in a document spells out
   project-specific or non-standard acronyms (e.g. "directed acyclic graph
   (DAG)"); subsequent uses may be short. Industry-standard acronyms used
   throughout this glossary — LLM, REST, gRPC, YAML, MCP, JSON, SQL — do
   not need expansion.
3. **No duplicate synonyms.** Within one response, PR description, or doc
   section, pick one term and stick with it.
4. **Keep definitions brief.** Glossary entries are reference, not tutorials —
   one or two sentences plus an example.
5. **Update before introducing.** Adding a new project term to code or docs
   requires adding it here in the same change.

---

## Terms

### Persatrix
- **Aliases:** —
- **Disallowed:** "the framework" (when ambiguous), "Persatrix.io", "the platform"
- **Definition:** The polyglot AI agent orchestration framework: Go orchestrator,
  Python agent runtime, Rust CLI, connected via gRPC and REST.
- **Example:** "Persatrix v0.3.0 introduces internal channels."

### Orchestrator
- **Aliases:** "Go orchestrator" (when contrasting with agents)
- **Disallowed:** "server", "backend", "controller", "coordinator service"
- **Definition:** The Go service in `cmd/orchestrator/` that plans, schedules,
  executes, and tracks workflows. Holds no LLM logic.
- **Example:** "The orchestrator dispatches tasks to agents over gRPC."

### Agent
- **Aliases:** —
- **Disallowed:** "bot", "worker", "actor" (when meaning agent)
- **Definition:** A Python runtime entity that performs work via an LLM and
  tools. Either a task agent or a persona agent.
- **Example:** "Each agent is registered in the orchestrator's registry."

### Task Agent
- **Aliases:** —
- **Disallowed:** "stateless agent", "simple agent", "v0.1 agent"
- **Definition:** A stateless agent that receives a task and returns a result.
  No persona, relationships, or long-term memory.
- **Example:** "`code-writer` is a task agent invoked from a workflow step."

### Persona Agent
- **Aliases:** —
- **Disallowed:** "character agent", "persona bot", "smart agent"
- **Definition:** An agent extended with persona, relationships, autonomy, and
  memory. Identified by the presence of a `persona` block in `config/agents.yaml`.
- **Example:** "`ember-owl` is a persona agent with `semi-autonomous` autonomy."

### Sub-agent
- **Aliases:** —
- **Disallowed:** "child agent", "spawned agent", "sub_agent" (in prose)
- **Definition:** An ephemeral task agent that a persona agent would spawn for
  atomic work, with no more permissions than its parent. Not in use: a spawner
  that runs one inside the agent's own process exists
  (`agents/sub_agents/spawner.py`), nothing a persona or the orchestrator does
  reaches it, and the permission rule is not built
  ([ISSUE-0285](issues/ISSUE-0285-sub-agent-permission-rule-and-delegation-timeout-are-not-built.md)).
- **Example:** "In the design, a persona spawns a sub-agent to summarize a long document."

### Workflow
- **Aliases:** —
- **Disallowed:** "pipeline", "job", "flow", "DAG" — all when meaning workflow.
  ("DAG" is fine for the *structure*; "pipeline" is fine when describing the
  planner→scheduler→executor orchestration pipeline as in RFC 0001 — just not
  as a synonym for a workflow definition.)
- **Definition:** A directed acyclic graph (DAG) of tasks defined in YAML under
  `workflows/`, run in sequence or in parallel. Conditional and looped steps are
  designed ([RFC 0007](rfcs/0007-conditional-looped-workflow-control-flow.md))
  and not built: a step's `condition` is accepted and ignored, so the step
  always runs ([ISSUE-0202](issues/ISSUE-0202-workflow-condition-and-approval-validate-then-do-nothing.md)).
  ("DAG" describes the structure of a workflow, not a synonym for the workflow itself.)
- **Example:** "The workflow fans out three review tasks before aggregation."

### Task
- **Aliases:** "step" (only inside a workflow definition)
- **Disallowed:** "job", "unit"
- **Definition:** A single unit of work assigned to an agent, with a status
  lifecycle: `pending → running → completed | failed | cancelled`.
- **Example:** "The task failed after exhausting `max_retries`."

### Tool
- **Aliases:** —
- **Disallowed:** "function", "skill" (see the **Skill** entry below — RFC 0014
  reserves "skill" for a higher-level concept), "plugin"
- **Definition:** A typed callable an agent can invoke, declared with the
  `@tool(name=...)` decorator in `agents/tools/`. The `permissions=[...]` a
  tool declares there are checked before it runs: a model's call is refused
  for an agent whose config does not grant every one. A tool can declare
  only a permission an agent's config can grant, so it cannot have one of
  its own yet. Anything finer (which path, which domain) the tool asks in
  its own body.
- **Example:** "The `file_read` tool declares the `filesystem:read` permission and checks the path itself."

### Argument Check
- **Aliases:** "argument validation"
- **Disallowed:** "schema enforcement" (it enforces a declared type only where a
  **Narrowing** asks for it)
- **Definition:** The step that reads a tool call's arguments before the tool
  runs (`agents/tools/arg_check.py`, RFC 0009 Phase 3). It refuses a call
  missing a required argument, naming one the tool does not take, or breaking a
  narrowing, and converts a lossless other form, such as `"30"` for an integer,
  to the declared one.
- **Example:** "The argument check refused `shell_exec` with `cmd` instead of
  `command`, so the tool never ran."

### Narrowing
- **Aliases:** "argument narrowing"
- **Disallowed:** —
- **Definition:** JSON Schema keywords a tool declares for one parameter with
  `@tool(narrow=...)`, added to the schema the model is offered. The
  **Argument Check** checks a narrowed parameter against that whole schema,
  its declared type included; a value of another type for an un-narrowed
  parameter is passed to the tool as sent. Not the recall tool's "narrowing
  parameters" (`channel_id`, `sender`), which filter its results.
- **Example:** "`file_read` narrows `path` to strings, since any other value
  already failed inside the tool."

### Resource Limits
- **Aliases:** "tool limits"
- **Disallowed:** —
- **Definition:** An agent's `resource_limits` block (RFC 0009 Phase 3): a CPU
  limit the kernel holds each process of a `shell_exec` command to
  (`shell_cpu_seconds`), and an output cap on what one tool call hands the
  model (`tool_output_bytes`), for every tool. Each is off until set. The
  wall-time limit on a command is `permissions.shell.max_execution_seconds`,
  which also bounds a command that starts many processes.
- **Example:** "The resource limits stopped the spinning command at 10 s of
  CPU, long before its 30-second wall time."

### Code Mode
- **Aliases:** —
- **Disallowed:** "code execution" (the script runs nothing on its own; it
  only calls tools), "sandbox" (when meaning the feature)
- **Definition:** 📋 **Proposed**
  ([RFC 0054](rfcs/0054-code-mode-tool-scripts.md), unslotted) — a setting on
  a **Persona Agent** that offers one more **Tool**, `run_code`, which takes a
  short Python script. In the script each tool the agent may call from code
  appears as a Python function; it is still a **Tool**, and each call passes
  the checks and the pre-tool **Decision Checkpoint** a direct tool call
  passes. The script runs in a restricted interpreter that reaches no file,
  network, process or environment on its own, and only its result (what it
  prints, its last line's value and a one-line footer) reaches the model. Not
  built: no agent is offered `run_code` today.
- **Example:** "With code mode on, a persona agent checked the plan against the
  leave calendar in one script and saw two lines, not two files."

### Staged Writes
- **Aliases:** —
- **Disallowed:** "transaction" (a set of writes lands whole or not at all,
  but turns get no isolation from each other)
- **Definition:** 📋 **Proposed**
  ([RFC 0055](rfcs/0055-staged-writes.md), unslotted) — a setting on a
  **Persona Agent** under which a turn's `file_write` calls go to a staging
  copy and land only when the turn ends cleanly, all of them or none; a
  failed turn's writes are dropped, and a turn whose writes cannot land
  posts none of its messages. It also binds every agent in its config file that shares
  the workspace, whose reads and writes wait for a landing. Today a turn that passes a limit
  keeps the files it wrote.
- **Example:** "With staged writes on, the turn that timed out left the
  budget and the register as they were."

### Landing
- **Aliases:** "land" (the verb)
- **Disallowed:** "commit" (when meaning this step, which is not a git
  commit), "transaction"
- **Definition:** 📋 **Proposed**
  ([RFC 0055](rfcs/0055-staged-writes.md), unslotted) — the step in which a
  turn's **Staged Writes** replace the files in the workspace, all of them
  together or none. It happens only when the turn ends cleanly; a turn whose
  writes cannot land fails and posts none of its messages. No cancellation stops a
  landing that has started. Not built.
- **Example:** "The landing was refused: another agent had changed the
  budget after the turn read it."

### Pending-Result Record
- **Aliases:** —
- **Disallowed:** "pending note" (no note tool shows, changes or prunes it)
- **Definition:** 📋 **Proposed**
  ([RFC 0054](rfcs/0054-code-mode-tool-scripts.md#c-what-comes-back-to-the-model),
  unslotted) — what a **Persona Agent**'s next turn with the same key (its
  session, principal, epoch and acting level) must be told about work its last turn could not
  report: a script whose result no model call read, or writes that landed,
  were dropped or did not land under **Staged Writes**. One per key, so a
  lower-level turn never sees a higher one's work, kept under a reserved
  note topic that
  `store_note` refuses and no recall returns, shown to that next turn as
  untrusted text and removed once a turn that carried it ends with its
  reply accepted.
  Not built.
- **Example:** "The pending-result record told the next turn that the
  script had written the plan before the timeout stopped it."

### Skill
- **Aliases:** —
- **Disallowed:** "tool" (when meaning a skill); "capability" (when meaning a
  registered skill)
- **Definition:** A first-class agent capability above the atomic tool layer:
  reasoning patterns, domain knowledge, procedural workflows, and
  meta-cognitive behaviors. Versioned and tracked in the Skill Registry.
  Reserved term — see [RFC 0014](rfcs/0014-agent-skill-registry-lifecycle.md);
  📋 Proposed, unslotted (was v0.4.0), not yet implemented. Do not use "skill" to mean
  "tool" in v0.3.0 code or docs.
- **Example:** "RFC 0014 introduces the `code-review` skill, composed from the
  `file_read` and `lint` tools."

### Permission
- **Aliases:** —
- **Disallowed:** "scope", "ACL entry", "right"
- **Definition:** A whitelisted capability granted to an agent in
  `config/agents.yaml`. The model is deny-by-default.
- **Example:** "List the domain under `network.allow` in the agent's permissions to let the `http_request` tool reach it." (That list governs `http_request` only, not a command the `shell_exec` tool runs.)

### Channel
- **Aliases:** —
- **Disallowed:** "room", "chatroom", "topic", "queue"
- **Definition:** A named internal message bus where agents publish and receive
  messages (RFC 0011). v0.3.0 channels are internal only.
- **Example:** "Agents subscribed to the `#planning` channel receive the message."

### Disposition
- **Aliases:** "respond disposition", "respond policy" (legacy)
- **Disallowed:** "respond mode", "reply trigger"
- **Definition:** A channel member's **role in the conversation** — the `respond`
  field on a membership (RFC 0030 relevance amendment): `participant` (open
  floor), `addressed` (replies only when `@`-mentioned), `observer` (never
  replies), or `chair` (a low-threshold facilitator, added v0.3.8). It declares
  *how eager* a member is; the response gate makes the per-message call. The
  reframe from the mechanical `respond_policy` trigger shipped in v0.3.7
  (`participant` / `addressed` / `observer`); the `chair` disposition followed in
  v0.3.8. The legacy `always` / `when_mentioned` / `never` values still load and
  normalize.
- **Example:** "Give the demo personas the `participant` disposition so they join
  the open floor."

### Salience Bid
- **Aliases:** "salience gate", "Tier B bid"
- **Disallowed:** "relevance gate" (that is the whole RFC 0030 Layer 3 surface;
  the bid is its Tier B), "salience wake" (the RFC 0024 *autonomy* trigger — a
  distinct concept)
- **Definition:** The cheap `fast`-model, leased call (v0.3.8, RFC 0030 Tier B) a
  `participant`/`chair` runs on an un-addressed open-floor message to decide
  *whether to speak*: "do I have something genuinely new to add that hasn't
  already been said?" It reads the in-round transcript and stays **silent**
  unless its score clears the member's **disposition threshold** — the
  no-pile-on mechanism. Bias-to-silence by default; fails closed to silence on a
  parse/lease error. Since v0.3.10 (RFC 0051) a channel where the bid runs
  defaults to `reasoning.mode: bid`: the bid returns a yes-or-no verdict with a
  reason instead of a score, and the threshold is not used; `reasoning.mode: off`
  restores the score.
- **Example:** "On the open-floor question the salience bid kept three of the
  four participants silent — only the one with something new spoke."

### Disposition Threshold
- **Aliases:** "salience threshold", "the `threshold` field"
- **Disallowed:** "salience-wake threshold" (RFC 0024 autonomy), "min_score"
  (the recall relevance floor — a different gate)
- **Definition:** The per-member salience-score floor (`[0, 1]`) the **salience
  bid** must clear to speak (v0.3.8). **Unset → bias-to-silence** (only a decisive
  score speaks); a `chair` defaults to a low value so it clears readily. A
  threshold on a non-open-floor disposition is a config error. Read only under
  `reasoning.mode: off`; the default `bid` rung ignores it (RFC 0051 OQ 7).
- **Example:** "Lower the chair's disposition threshold so it facilitates more
  actively."

### Chair
- **Aliases:** "chair disposition", "facilitator"
- **Disallowed:** "moderator" (the unslotted Layer 5 role that can *close* a
  conversation — the chair's deferred active half), "admin", "owner"
- **Definition:** A channel **disposition** (v0.3.8): a `participant` with a low
  **disposition threshold**, so it clears the **salience bid** readily and keeps a
  discussion moving. In v0.3.8 a chair is a *facilitator only* — it **cannot**
  close, wrap up, or terminate an interaction (that is the Layer 5 moderator,
  unslotted). Convergence comes from the governance layers, not the chair.
  Under the default `reasoning.mode: bid` the threshold is not read, so a chair
  acts as a plain `participant`.
  **v0.3.11 (RFC 0052 §D)** adds one bounded exception on *autonomous* channels:
  when a bounded close fires, the **escalation chair** authors the goal-directed
  [Closing Synthesis](#closing-synthesis) (its [Synthesis Turn](#synthesis-turn))
  as the discussion's final message — but the **orchestrator** still runs the
  close on that reply (CE4: the chair proposes, it does not close), so the
  "cannot close/terminate" rule holds for the close *act* and for human channels.
- **Example:** "Mark the lead persona as `chair` so it nudges the brainstorm
  along without dominating it."

### Channel Bridge
- **Aliases:** —
- **Disallowed:** "bridge" (when ambiguous with **MCP Bridge**), "connector",
  "adapter" (when meaning channel bridge), "integration"
- **Definition:** A v0.5.0 component that connects an internal channel to an
  external service (Slack, Discord, email, Telegram). Always qualified as
  "channel bridge" to disambiguate from **MCP Bridge** (a separate component,
  also not built yet — see below).
- **Example:** "The Slack channel bridge mirrors `#ops` into a Slack workspace."

### MCP Bridge
- **Aliases:** —
- **Disallowed:** "bridge" (unqualified, when meaning the MCP integration);
  "MCP connector"
- **Definition:** 📋 **Planned** — the component that will let agents use tools
  from external Model Context Protocol (MCP) servers, configured in
  `config/mcp-servers.yaml` (design:
  [orchestration spec §5.2](ai-agents-orchestration-spec.md#52-mcp-model-context-protocol-support);
  ROADMAP: unslotted with RFC 0010, [v0.4.0](../ROADMAP.md#what-ships-in-v040)). Nothing connects
  to an MCP server today: [`agents/tools/mcp_bridge.py`](../agents/tools/mcp_bridge.py)
  and [`internal/mcp/mcp.go`](../internal/mcp/mcp.go) are TODO placeholders,
  nothing reads the config file, and an `mcp:` entry in an agent's `tools`
  list gives that agent no tools. Distinct from **Channel Bridge** above.
- **Example:** "When the MCP bridge ships, agents that list `mcp:github` will
  get the GitHub MCP server's tools; today they get none."

### Message Bus
- **Aliases:** —
- **Disallowed:** "event bus", "broker", "pub/sub"
- **Definition:** The communication backbone for structured messages between
  the orchestrator and agents (request, response, event, delegation).
- **Example:** "Delegation messages travel over the message bus."

### Memory
- **Aliases:** —
- **Disallowed:** "store", "history", "context cache"
- **Definition:** Persona-agent state with three tiers: **episodic**
  (interaction events), **relationship** (whom the agent has dealt with, how
  often, and who each person is), and
  **working** (in-context scratch memory). See RFC 0008. The **working** tier
  here is the in-RAM bridged scratch tier (see also `Scratchpad (memory tier)`),
  *not* the live in-channel transcript the persona runtime feeds the LLM each
  turn — the latter is the `Conversation Window` and rides the LLM `messages`
  array, not a memory tier.
- **Example:** "Conversation summaries are written to episodic memory via
  `EpisodicMemory.store_episode` in `agents/memory/episodic.py`."

### Conversation Window
- **Aliases:** —
- **Disallowed:** "conversational working memory", "transcript window",
  "in-conversation memory", "in-progress conversation memory" (all when
  meaning the live `messages`-array transcript)
- **Definition:** The last N turns of the current channel reconstructed from
  the channel store on every persona turn and rendered into the LLM
  `messages` array (peer turns → `role="user"`, the persona's own turns →
  `role="assistant"`). Owned by `agents/persona_runtime/conversation_window.py`
  (introduced by [RFC 0034](rfcs/0034-persona-conversational-working-memory.md)).
  Distinct from the working-memory tier under `Memory`: the Conversation
  Window is not persisted as a tier and does not consume the system-prompt
  memory budget ([RFC 0017](rfcs/0017-persona-memory-injection-budget.md)).
- **Example:** "The Conversation Window holds the last 20 turns; episode
  summaries continue to ride the system prompt."

### Episode
- **Aliases:** —
- **Disallowed:** "memory entry", "log entry", "history record"
- **Definition:** A persisted record of a past interaction, stored in the
  agent's SQLite episodic memory database (`agents/memory/episodic.py`) with
  summary, participants, importance, and timestamps. Today, one episode is
  written per event-handler invocation; [RFC 0020](rfcs/0020-interaction-lifecycle.md)
  (📋 Proposed for v0.3.0) refines this to one episode per closed interaction.
- **Example:** "The agent recalls three relevant episodes when a similar
  question recurs."

### Agent Time
- **Aliases:** —
- **Disallowed:** "story time" (for the mechanism; EXP-001's story date is one use of it)
- **Definition:** The time an agent process lives on, read through
  `agent_now()` in [`agents/clock.py`](../agents/clock.py). It is real time
  unless `PERSATRIX_CLOCK_START` shifts it: then it starts at that instant and
  moves with the real clock. `PERSATRIX_CLOCK_ANCHOR` names the real moment
  that start belongs to, so a restart carrying the same pair resumes the
  clock instead of starting it again. Memory stamps, recency, the now-anchor
  line and new events read it; timestamps from the orchestrator are moved
  into it, and at boot a message sent before the anchor is not replayed.
  Timers, deadlines and telemetry stay on real time.
- **Example:** "With `PERSATRIX_CLOCK_START=2036-10-06T10:00:00+00:00`, a
  note written a minute after startup is stamped 10:01 on 6 October 2036."

### Call Log
- **Aliases:** —
- **Disallowed:** "cost ledger", "spend log" (the orchestrator's ledger prices calls; the call log only records them)
- **Definition:** A file an agent appends one JSON line to for every model
  call, failed ones included, when `PERSATRIX_CALL_LOG` names it
  ([`agents/call_log.py`](../agents/call_log.py)). Each line holds the
  labels from `PERSATRIX_CALL_TAGS`, the agent's ID, the call's purpose
  (turn, bid, critic, revise, summary or compress, named by the code that
  makes the call), the start in real time, the model and the token counts,
  cache writes and reads apart, and the SHA-256 of the
  [prompt prefix](#prompt-prefix) the call carried, if any. Without the
  setting nothing is written; a process serving many runs in turn names the
  file and tags per block of calls instead.
- **Example:** "EXP-001 gives every adviser the same call log, tagged with
  the arm and meeting, and prices each line with its fixed table."

### Prompt Prefix
- **Aliases:** "cached prefix"
- **Disallowed:** "memory" (the agent recalls nothing; an operator supplies the text)
- **Definition:** Text an operator gives a persona agent in the file
  `PERSATRIX_PROMPT_PREFIX` names
  ([`agents/prompt_prefix.py`](../agents/prompt_prefix.py)). Every call of
  the persona's turn carries it at the front of its prompt, marked for the
  provider's prompt cache. The turn is the one prompt recalled memory
  reaches, so no bid, summary or critic call carries it; besides the turn,
  only a [prefix keep-alive](#prefix-keep-alive) does. Calls that carry
  the same prefix after the same tools share one cache entry: the first
  writes it and later ones read it, at a fraction of the input price. A
  provider that cannot cache gets the same words at the front of the system
  prompt. Without the setting there is no prefix.
- **Example:** "EXP-001's arm D′ has no memory; its advisers' prompt prefix
  is the full transcripts of the series' earlier meetings."

### Request Settings
- **Aliases:** none
- **Disallowed:** "model options" (they belong to an alias, not a model)
- **Definition:** The keys of a model alias's `provider_config` that a
  provider applies to every request it sends through that alias: how much
  the model thinks (`effort`, `thinking`, `reasoning_effort`,
  `thinking_level`) and whether the prompt goes to the provider's cache
  (`prompt_cache`). `LLMClient` hands them over per call, so a lane alias
  (the `fast` bid, the `summarizer` close) that rides the provider built
  for an agent's own alias still gets its own
  ([model request settings guide](guides/model-request-settings.md)).
- **Example:** "The anthropic demo's `quality` alias sets `effort: low`, so
  Claude Sonnet 5.5 skips thinking on simple turns; the `fast` bids it
  rides with set nothing, so Haiku gets no effort it would reject."

### Prefix Keep-Alive
- **Aliases:** "keep-alive" (where the prefix is clear)
- **Disallowed:** "heartbeat", "ping" (it is a model call, logged and priced)
- **Definition:** A model call that keeps a [prompt prefix](#prompt-prefix)'s
  cache entry alive through a quiet spell
  ([`agents/prefix_keepalive.py`](../agents/prefix_keepalive.py)). The
  provider keeps an entry five minutes after the last call that used it
  began. When `PERSATRIX_PROMPT_PREFIX_KEEPALIVE` names a number of seconds
  and the [call log](#call-log) shows no call has carried the prefix for that
  long, the process sends one that offers the turn's tools, carries the
  prefix and asks for no output: the provider reads the entry, writes
  nothing and answers nothing. The call log names its purpose `keepalive`.
- **Example:** "In EXP-001's arm D′ the chair alone keeps the prefix alive,
  so the memo after a 600-second idle close still reads the transcripts from
  the cache."

### Trust Level
- **Aliases:** "trust score"
- **Disallowed:** "rapport", "affinity", "reputation"
- **Definition:** Retired on 2026-12-05
  ([ISSUE-0291](issues/ISSUE-0291-trust-score-is-seeded-and-stored-and-the-runtime-never-changes-it.md)).
  It was a number from 0.0 to 1.0 that a persona agent kept for each peer on
  a row of its relationship memory, seeded from a `relationships` block in
  `config/agents.yaml`. Nothing in a deployment ever changed it, so the seed,
  the prompt line that showed it and its configuration keys were removed. The
  entry stays because the records of that decision link to it. Use the term
  only for what was retired: no current feature has a trust level.
- **Example:** "Before the trust level was retired, a persona's prompt could
  show a `Trust:` line for a seeded peer."

### Persona
- **Aliases:** —
- **Disallowed:** "character", "profile", "identity block"
- **Definition:** The YAML block on a persona agent describing background,
  personality, goals, and knowledge.
- **Example:** "The persona's `goals.primary` field anchors long-running behavior."

### Autonomy Level
- **Aliases:** —
- **Disallowed:** "agency level", "freedom level"
- **Definition:** One of `passive`, `reactive`, `semi-autonomous`, `autonomous`,
  `supervisor`. Controls what the agent may initiate without approval.
- **Example:** "A `semi-autonomous` agent may delegate but needs approval for external comms."

### Registry
- **Aliases:** "agent registry"
- **Disallowed:** "directory", "catalog"
- **Definition:** The orchestrator component (`internal/registry/`) that loads
  and indexes agent definitions from `config/agents.yaml`.
- **Example:** "The registry rejects agents with duplicate IDs."

### Planner
- **Aliases:** —
- **Disallowed:** "decomposer", "task splitter"
- **Definition:** The orchestrator subsystem (`internal/planner/`) that
  decomposes a goal or workflow into a task graph.
- **Example:** "The planner expands template variables before scheduling."

### Scheduler
- **Aliases:** —
- **Disallowed:** "dispatcher", "queue manager"
- **Definition:** The orchestrator subsystem (`internal/scheduler/`) that
  orders task execution and enforces concurrency limits.
- **Example:** "The scheduler runs fan-out branches in parallel."

### Executor
- **Aliases:** —
- **Disallowed:** "runner", "task runner"
- **Definition:** The orchestrator subsystem (`internal/executor/`) that
  invokes agents over gRPC and applies resilience policies.
- **Example:** "The executor retries the task on transient gRPC errors."

### Cost Tracking
- **Aliases:** "cost"
- **Disallowed:** "billing", "metering" (when meaning cost tracking),
  "spend tracker"
- **Definition:** Per-task and per-agent token and dollar accounting under
  `internal/cost/`, with budgets defined in `config/optimization.yaml`.
- **Example:** "The cost tracker halts the workflow when the daily budget is exceeded."

### Telemetry
- **Aliases:** "observability" (when speaking broadly), "structured logging"
  (when scoped to RFC 0018 — the Structured Logging Framework)
- **Disallowed:** "metrics" (when meaning the full pipeline), "logging"
  (when meaning the full pipeline)
- **Definition:** Structured logs, metrics, and traces emitted via OpenTelemetry
  (RFC 0018, RFC 0019). See `docs/observability.md`.
- **Example:** "Channel delivery latency is exported via the telemetry pipeline."

### CLI
- **Aliases:** "Rust CLI", "`persatrix` CLI"
- **Disallowed:** "command-line tool" (in code/docs prose), "client"
- **Definition:** The Rust binary in `cli/` that wraps REST calls. Holds no
  business logic.
- **Example:** "`persatrix chat` opens a human chat session via the REST API."

### RFC
- **Aliases:** —
- **Disallowed:** "design doc" (use only for non-RFC design notes), "proposal"
- **Definition:** A numbered design document under `docs/rfcs/` following
  `RFC_TEMPLATE.md`. Status moves through `📋 Proposed → 🚧 In Progress → ✅ Implemented`.
- **Example:** "RFC 0011 specifies the channel model."

### PR Plan
- **Aliases:** —
- **Disallowed:** "PR breakdown", "implementation plan"
- **Definition:** A companion document `docs/rfcs/NNNN-pr-plan.md` that splits
  an RFC into PR-sized units with checklists.
- **Example:** "Mark the matching PR plan checkbox when the PR merges."

### Optimization Profile
- **Aliases:** —
- **Disallowed:** "model config", "routing config"
- **Definition:** A named entry in `config/optimization.yaml` defining model
  routing, caching policy, and budget caps.
- **Example:** "The `cheap-summary` profile routes to Haiku with aggressive caching."

### Agent ID
- **Aliases:** —
- **Disallowed:** "agent name" (when meaning the ID), "slug"
- **Definition:** A stable identifier matching `^[a-z0-9][a-z0-9-]*[a-z0-9]$`,
  unique across `config/agents.yaml`.
- **Example:** "Use the agent ID `ember-owl`, not the display name `Ember Owl`."

### Agent Token
- **Aliases:** —
- **Disallowed:** "capability token" (RFC 0009 §B's first design, which also
  listed what the agent may do), "bearer token" (`Authorization: Bearer`
  carries account sessions)
- **Definition:** A signed token the orchestrator issues to one agent, naming
  its **Agent ID**, which the agent shows on its calls to the orchestrator so
  the orchestrator knows which agent is calling (RFC 0009 Phase 4,
  `internal/security/agent_token.go`). It lives 24 hours, registering again
  replaces it, and it can be revoked; an orchestrator restart makes every
  earlier one invalid. Not an **Approval Token**, which releases one held
  action.
- **Example:** "After the orchestrator restarted, the persona's agent token was
  refused, so the persona registered again and got a new one."

### Fleet Enrollment Secret
- **Aliases:** "enrollment secret"
- **Disallowed:** "registration token", "agent password", "API key"
- **Definition:** The shared secret an operator sets on the orchestrator
  (`SECURITY_ENROLLMENT_SECRET`) and gives every agent, which an agent shows
  in the `X-Enrollment-Secret` header when it registers, the one call that
  cannot show an **Agent Token** because it is the call that issues one (RFC
  0009 Phase 4, `internal/server/agent_enrollment.go`). A wrong one is
  refused. One secret serves the whole fleet, so whoever holds it can
  register under any **Agent ID**; registering again from another address is
  audited.
- **Example:** "Set the fleet enrollment secret on the orchestrator and on
  every agent before you turn auth on."

### Allowed Host
- **Aliases:** "expected host name" (the wording of the refusal)
- **Disallowed:** "trusted host", "whitelisted host", "CORS origin"
- **Definition:** A host name or IP address the orchestrator's REST API and
  web console answer to. A request whose `Host` header carries any other name
  is refused with `403`, whether sign-in is on or off, on every route but
  `/healthz` (`auth.allowed_hosts` in `config/security.yaml`,
  `internal/server/request_origin.go`). The default is `localhost`,
  `127.0.0.1` and `[::1]`; the compose stack adds `orchestrator` with
  `--http-extra-allowed-hosts`. It stops a web page whose own name was
  re-pointed at the orchestrator (DNS rebinding), not a client that is not a
  browser. See [where a request may come from](guides/request-origin-checks.md).
- **Example:** "The agents could not register under the new service name
  until it was added as an allowed host."

### Participant ID
- **Aliases:** —
- **Disallowed:** "user id" (when meaning a channel participant), "member id"
- **Definition:** The identifier of a channel participant — either an **Agent
  ID** or the id of a person, such as `alice`. One rule holds for both:
  `^[a-z0-9][a-z0-9-]*[a-z0-9]$`, that is lowercase letters, digits and
  hyphens, at least two characters, starting and ending with a letter or
  digit. It is the **Agent ID** pattern, and the channel store, the channel
  schema, the accounts and the agents hold the same one. Until
  [ISSUE-0209](issues/ISSUE-0209-participant-id-rule-differs-between-go-and-python.md)
  was fixed, the channel store and schema took a looser shape (`User_1`),
  which no persona answered. A member stored in that time still loads and
  can be read, and cannot post.
- **Example:** "The membership row carries both the agent's `Participant ID`
  `code-writer` and the human user's `Participant ID` `alice`."

### Channel Type
- **Aliases:** —
- **Disallowed:** "channel kind", "channel category"
- **Definition:** The fixed vocabulary `group | dm | thread` used by the
  channel store (RFC 0011) to classify rows in the `channels` table:
  - **group** — user-declared, named, multi-participant; subject to the
    global `max_channels` cap.
  - **dm** — auto-created direct message between exactly two participants;
    canonical id is `dm:<a>:<b>` with `<a> < <b>` lexicographically.
  - **thread** — reply chain anchored to a parent message id; cascade-prunes
    when the parent is pruned.
- **Example:** "The Channel Type `dm` is exempt from the named-group cap."

### ChannelMessageEvent
- **Aliases:** —
- **Disallowed:** "channel event", "channel msg" (when meaning the wire type)
- **Definition:** The protobuf message defined in
  [`proto/task.proto`](../proto/task.proto) that carries a single channel
  publish from the orchestrator to one subscribed agent over the
  `AgentService.ReceiveChannelMessage` RPC (RFC 0011 §C). Field shape:
  `message_id`, `channel_id`, `channel_type` (`group | dm | thread`,
  duplicated from the `channel_id` prefix for log/metric ergonomics — the
  orchestrator MUST validate agreement on publish), `sender_id`, `content`,
  `timestamp` (RFC 3339), `thread_id` (empty string when not a reply),
  `mentions`. Introduced in v0.3.0 (PR #246).
- **Example:** "Each `ChannelMessageEvent` carries the `channel_type` so
  observability counters need not parse the `channel_id` prefix."

### TaskAck
- **Aliases:** —
- **Disallowed:** "ack", "delivery ack" (when meaning the wire type)
- **Definition:** The minimal protobuf ack message
  (`{ bool success, string error_message }`) defined in
  [`proto/task.proto`](../proto/task.proto) and returned by fire-and-acknowledge
  RPCs such as `AgentService.ReceiveChannelMessage`. v0.3.0 uses
  at-most-once delivery semantics: `success=false` signals the agent
  rejected or could not process the event and the orchestrator does **not**
  retry in this release. Introduced in v0.3.0 (PR #246).
- **Example:** "The PR-3 stub returns `TaskAck(success=False)` so the wire
  format is exercised without falsely claiming delivery."

### ReceiveChannelMessage
- **Aliases:** —
- **Disallowed:** "deliver channel message" (when meaning the RPC),
  "channel deliver"
- **Definition:** The `AgentService` gRPC RPC defined in
  [`proto/task.proto`](../proto/task.proto) that the orchestrator calls to
  hand a `ChannelMessageEvent` to one subscribed agent and receive a
  `TaskAck`. Stub-only in PR #246 (RFC 0011 PR 3); the real handler —
  constructing an `AgentEvent(event_type=CHANNEL_MESSAGE)` and dispatching
  through `EventDispatcher` — lands in RFC 0011 PR 4 alongside the
  orchestrator-side `DispatchChannelMessage` action.
- **Example:** "Each subscriber on a publish receives one
  `ReceiveChannelMessage` invocation."

### Respond Policy
- **Aliases:** —
- **Disallowed:** "response mode", "trigger mode"
- **Definition:** Per-membership delivery hint stored on the
  `memberships.respond_policy` column (RFC 0011 §A). Values:
  `when_mentioned` (default), `always`, `never`. Persisted at the channel
  store; the dispatch layer consults it when deciding whether to wake a
  member on a publish. **DM channels bypass the policy** for the
  synchronous-reply façade described under "Chat-as-DM" — see
  [RFC 0011 amendment](rfcs/0011-amendment-chat-as-dm.md).
- **Example:** "Setting `respond_policy: never` on the audit-log channel
  membership silences the agent without removing visibility."

### Chat-as-DM
- **Aliases:** "chat-as-DM unification" (long form on first mention).
- **Disallowed:** "chat channel" (ambiguous — could mean group),
  "DM-chat bridge".
- **Definition:** v0.3.0 unification ([RFC 0011 amendment](rfcs/0011-amendment-chat-as-dm.md), amending RFC 0016)
  modelling every user–agent chat as a `dm` channel
  (`dm:<a>:<b>`, IDs sorted) in the channel store. The
  `POST /api/v1/agents/{id}/chat` REST endpoint and the `persatrix chat`
  REPL are preserved as synchronous-reply façades — they publish on the
  DM channel, await the `SEND_CHANNEL_MESSAGE` reply to that message there
  (the reply names it in its `in_reply_to` metadata), and return it
  to the caller. Eliminates the parallel chat transport that v0.2.1
  introduced and is the reason `EventType.MESSAGE_RECEIVED` /
  `ActionType.SEND_MESSAGE` were renamed (not just superseded) to
  `CHANNEL_MESSAGE` / `SEND_CHANNEL_MESSAGE` in PR 4a-ii-α
  (RFC 0011, v0.3.0). The chat-as-DM façade landed in PR 4a-ii-β-2; the
  `SendChatMessage` RPC is now unused
  ([ISSUE-0035](issues/ISSUE-0035-chat-executor-dead-but-wired-cleanup.md)).
- **Example:** "Under chat-as-DM, the chat REST handler is a thin
  publish-and-await wrapper over `ChannelRouter.Publish` — no separate
  ingest path."

### Persona Nickname
- **Aliases:** —
- **Disallowed:** "persona ID" (when meaning the nickname), "human name"
- **Definition:** A nickname-style two-word identifier (e.g. `ember-owl`).
  Generated via `make generate-persona-nickname COUNT=5`.
- **Example:** "Persona agents must use nicknames, not human-like names."

### Claude Code
- **Aliases:** —
- **Disallowed:** "Claude" (when meaning the assistant), "Anthropic CLI"
- **Definition:** Anthropic's CLI assistant. Configured via the repo-root `CLAUDE.md`, which imports `.github/copilot-instructions.md`, and a short `CLAUDE.md` in `agents/`, `tests/`, `evaluators/`, `internal/`, `cmd/` and `cli/`, which imports that folder's Python, Go or Rust rules from `.github/instructions/`.
- **Example:** "Claude Code follows the response-style rules in CLAUDE.md."

### Copilot
- **Aliases:** "GitHub Copilot"
- **Disallowed:** "the assistant" (when ambiguous), "AI pair"
- **Definition:** GitHub's assistant. Configured via `.github/copilot-instructions.md`.
- **Example:** "Copilot reads the same project guidelines as Claude Code."

## Storage Architecture Roadmap

Terms introduced by [docs/storage-architecture-roadmap.md](storage-architecture-roadmap.md). Glossary entries are stable; per-tier names (Scratchpad, Bonds, etc.) become physical store names when SA-1's RFC adopts them.

### Personal/Society Storage Boundary
- **Aliases:** "the storage split", "personal/society split"
- **Disallowed:** "agent/world split", "private/shared boundary"
- **Definition:** The architectural rule that data with one logical writer and one logical owner (a single agent's memory) lives in per-agent SQLite, while data requiring cross-agent consistency or external query (the *society state*) lives in shared Postgres. Established by [storage-architecture-roadmap.md](storage-architecture-roadmap.md) (SA-1). In v0.4.0 the society state is a set of society tables in the SQLite channels store, not Postgres ([RFC 0029's 2026-10-20 amendment](rfcs/0029-personal-society-storage-split.md#amendment-2026-10-20--v040s-society-backend)).
- **Example:** "Channel messages cross the personal/society storage boundary; per-agent episodes do not."

### Society State
- **Aliases:** —
- **Disallowed:** "shared state", "global state", "world state"
- **Definition:** Cross-agent persistent state that no single agent owns: channels, org topology, decision audit, HITL approvals, shared facts, procedural patterns, the audit chain. Backed by Postgres in the SA-1 target picture. Distinct from a single agent's personal memory.
- **Example:** "The organization graph is society state; in v0.4.0 it lives in the society tables, not in a persona's memory."

### Society Store
- **Aliases:** —
- **Disallowed:** "society database", "shared store"
- **Definition:** The orchestrator component that reads and writes v0.4.0's *society state*: the organization graph and its version, the pending approvals, and the key that signs them. It keeps them in the society tables of the SQLite channels store and runs on that store's own connection, never one of its own (`internal/society`, [RFC 0029 Phase 3](rfcs/0029-phase3-pr-plan.md)). A change that spans several of those tables, such as an approval and the organization change it releases, runs in its one transaction call, so both commit or neither does.
- **Example:** "RFC 0012's graph change commits with its approval through the society store's transaction call."

### Vectors-as-Accelerator-Only
- **Aliases:** —
- **Disallowed:** "vectors as primary store", "vector-first recall"
- **Definition:** The policy that vector indexes never own facts; they are recall accelerators on top of structured stores that already hold the truth. If a fact only exists as a high-similarity hit, it does not exist. Established by [storage-architecture-roadmap.md](storage-architecture-roadmap.md) (SA-3); enforced via `MemoryStore.recall_by_similarity()` returning row IDs only.
- **Example:** "RFC 0024 is vectors-as-accelerator-only: deletions in `facts.db` are authoritative; the vector index is purged on next rebuild."

### Scratchpad (memory tier)
- **Aliases:** —
- **Disallowed:** "working memory" (when meaning the bridged tier; see Memory),
  "conversational working memory" (which means the live `messages`-array
  transcript — see `Conversation Window`)
- **Definition:** The proposed v0.4 successor name for the working-memory tier: volatile in-RAM context with a small SQLite snapshot that bridges across exactly one prior interaction-close boundary. Replaces today's purely-volatile working memory ([memory-quality-roadmap.md §B](memory-quality-roadmap.md#b-continuity-bridge-across-interaction-close)). Tracked as SA-2.
- **Example:** "The Scratchpad survives interaction close once; after the next close it is overwritten."

### Bonds (memory tier)
- **Aliases:** —
- **Disallowed:** "relationship table" (when meaning the tier), "rapport store"
- **Definition:** The proposed v0.4 successor name for the relationship-memory tier: per-pair interaction history and identity (the [storage architecture roadmap](storage-architecture-roadmap.md) proposed it as "per-pair trust + texture", before the trust score was retired). Renamed from "relationship" to avoid collision with the relational *database*. Tracked as SA-2.
- **Example:** "Each direct-message conversation that closes adds one interaction to Bonds."

### Procedural Memory
- **Aliases:** —
- **Disallowed:** "skill memory" (when meaning the tier; see Skill)
- **Definition:** A society-shared memory tier holding extracted patterns of *how to do things*, populated by [RFC 0015](rfcs/0015-process-automation-pattern-extraction.md). Distinct from declarative facts and from skills in the Skill Registry; the open question of whether it collapses into RFC 0014's catalogue is tracked in SA-2 ([storage-architecture-roadmap.md OQ #5](storage-architecture-roadmap.md#open-questions)).
- **Example:** "Procedural memory holds the recipe for `triage-a-bug-report`; skills register the tool capability that runs it."

### Commitment
- **Aliases:** —
- **Disallowed:** "reminder" (when meaning the stored promise; a reminder is RFC 0021 Phase 3's event), "todo"
- **Definition:** A persona's own promise to do something by a due time, kept as a `kind = 'commitment'` row of the `commitments` table in its memory store ([RFC 0021](rfcs/0021-persona-temporal-awareness.md) §F, migration v20), with a state: `open`, then `fulfilled`, `missed` or `cancelled`. Distinct from a note, which has no due time, and from a Directive.
- **Example:** "'I'll send Bob the notes on Friday' becomes an open commitment due Friday, to `bob`."

### Directive
- **Aliases:** —
- **Disallowed:** "command", "order"
- **Definition:** An instruction another member of an organization gives a persona, kept with its provenance ([RFC 0012](rfcs/0012-protocols-organizations.md) §E's cross-context influence record) as a `kind = 'directive'` row of the same `commitments` table, with a directive status (`pending`, then `accepted`, `adapted`, `refused` and so on) in place of a commitment's state.
- **Example:** "Alice's 'do not post the launch date in #general' is stored as a pending directive with issuer `alice`."

## RFC 0008 — Context Budget & Packaging

Terms introduced by [RFC 0008](rfcs/0008-agent-memory-context-optimization.md)
PR 1 (orchestrator-side context-budget allocator + per-step packaging
foundation).

### Context Budget Total
- **Aliases:** "workflow context budget"
- **Disallowed:** "context cap", "global token budget"
- **Definition:** Workflow-level token ceiling (`workflow.context_budget_total`
  in YAML; `WorkflowDefinition.ContextBudgetTotal` in Go) that opts the
  workflow into per-step context packaging. When `0` (the default), packaging
  is disabled and steps receive the raw outputs map verbatim (legacy
  passthrough). Required whenever any step sets `context_budget`.
- **Example:** "The workflow declares `context_budget_total: 6000`, so each
  step receives a `_context_package` payload."

### Context Package
- **Aliases:** —
- **Disallowed:** "context bundle", "prompt package"
- **Definition:** The per-step JSON payload (versioned, frozen at `version: 1`)
  attached to `TaskRequest.context` under the reserved key
  `_context_package`. Carries the admitted step outputs, pinned sections,
  budget allocation, and packager metrics. Produced by the
  `internal/executor/packaging.Packager`.
- **Example:** "The agent reads `_context_package.step_outputs` to hydrate
  prompt context."

### Packager
- **Aliases:** —
- **Disallowed:** "context builder", "context assembler"
- **Definition:** The `internal/executor/packaging.Packager` component that
  assembles a `Package` from candidates under a token budget using a greedy
  knapsack over `RelevanceScorer` density.
- **Example:** "The packager admits the highest-density candidates first."

### Relevance Scorer
- **Aliases:** —
- **Disallowed:** "ranker", "relevance ranker"
- **Definition:** The `RelevanceScorer` interface in
  `internal/executor/packaging` that returns a `[0.0, 1.0]` relevance score
  for a `Candidate` given a `QueryContext`. Default implementation is
  `HeuristicScorer` (importance + dependency proximity + token-overlap).
- **Example:** "A future embedding-backed relevance scorer will replace the
  heuristic default."

### Pinned Section
- **Aliases:** —
- **Disallowed:** "must-include section", "anchor section"
- **Definition:** A `Candidate` with `Pinned: true` that is admitted to the
  package even when its tokens exceed the remaining budget; over-budget
  pinned admission surfaces the `pinned_overflow` warning in
  `Package.Metrics.Warnings`.
- **Example:** "System-instruction sections are marked as pinned sections."

### Extractive Truncation
- **Aliases:** —
- **Disallowed:** "summarisation", "compression" (when meaning the v0.3
  Phase-1 mechanism)
- **Definition:** RFC 0008 Phase 1's truncation mode: candidates are admitted
  whole or dropped whole — no per-section summarisation. Compression is
  expressed as the ratio of total non-pinned tokens to admitted tokens.
- **Example:** "Phase 1 ships extractive truncation; semantic summarisation
  arrives in Phase 2."

### High Compression Ratio
- **Aliases:** —
- **Disallowed:** "high compression"
- **Definition:** A `Package.Metrics.CompressionRatio` at or above
  `HighCompressionRatioThreshold` (4.0). Surfaces the
  `high_compression_ratio` warning so operators can detect workloads that
  are dropping a large share of their candidates.
- **Example:** "The dispatch logged `high_compression_ratio` because 80% of
  outputs were dropped."

### Extreme Compression Cap
- **Aliases:** —
- **Disallowed:** "compression ceiling"
- **Definition:** The `ExtremeCompressionCap` constant (10.0) that caps
  `Package.Metrics.CompressionRatio` and doubles as the sentinel emitted
  with the `extreme_compression_capped` warning when all non-pinned
  candidates are dropped or the raw ratio would exceed the cap.
- **Example:** "When every non-pinned candidate is dropped the package
  emits the extreme compression cap."

## RFC 0008 — MemoryFacade (PR 2)

Terms introduced by [RFC 0008](rfcs/0008-agent-memory-context-optimization.md)
PR 2 (Python-side `MemoryFacade` for task agents).

### MemoryFacade
- **Aliases:** —
- **Disallowed:** "memory manager", "memory context" (when meaning the facade
  class)
- **Definition:** The `agents.memory.facade.MemoryFacade` class that provides
  a stable, tier-agnostic memory API for task agents (RFC 0008 §B). Wraps
  the underlying `EpisodicMemory` tier and exposes `retrieve_relevant`,
  `store_observation`, `store_procedure`, `list_candidates`, and `compress`.
  Lifecycle is per-process: one instance per task-agent process, shared
  across concurrent gRPC calls.
- **Example:** "The task agent calls `MemoryFacade.retrieve_relevant(query,
  limit=5)` to hydrate its LLM prompt with relevant past observations."

### MemoryEntry
- **Aliases:** —
- **Disallowed:** "memory record", "episode" (when meaning the facade
  projection)
- **Definition:** A frozen dataclass (`agents.memory.facade.MemoryEntry`)
  returned by `MemoryFacade.retrieve_relevant`. Tier-agnostic projection of
  an underlying episode with fields `id`, `content`, `importance`, `tags`,
  `created_at`, `score`, and `scope`. Callers must not depend on the
  underlying storage tier.
- **Example:** "Each `MemoryEntry.score` is the FTS5 relevance score from
  `EpisodicMemory.recall`, normalised to `[0, 1]`."

### CompressedView
- **Aliases:** —
- **Disallowed:** "compressed context", "memory summary" (when meaning the
  dataclass)
- **Definition:** A frozen dataclass (`agents.memory.facade.CompressedView`)
  returned by `MemoryFacade.compress`. Carries `summary` (extractive
  concatenation of admitted entries in Phase 2; abstractive in PR 5),
  `entries_dropped`, `tokens_before`, and `tokens_after`. Required by
  RFC 0020 PR 4's summarize-on-close path.
- **Example:** "RFC 0020's `InteractionTracker` calls `facade.compress(
  entries, target_tokens=1000)` and stores `CompressedView.summary` as the
  interaction summary."

### Candidate (facade)
- **Aliases:** —
- **Disallowed:** "packaging candidate" (when meaning the Python facade type;
  use "packaging candidate" only for the Go `executor/packaging.Candidate`)
- **Definition:** A frozen dataclass (`agents.memory.facade.Candidate`) for
  agent-side context-package admission (RFC 0008 §B, `list_candidates`).
  Phase 2 stub returns `[]`; populated in PR 5 when the agent-side
  candidate-listing API integrates with the orchestrator-side packaging
  pipeline.
- **Example:** "In PR 5 each `Candidate` will carry `importance` and `tokens`
  so the facade can rank by density before handing off to the packager."

### MemoryDisabledError
- **Aliases:** —
- **Disallowed:** "MemoryError" (standard Python built-in), "uninitialised
  error"
- **Definition:** `agents.memory.facade.MemoryDisabledError` — raised when a
  memory write operation is attempted on an uninitialised `MemoryFacade`.
  Subclasses `RuntimeError` for backward compatibility. When `memory.enabled:
  false` (the deny-by-default config), the facade is `None` and callers that
  attempt writes should surface `MemoryDisabledError` rather than silently
  no-op'ing.
- **Example:** "An integration test with `memory.enabled: false` asserts that
  `store_observation` raises `MemoryDisabledError`, confirming the
  misconfiguration is visible at startup."

## RFC 0008 — Eviction (PR 2a)

Terms introduced by [RFC 0008](rfcs/0008-agent-memory-context-optimization.md)
PR 2a (episodic-tier eviction follow-on to PR 2).

### EvictionPass
- **Aliases:** —
- **Disallowed:** "eviction job", "eviction sweep" (when meaning the class)
- **Definition:** The `agents.memory.eviction.EvictionPass` class that runs
  one TTL + size-cap eviction sweep over the agent's `episodes` rows
  (RFC 0008 §G). Stateless across runs — the
  `~agents.memory.facade.MemoryFacade` schedules one instance per cadence
  tick from its background loop. Returns an `EvictionStats` report.
- **Example:** "`EvictionPass(agent_id, episodic_cap=1000,
  ttl_low_importance_days=30).run(db)` returns the per-pass stats."

### EvictionStats
- **Aliases:** —
- **Disallowed:** "eviction result", "eviction report" (when meaning the
  dataclass)
- **Definition:** A frozen dataclass (`agents.memory.eviction.EvictionStats`)
  carrying `ttl_evicted`, `cap_evicted`, and `total_after`. Returned by
  `EvictionPass.run` so the caller can log / trace each pass.
- **Example:** "The eviction loop logs `stats.ttl_evicted` and
  `stats.cap_evicted` only when either is non-zero, to keep idle cadences
  quiet."



## RFC 0008 — Delegation Contract (PR 3)

Terms from [RFC 0008](rfcs/0008-agent-memory-context-optimization.md) PR 3.

### DelegationRequest
- **Definition:** Frozen dataclass
  `agents.sub_agents.delegation.DelegationRequest` — caller-to-sub-agent
  envelope (objective, acceptance criteria, context package, budget,
  allowed tools, output schema, trust ceiling, max memory writes).
  Travels under reserved `_delegation_request` `TaskInput.context` key.

### DelegationResult
- **Definition:** Frozen dataclass
  `agents.sub_agents.delegation.DelegationResult` — sub-agent reply
  (summary, status, artifacts, decisions, memory_writes, risks).
  `status ∈ {completed, partial, failed}`. Travels under reserved
  `_delegation_result` `TaskOutput.metadata` key.

### MemoryWriteEntry
- **Definition:** Frozen dataclass
  `agents.sub_agents.delegation.MemoryWriteEntry` — a single proposed
  memory write inside a `DelegationResult`. `tier ∈ {episodic, notes}`
  (procedural intentionally excluded). `source_agent` is
  framework-injected; caller-set values are rejected.

### MergeEngine
- **Definition:** `agents.sub_agents.merge.MergeEngine` — applies the
  deterministic 6-step pipeline (schema → source-agent inject → cap →
  trust-ceiling → per-entry strategy → metrics) to a `DelegationResult`.
  Strategies: `replace`, `append`, `patch` (RFC 7396), `reject_on_conflict`.

### BudgetEnvelope
- **Definition:** Frozen dataclass
  `agents.sub_agents.delegation.BudgetEnvelope` — `tokens`,
  `timeout_seconds`, `max_llm_calls` caps on a sub-agent invocation.
  `0` means unbounded on that axis.

### DelegationContractError
- **Definition:** `agents.sub_agents.delegation.DelegationContractError`
  — raised when a `DelegationRequest` or `DelegationResult` violates
  the schema (missing required field, disallowed `tier`, malformed
  `MemoryWriteEntry`, etc.). Subclasses :class:`ValueError` so
  existing `try / except ValueError` paths in agent code continue to
  catch it.

### DelegationFailure
- **Definition:** `agents.sub_agents.delegation.DelegationFailure`
  — raised when a sub-agent dispatch fails outright and no merge is
  attempted (e.g. `schema_invalid` at step 1 of the deterministic
  merge order). Per-entry rejections are not fatal — they are logged,
  metrics are emitted via `delegation_metric`, and the surviving
  entries still merge. Subclasses :class:`RuntimeError`; intentionally
  retained over an `…Error` suffix to mirror RFC 0008 §E vocabulary
  (`# noqa: N818`).

### delegation_metric
- **Definition:** Structured-log message name emitted by
  `agents.sub_agents.merge.MergeEngine` for every per-entry merge
  outcome (admitted, rejected, downscaled, conflict-rejected). Carries
  `metric`, `labels`, `value` in the log `extra` dict. Back-fill to
  Go-side counters lands in the delegation-metrics follow-on PR
  (sizing-risk split). The single source of structured truth for
  delegation observability prior to that back-fill.

### _bounded (alias of `bounded`)
- **Definition:** `agents.sub_agents._log_safety.bounded` — sanitises
  attacker-influenceable text before it is interpolated into orchestrator
  log lines or `DelegationFailure` messages. Two defences (CWE-117 /
  OWASP A09 / LLM01): (1) strip every C0 control character (0x00-0x1F)
  plus DEL (0x7F) to U+2424 (`SYMBOL FOR NEWLINE`); (2) cap length to
  200 chars with the canonical `… (truncated)` marker. `_bounded` is a
  backwards-compat private alias retained through v0.3.x; remove in v0.4.0
  once the public `bounded` name has been documented for a full release
  cycle.



## RFC 0008 — Shared Memory Pools (PR 4)

From [RFC 0008](rfcs/0008-agent-memory-context-optimization.md) §H.

- **SharedMemoryPool:** `agents.memory.shared_pool` — named cross-agent pool
  with reader/writer ACL, framework-injected `source_agent`,
  `min_confidence` filter, FIFO eviction. Wraps `EpisodicMemory` under
  `pool-{name}`.
- **SharedPoolEntry / SharedPoolConfig / SharedPoolRegistry:** Read result,
  ACL+retention (from `shared_memory_pools`), and per-process owner.
  `Registry.get` raises `unknown_pool` when missing.
- **SharedMemoryPermissionError:** `reason` ∈ {`not_in_readers`,
  `not_in_writers`, `sensitive_pool_isolation`, `unknown_pool`}.
- **publish_to_pool / read_from_pool:** `MemoryFacade` methods for
  isolated→shared; `publish_to_pool` rejects `sensitive` pools.
- **shared_memory_pools:** `config/agents.yaml` section.

## RFC 0020 — Interaction Lifecycle (PR 4)

Terms from [RFC 0020](rfcs/0020-interaction-lifecycle.md) PR 4.

### Closing-state interaction
- **Disallowed:** "pending interaction", "in-flight interaction".
- **Definition:** Episode row with `closed_at` set whose `summary`
  still carries the **summary-pending sentinel**. Phase 1 of the
  close-path two-phase write produces it; the background summariser
  or **interaction janitor** resolves it. See PR #229 Must-Fix #1.

### Summary-pending sentinel
- **Disallowed:** "pending marker", "TBD summary".
- **Definition:** Literal `[summary pending]` (`SUMMARY_PENDING_TEXT`)
  written between Phase 1 and Phase 2 of the close-path write.

### Summary-unavailable sentinel
- **Disallowed:** "summary failed", "no summary".
- **Definition:** Literal `[interaction summary unavailable]`
  (`SUMMARY_UNAVAILABLE_TEXT`) written on summariser failure
  (`timeout`, `llm_error`, `empty`) or janitor backfill.

### Interaction janitor
- **Aliases:** "closing-state janitor", "PR 4 janitor".
- **Disallowed:** "garbage collector".
- **Definition:** `cleanup_closing_interactions` — idempotent `UPDATE`
  rewriting closing-state rows past `grace_sec` to the
  summary-unavailable sentinel. Invoked when a persona's memory opens
  at boot, on an inbound event and on a tick, at most once per
  `JANITOR_INTERVAL_SEC` (default 300 s) across the three, and not
  while the persona is still writing a summary of its own.

## ISSUE-0123 / ISSUE-0131 — Per-speaker interaction records (v0.3.15)

Terms from the [RFC 0020 §G](rfcs/0020-interaction-lifecycle.md#g-per-channel-scoping)
amendment: the `InteractionTracker` key is
`(principal_id, speaker_id, scope)`, so a room holds one record per
speaker per tenant.

### Record key
- **Aliases:** "tracker key".
- **Disallowed:** "interaction scope" for the key as a whole — **scope**
  is one of its three components and is still, alone, the persisted
  `episodes.scope` string and the recall prefix-predicate surface.
- **Definition:** The tuple `(principal_id, speaker_id, scope)` an open
  interaction is held under. All three are frozen when the interaction
  opens (the `session_id` footing), so a turn under a different tenant
  or from a different speaker lands in a different record.

### Speaker
- **Aliases:** "speaker id", `speaker_id`.
- **Disallowed:** "participant" (a room has many; a record has one),
  "author", "principal" (a *tenant* axis — only authenticated humans
  have one, so a room of personas shares `local`).
- **Definition:** The event's `sender_id`, frozen as the second half of
  the **record key**; `""` = no speaker (tick / single-turn scopes whose
  event carries none). Projected onto the `episodes.speaker_id` /
  `facts.speaker_id` columns (migration 18) at close — sound only
  because a record is single-speaker by construction, never
  model-elected.

### Room-close fan
- **Aliases:** "the fan", "fanned close".
- **Disallowed:** "broadcast close", "bulk close".
- **Definition:** A close whose cause is a ROOM event — session end,
  end-vote quorum, bounded/cost close, close notification — applied to
  every **admitted** record in the scope rather than to one speaker's.
  Reads the clock once, so all siblings share a `closed_at`; each close
  emits its own counter increment, so `agent.interactions.closed` moves
  by N.

### Admitted record
- **Disallowed:** "eligible scope", "matching interaction".
- **Definition:** `InteractionTracker.admitted_records` — the fan's one
  eligibility seam: replay-opened records excluded unconditionally
  (they belong to the catch-up sweep), plus the caller's per-record
  conjunct, normally the wire-id one (`wire_admits_record`).

### Room-close turn
- **Disallowed:** "terminator turn", "foreign turn".
- **Definition:** The close notification's closing message, landed as
  the final turn of every record its fan closes and stamped
  `room_close` in the turn payload — the one stated exception to
  single-speaker construction, since its `sender` is not the record's
  **speaker**.

## ISSUE-0130 (b) — The replayed write (v0.3.15)

Terms from the shape-(b) catch-up attribution: the on-startup replay
seeds `messages.principal_id` onto the metadata key the live ingress
writes, so a replayed turn is attributed like a live one.

### Replay attribution
- **Aliases:** `replay_attributed`.
- **Disallowed:** "replay principal" (the *value* is just the record's
  **principal**; this is about whether one was carried at all),
  "authenticated replay".
- **Definition:** Frozen at open beside `replayed` — whether the
  replayed turn that OPENED the record carried a persisted principal.
  The field records **presence, not value**, because a seeded `local`
  and an unseeded default resolve to the same `principal_id`: the first
  is a real answer ("no verified tenant"), the second the absence of
  one. Only an attributed span derives; an unattributable one is still
  skipped. The v11→v12 backfill is `''` rather than `local` so a row
  predating the column reads as absent.

### Replay span identity
- **Aliases:** "the span digest", "boot-stable id".
- **Disallowed:** "replay hash", "message hash" — it is not a hash of
  the messages but of the record's whole identity.
- **Definition:** A `sha256` over `(agent, epoch, principal, speaker,
  scope, *ordered wire message ids)`, written as the row's
  `interaction_id` with a `replay-` prefix. Nothing in it is clock- or
  boot-derived, so the same window computes the same id on the next
  boot. Every axis the stored row is **partitioned** by has to be in it,
  or the guard reaches across that partition — which is why the epoch is
  there despite not being part of the **record key**. Undefined when any
  turn lacks a wire id: a digest over the identified subset would let
  two different spans collide.

### Re-derivation guard
- **Disallowed:** "replay dedup", "ingest dedup" — the tracker still
  appends every replayed turn; only the *derivation* is bounded.
- **Definition:** The close path's check that no episode already exists
  under this span's **replay span identity**. Write-path only. Bounds
  the growth curve that narrowing the shape-(a) skip would otherwise
  hand back, since catch-up has no watermark and re-reads the same
  last-N window every boot. Does not cover a window that MOVED — a
  different span, which derives again and overlaps.

## RFC 0052 — Autonomous Channels (PR 4b-i)

Terms from [RFC 0052](rfcs/0052-autonomous-agent-channels.md) PR 4b-i,
the deterministic bounded close.

### No-Reopen Latch
- **Aliases:** "post-close latch" (the test-file name); "no-reopen ledger"
  (specifically the backing resolver-side state).
- **Disallowed:** "reopen guard", "close lock".
- **Definition:** The RFC 0052 publish-path suppression keeping post-close
  traffic that claims a deliberately closed interaction id from minting a
  fresh interaction and re-fanning — the bounded close's no-reopen
  guarantee. Backed by a per-channel ledger of recently closed ids, read
  inside the resolver's critical section
  (`internal/channels/interaction_close_latch.go`).
- **Example:** "The straggler's reply latched — the no-reopen latch kept the
  terminated discussion closed."

## RFC 0052 — Autonomous Channels (PR 4b-ii)

Terms from [RFC 0052](rfcs/0052-autonomous-agent-channels.md) §D PR 4b-ii,
the goal-directed chair synthesis turn (close-on-reply).

### Closing Synthesis
- **Aliases:** "synthesis artifact", "the §D artifact".
- **Disallowed:** "summary" (the per-persona RFC 0020 record is distinct),
  "verdict", "chair ruling".
- **Definition:** The goal-directed message the **escalation chair** authors
  against `autonomous.goal` when a bounded close fires on a chaired autonomous
  channel, delivered to every member as the discussion's final turn (RFC 0052
  §D "always produce an artifact"). The chair proposes it; the **orchestrator**
  runs the close on the reply (CE4).
- **Example:** "The bound fired, so the chair produced the closing synthesis and
  the discussion closed on it."

### Synthesis Turn
- **Aliases:** "chair synthesis turn".
- **Disallowed:** "close vote", "final turn" (ambiguous with the record's last
  ingested turn).
- **Definition:** The directed forced turn the orchestrator dispatches to the
  escalation chair to elicit the [Closing Synthesis](#closing-synthesis) — the
  convene dispatch shape (synthetic sender, marked lane, operator goal in the
  content), carried on the `synthesis_turn` wire field
  (`internal/channels/synthesis_close.go`).
- **Example:** "The synthesis turn dispatched to the chair; its reply is the
  closing artifact."

### Close-on-Reply
- **Aliases:** —
- **Disallowed:** "close-on-vote", "reply close".
- **Definition:** The RFC 0052 §D ordering on a chaired bounded close: the
  interaction does not close inline at the bound — it **arms**, withholds all
  further discussion traffic, and closes when the chair's synthesis reply lands
  (or a timeout net fires), so the reply is recognised as the closing artifact
  instead of reopening the discussion. The reply is recognised by three
  conjuncts (PR #718 review): sender == chair, the echoed interaction-id
  claim, **and** the `synthesis_reply` publish-metadata marker the persona
  stamps on a reply to the synthesis turn — sender+claim alone are shared
  with every ordinary chair reply in the interaction.
- **Example:** "Close-on-reply means the armed window withholds stragglers until
  the chair replies."

## RFC 0009 — Security & Sandboxing (PR plan)

Terms pinned by [RFC 0009 PR plan](rfcs/0009-pr-plan.md) Open-Question
resolutions (PR #232). The broader Go type names (`AuditLogger`,
`SecretRedactor`, `RateLimiter`, `CircuitBreaker`, `InputSanitizer`,
`ContextItem`) are reserved here and will get full entries in the
glossary update that ships **with** PR 1 / PR 2 / PR 3 — when the types
actually exist in the tree — to avoid documenting a contract before the
code lands. Only the OQ-resolution terms (which this PR commits us to
verbatim) are defined now (PR #232 review SF-5).

### `_provenance` sidecar
- **Disallowed:** "context provenance proto field", "provenance map".
- **Definition:** Reserved key under `TaskRequest.context` (a
  `map<string, string>` in the existing proto) whose value is a JSON
  string mapping each other context key to
  `{"source", "sanitized", "flagged", "flags"}`. Avoids a v0.3.0 proto
  regen cycle; promoted to a typed proto in v0.4.0 alongside the
  Phase 4 token field. Reserved-key precedent: RFC 0008 `_budget`.

### `chain.restart` / `chain.bootstrap` / `chain.recovered`
- **Disallowed:** "audit chain reset", "checksum break event".
- **Definition:** Three security-class audit events emitted at
  `AuditLogger` startup based on the state of `audit.jsonl`:
  - `chain.bootstrap` — file missing or zero-length; chain seeded from
    `sha256("")`.
  - `chain.restart` — tail line parses as JSON and its checksum field is
    well-formed (64 hex characters); event carries the prior tail
    checksum so external tooling can detect the process-boundary
    discontinuity.
  - `chain.recovered` — tail line is unreadable / truncated / not JSON /
    missing a well-formed checksum; carries `Detail.prior_tail = "unknown"`
    and `Outcome = "warn"`. Operators must acknowledge — the log is
    **not** silently continued from a fresh chain.

  Startup recomputes no checksum, so an edited record that keeps a
  well-formed checksum passes as a normal restart. Only
  `security.VerifyChain` recomputes the chain, and only tests call it
  today.

### `SanitizerAction.Passthrough` / `SanitizerAction.Quarantine`
- **Disallowed:** "sanitizer mode", "drop-on-flag".
- **Definition:** Enum binding `security.sanitizer_action`.
  `Passthrough` (v0.3.0 default) wraps flagged tool results in a
  `<external_data flagged="true">` envelope and delivers them to the
  agent. `Quarantine` returns the structured agent error
  `{"error": "tool_result_quarantined", "flags": [...]}` and drops the
  content. Silent strip (option *c* in OQ 2) is rejected.

### `tool_result_quarantined`
- **Aliases:** none — the literal string is the contract.
- **Disallowed:** "blocked tool result", "sanitizer error".
- **Definition:** Agent-facing error string returned by the tool layer
  when `SanitizerAction.Quarantine` drops a flagged result. Documented
  in `prompts/system/external_data_handling.txt` so personas can
  recognise and back off without re-deriving the shape.

### `ContextSource.channel_message`
- **Disallowed:** "channel-sourced input", "RFC-0011 message source".
- **Definition:** New `ContextSource` enum variant (Phase 2) tagging
  inputs that arrive through the RFC 0011 channel-publish path.
  Treated as `external`-equivalent for sanitization but kept distinct
  so forensics can distinguish "agent posted to channel" from "scraped
  webpage". The persona agent sets this tag itself: it runs
  `sanitize(content, source=CONTEXT_SOURCE_CHANNEL_MESSAGE)` on each
  incoming channel message (`agents/persona_runtime/channel_ingest.py`),
  and a flagged message shows up only as an `input.flagged` warning in
  the agent's log, not in the audit log. The orchestrator neither tags
  nor checks channel messages: no Go code outside `internal/security`
  runs the Go `InputSanitizer`.

### Audit `CorrelationID` (4-segment form)
- **Disallowed:** "correlation tuple", "audit trace ID".
- **Definition:** Colon-delimited string
  `WorkflowRunID:StepID:AgentID:InteractionID?` written into
  `AuditEvent.CorrelationID`. The fourth segment is empty (`run:step:agent:`
  — trailing colon **kept**) when the event was emitted outside an open
  RFC 0020 interaction. The fixed-4-field shape is a parse contract for
  downstream tooling.


### `AuditLogger` (PR 1 / PR 1b)
- **Aliases:** "audit sink"; **Disallowed:** "security log writer".
- **Definition:** Interface in `internal/security/audit.go` writing
  `AuditEvent` records to a durable JSONL sink with SHA-256 chained
  tamper evidence. The Phase 1 implementation (`fileAuditLogger`) is
  file-backed; the interface is small so future SIEM / write-once
  transports can drop in without churning call sites. `Path()` is
  hoisted onto the interface so callers can surface the resolved sink
  in startup logs without depending on the concrete type
  (PR #233 review Should-Fix #4).

### `SecretRedactor` (PR 1)
- **Aliases:** none; **Disallowed:** "secret scrubber", "PII filter"
  (PII is a separate v0.4.0 concern).
- **Definition:** `Redactor` implementation in
  `internal/security/redactor.go` carrying the default patterns: RFC 0009
  §I's five (`anthropic-api-key`, `openai-api-key`, `bearer-token`,
  `aws-access-key`, `generic-secret`) and the vendor patterns added
  since. Installed by default in `NewFileAuditLogger` (PR #233 review
  Should-Fix #3) so any caller embedding a secret in `AuditEvent.Detail` /
  `Action` / `Resource` sees it scrubbed before the canonical-JSON encode.
  The agents' Python `SecretRedactor` (`agents/observability/redact.py`,
  RFC 0028 PR 3a) applies the same patterns, generated from this table by
  `cmd/genpatterns`, before the [decision log](#decision-log) writes a
  record.

### Tamper evidence
- **Aliases:** "audit chain integrity"; **Disallowed:** "audit signing"
  (no signature is computed — only a content-addressed hash chain).
- **Definition:** Property of the audit log whereby every record
  carries `Checksum = sha256(prevChecksum || canonicalJSON(event))`.
  Any in-place mutation of a prior record invalidates every subsequent
  checksum, making post-hoc redaction observable. Operator-verifiable
  with a 50-line script; not a defence against append-only-after-the-fact
  attackers — see RFC 0009 §G for threat-model bounds.

## RFC 0028 — Decision Policy Engine (PR 1)

Terms from [RFC 0028](rfcs/0028-agent-decision-policy-engine.md), the
decision layer task agents and persona agents share. Its types live in
`agents/decision/` ([PR plan](rfcs/0028-pr-plan.md) PR 1).

### Decision Policy Engine
- **Aliases:** "the decision engine"
- **Disallowed:** "decision maker", "action selector"
- **Definition:** The layer that, at each decision checkpoint, lists what an agent could do next, removes what a constraint forbids, ranks the rest, picks one and writes a DecisionRecord of the choice. It runs in the agent, in manual, semi-automated or automated mode (`PolicyMode`, which each record names); v0.4.0 starts in manual mode.
- **Example:** "The Decision Policy Engine records that the persona replied rather than called a tool."

### Decision Checkpoint
- **Aliases:** "pre-act checkpoint", "pre-tool checkpoint", "pre-delegate checkpoint", "post-outcome checkpoint" — not a bare "checkpoint", which also names a saved state snapshot (`persatrix checkpoint`)
- **Disallowed:** "decision point", "decision hook"
- **Definition:** A point in a turn where the agent's choice is made explicit and recorded: pre-act (which class of action comes next), pre-tool, pre-delegate, and post-outcome (how it went). `Checkpoint` in `agents/decision/decision_types.py`.
- **Example:** "The pre-act checkpoint sees the persona's final action list."

### Action Class
- **Aliases:** —
- **Disallowed:** "action kind", "action category"
- **Definition:** One of the six kinds of next action a pre-act checkpoint chooses among: `respond`, `ask_clarification`, `tool_call`, `delegate`, `publish_channel`, `defer`. Every persona `ActionType` and every task-agent step has one (`agents/decision/action_classes.py`), so an approval list names classes, not actions.
- **Example:** "`DO_NOTHING` is in the `defer` class; an end-of-interaction vote is a `publish_channel`."

### DecisionRecord
- **Aliases:** "decision record"
- **Disallowed:** "decision log entry", "decision trace" (when meaning one record; a trace is a series of them)
- **Definition:** The frozen record one checkpoint writes: its context, the candidates, the outcome (the selected candidate, its confidence, the rejections and a reason) and its subject — the agent's next action, or an RFC 0012 directive with an accept / adapt / refuse verdict, or with none when a tie defers it. It converts to one JSON line and back unchanged, and holds a hash of any message or argument text, never the text.
- **Example:** "Refusing a peer's directive writes a DecisionRecord with subject `directive` and verdict `refuse`."

### Decision Log
- **Aliases:** —
- **Disallowed:** "decision audit log" (the security audit log is RFC 0009's), "decision trace file"
- **Definition:** The file one agent writes its DecisionRecords to, one JSON line each, while recording is on (the agent has a `decision:` block or is in an organization, RFC 0028 PR 4): `data/decisions/<agent id>.jsonl`, masked by `SecretRedactor`, rotated at a size cap (`agents/observability/decision_log.py`, RFC 0028 PR 3). It is the source of truth the replay harness reads; the `agent.decision.checkpoint` span beside it is sampled.
- **Example:** "The span's `decision.record_id` finds the record's line in the decision log."

### Human-in-the-Loop (HITL)
- **Aliases:** "HITL"
- **Disallowed:** "manual override", "human gate"
- **Definition:** The rule that some actions wait for a person's approval, whatever the policy mode. RFC 0028 §H names four required-HITL classes. Security-sensitive policy changes and high-impact organizational actions are held in every deployment; irreversible operations and external communications only where HITL is enabled ([PR plan](rfcs/0028-pr-plan.md) OQ 7). A held action without a valid approval token defers with `reason=hitl_required`.
- **Example:** "A runtime change to the organization graph is HITL: it waits in the pending-approval queue."

### Approval Token
- **Aliases:** —
- **Disallowed:** "approval key", "permission token" (RFC 0009's token is the **Agent Token**)
- **Definition:** A signed, expiring token the orchestrator issues when a person approves one held action, bound to the action's hash, the actor, a scope, an expiry and a nonce (RFC 0028 Phase 2a). Spending it releases that one action once: the orchestrator checks it and moves the pending approval from approved to spent in the same transaction.
- **Example:** "The persona's held publish runs in a later turn, once its approval token is spent."

### Agent Society
- **Aliases:** "society"
- **Disallowed:** "swarm", "hive"
- **Definition:** A group of persona agents that work as one — a team, lab or organization (RFC 0012) — over shared society state. In v0.4.0 its members still decide one at a time (individual scope).
- **Example:** "An RFC 0012 organization is the agent society v0.4.0 builds."

### Individual Scope
- **Aliases:** —
- **Disallowed:** "solo mode"
- **Definition:** A decision one agent makes for itself: one agent chooses one action (RFC 0028 §G). Every decision in v0.4.0 has individual scope.
- **Example:** "Each member's reply to the manager is an individual-scope decision."

### Collective Scope
- **Aliases:** —
- **Disallowed:** "group vote", "consensus mode"
- **Definition:** A decision an agent society makes together: eligible agents propose ranked candidates and a collective policy — majority, weighted majority or role-weighted — picks the group's action, recorded as a `CollectiveDecisionRecord` (RFC 0028 §G, Phase 4, v0.5.0+). Not built in v0.4.0.
- **Example:** "Choosing the lab's next experiment by role-weighted vote is a collective-scope decision."

## RFC 0028 — Selection Pipeline (PR 2)

How a decision checkpoint settles which candidate runs: `agents/decision/pipeline.py`
and `agents/decision/baseline.py` ([PR plan](rfcs/0028-pr-plan.md) PR 2).

### Selection Pipeline
- **Aliases:** —
- **Disallowed:** "decision flow", "guardrail chain"
- **Definition:** RFC 0028 §C's five steps at a decision checkpoint: build the candidates from what the runtime proposes, remove what a constraint input forbids, let the policy pick among the rest, pass the pick through each approval gate, and record the selection as one DecisionRecord. It defers with a reason when nothing is left, and a step that breaks fails closed (`decide`).
- **Example:** "With no inputs, the selection pipeline selects the runtime's own proposal."

### Baseline Policy
- **Aliases:** "manual mode's policy"
- **Disallowed:** "default policy", "fallback policy"
- **Definition:** Manual mode's decision policy, `BaselinePolicy`: it selects the first candidate it is given, which the runtime lists first, with reason `runtime_proposal`, and scores nothing. When a constraint input removed the runtime's own proposal, the selection pipeline makes that reason `proposal_removed`. Its records are what semi-automated mode is calibrated against.
- **Example:** "Under the baseline policy a persona does what it did in v0.3.16, and the record says so."

### Constraint Input
- **Aliases:** "hard constraint" (RFC 0028 §C)
- **Disallowed:** "candidate filter", "guard"
- **Definition:** A check the selection pipeline runs on every candidate before the policy picks; it removes a candidate it forbids, and the rejection keeps its reason code. None is wired in Phase 1: RFC 0028 PR 7 adds the permission and channel-membership checks, read-only, and RFC 0012 C3 accepted "do not" directives.
- **Example:** "A manager's accepted 'do not post in #launch' is a constraint input that removes that publish."

### Approval Gate
- **Aliases:** —
- **Disallowed:** "approval filter", "hold check"
- **Definition:** A check the selection pipeline runs on the policy's pick: when the pick needs a person's approval, the outcome defers with the gate's reason, such as `approval_required` or `hitl_required`, and lists the pick as rejected rather than swapping in another candidate; the policy's score and rationale go with the pick. RFC 0028 PR 9 adds the approval list, B3 the required-HITL classes. It is not the `approval_required` key of a workflow step, which passes the schema and does nothing ([ISSUE-0202](issues/ISSUE-0202-workflow-condition-and-approval-validate-then-do-nothing.md)).
- **Example:** "With `publish_channel` on its approval list, the approval gate holds the persona's reply."

## RFC 0012 — Organizations (PR 1)

What an operator declares in `config/organizations.yaml`, and the authority it
gives ([PR plan](rfcs/0012-pr-plan.md) PR 1). *Directive* is defined with the
storage terms above.

### Organization
- **Aliases:** "org" (in identifiers such as `org_validate`)
- **Disallowed:** "org chart", "company config"
- **Definition:** A named graph of personas an operator declares in `config/organizations.yaml` ([RFC 0012](rfcs/0012-protocols-organizations.md) §B): a topology, roles that each carry an authority ceiling, and members — personas from `config/agents.yaml`, one role each — with the `manages` edges between them. In v0.4.0 a persona belongs to at most one organization. `make validate` checks the graph (`agents/org_validate.py`).
- **Example:** "In the `acme-engineering` organization, `ember-owl` holds the `vp-engineering` role and manages `iron-fox`."

### Topology
- **Aliases:** —
- **Disallowed:** "org structure", "org shape"
- **Definition:** How an organization's `manages` edges may run, one of three (RFC 0012 §B, §C): `hierarchy`, a tree where a member has at most one manager, who directs them on any matter; `flat`, peers with no `manages` edges, so no member directs another; `matrix`, where a member may have several managers, each edge labelled with a dimension (its *scope*, such as `project`), and a manager directs only within it. No topology allows a loop.
- **Example:** "In the `matrix` studio, `jade-heron` directs `iron-fox` on `project` work only."

### Authority Axis
- **Aliases:** "the integrity axis"
- **Disallowed:** "trust level" (a retired relationship score, not this), "permission level"
- **Definition:** RFC 0012's measure of how much an instruction binds the persona it reaches — the counterpart of RFC 0037's confidentiality axis, which governs what may be said where. An instruction binds only when its issuer directs the recipient through the organization graph and its channel's authority level (`observed`, `peer`, `operational`, `directive`) is `operational` or higher; the issuer's role authority caps the level that counts. An unknown level reads as `observed`, so an unlabelled channel binds no one.
- **Example:** "On the authority axis, a manager's instruction in a `peer` channel is a request, not a directive."

### Cross-Context Influence Record
- **Aliases:** "influence record"
- **Disallowed:** "directive metadata", "provenance blob"
- **Definition:** The provenance a directive is kept with, so the persona can weigh it later in another channel (RFC 0012 §E): the issuer, the issuing channel and its authority level, the issuer's standing over the persona then (directive, request or observation), the scope label and the directive's status. The extraction pass writes it at the close of the interaction the instruction came in, on the directive's row of the persona's `commitments` table.
- **Example:** "The influence record shows the directive came from `ember-owl` in an `operational` channel."

### Clearance
- **Aliases:** —
- **Disallowed:** "access level", "security level" (when meaning a role's ceiling)
- **Definition:** A role's confidentiality ceiling in RFC 0012 §G: the highest RFC 0037 classification its holders may see, checked against each channel a persona joins. Unslotted in v0.4.0 by RFC 0012's 2026-10-20 amendment, so the schema refuses a role's `clearance` key ([ISSUE-0195](issues/ISSUE-0195-role-clearance-unchecked-egress-logged-not-held.md)). Distinct from a role's authority ceiling, which v0.4.0 keeps.
- **Example:** "`make validate` refuses a role that declares `clearance: secret`."
