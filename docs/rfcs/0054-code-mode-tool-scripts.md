---
# Allowed values are documented in README.md. The YAML front-matter is the
# source of truth read by `scripts/rfcs.py` to regenerate INDEX.md — keep
# it in sync with the bold-markdown header below (which is what GitHub
# renders for human readers).
id: RFC-0054
title: "Code Mode: Agents Act Through Short Scripts"
summary: "Let a persona do several tool calls in one step by writing a short script, run in a restricted interpreter, whose every call passes the same checks as a direct tool call. Off by default; works with every provider that takes tools. A later phase makes a turn's file writes land only when the turn ends cleanly. Unslotted: it boards only by ruling (u), through an experiment that reuses EXP-002's projects."
type: feature
status: proposed
author: Maksim Khomutov
created: 2026-12-11
target: "unslotted (boards only by ruling (u), after EXP-002's result)"
depends_on:
  - RFC-0009
  - RFC-0028
---

# RFC 0054 — Code Mode: Agents Act Through Short Scripts

**Type**: feature
**Status**: 📋 Proposed
**Author**: Maksim Khomutov
**Date**: 2026-12-11
**Target**: unslotted. Nothing here boards v0.4.0 or changes [EXP-002](../experiments/EXP-002-preregistration.md). It boards only by [ruling (u)](../v0.4.x-sequencing-2026-10-21.md#rulings), through a later experiment ([Decision / Next Steps](#decision--next-steps))
**Depends on**: RFC 0009 (Agent Identity, Security & Sandboxing — the permission check, argument check and resource limits every call in a script passes), RFC 0028 (Agent Decision Policy Engine — the hold on a tool call that needs approval, which a script must not get around)
**Relates to**: RFC 0041 (typed turn events, which a script's calls emit like direct ones), RFC 0044 (golden traces, unchanged while code mode is off), RFC 0015 (pattern extraction, a later home for scripts that worked), and RFC 0010 with the MCP bridge, unslotted by [ruling (m)](../v0.4.x-sequencing.md#rulings)

---

## Table of Contents

- [Summary](#summary)
- [Motivation](#motivation)
- [Goals](#goals)
- [Non-Goals](#non-goals)
- [Design / Implementation](#design--implementation)
  - [A. What the model is offered](#a-what-the-model-is-offered)
  - [B. How a call inside a script runs](#b-how-a-call-inside-a-script-runs)
  - [C. What comes back to the model](#c-what-comes-back-to-the-model)
  - [D. The interpreter](#d-the-interpreter)
  - [E. Configuration](#e-configuration)
  - [F. How it fits the rest of the runtime](#f-how-it-fits-the-rest-of-the-runtime)
  - [G. Staged writes (Phase 3)](#g-staged-writes-phase-3)
  - [H. Later directions, not phases](#h-later-directions-not-phases)
- [Security Considerations](#security-considerations)
- [Phased Implementation Plan](#phased-implementation-plan)
- [Files Touched (Estimated)](#files-touched-estimated)
- [Test Strategy](#test-strategy)
- [Open Questions](#open-questions)
- [Decision / Next Steps](#decision--next-steps)
- [Related Documentation](#related-documentation)

---

## Summary

Today a persona acts one tool call at a time. Each round of calls costs a
model call, and every result lands in the model's message window, whether
the model needs all of it or only one line. This RFC adds **code mode**: one
new tool, `run_code`, that lets the model write a short script calling its
tools as functions. The script runs in a restricted interpreter that can do
nothing on its own: it has no files, network, processes, environment or
clock. Every call it makes goes through the same checks a direct call does
(the agent's tool list, its permissions, the task's tool list, the argument
check), and is logged the same way. Only what the script prints comes back
to the model.

An example. The planner has to check that no task in the plan goes to the
site manager in the weeks she is away. Today that takes a call to read the
plan, a call to read the leave calendar, and the model reading both in full.
With code mode it is one script:

```python
plan = file_read(path="/workspace/shop/plan.md")
away = file_read(path="/workspace/shop/leave.md")
weeks = [line.split("|")[1].strip() for line in away.splitlines() if "site manager" in line]
clashes = [line for line in plan.splitlines() if "site manager" in line and any(w in line for w in weeks)]
print(len(clashes), "clashes")
print("\n".join(clashes))
```

The model sees two lines and a count, not two files.

Code mode is **off by default** and is built in Persatrix itself, so it works
with every provider that takes tool definitions: Anthropic, OpenAI, Gemini,
watsonx.ai and Ollama. A later phase, **staged writes**, makes a turn's file
writes land only when the turn ends cleanly.

The RFC is **unslotted**. It changes nothing in v0.4.0 and nothing in
EXP-002. It boards only by ruling (u): a goal audit proposes it, an amendment
says how it serves the goal, and a merged pre-registration names the
comparison that isolates it and the outcome that counts against it. The
cheapest such experiment reuses EXP-002's projects and checker.

## Motivation

**The goal needs long stretches of tool work.** The project's goal is a
society of AI agents that works on hard tasks for as long as they take
([Amendment 2026-10-18](../v0.3.x-sequencing.md#amendment-2026-10-18--a-society-that-pursues-long-goals-exp-001-measures-v040-opens)).
EXP-002 tests that on eight-week projects whose work is kept in files: a
plan, a budget, a register of decisions. A persona there spends most of a
turn reading and rewriting files.

**A turn's limits bite on exactly that work.** As shipped, a persona's turn
may make 10 model calls (`max_llm_calls`), each reply holds at most 4 096
tokens, and the whole turn has 300 seconds (the persona's `event_timeout`). Each round of
tool calls is one of those model calls. A chain of calls that depend on each
other (read the plan, then the files it names, then check them, then write
the result) costs one model call per link. EXP-002's pre-registration already
had to move one setting off what ships for this reason: a speaker keeps the
floor for 120 seconds, not the default 45, "which most turns that use tools
would overrun".

**Results fill the window.** Every tool result goes into the model's message
window, which holds 32 000 tokens in EXP-001 and EXP-002. A file read to find
one line costs the whole file, and stays there for the rest of the turn.

**Others have measured this.** Letting a model write code that calls tools,
instead of calling them one by one, is now common. Cloudflare's "Code Mode"
turns tool servers into a TypeScript API run in an isolated sandbox.
Anthropic reported large token savings from presenting tool servers as code,
and its API offers programmatic tool calling, where Claude's script calls the
caller's own tools from a hosted container. Several agent harnesses have
added an optional code mode. The CodeAct paper (2024) found that actions written as
code raised task success over JSON tool calls. None of this was measured on a
society of agents working for weeks, which is the claim Persatrix exists to
test. So this RFC proposes the feature and the experiment together.

**Why not the shell or a CLI.** A model writing shell commands gets some of
the same benefit, but in Persatrix the shell is where the deny-by-default
model is weakest. The shell check reads only a command's leading words, and a
command an operator lists still gets the agent's whole environment, provider
keys included, until RFC 0009 Phase 4
([ISSUE-0196](../issues/ISSUE-0196-shipped-shell-allowlist-voids-the-file-and-network-rules.md)).
Code mode gets the composition without a shell: a script can only call tools,
and each tool keeps its own checks.

**Why not provider-hosted code execution.** Anthropic's programmatic tool
calling runs the script in Anthropic's container and works only with Claude.
Persatrix runs five providers plus an offline mock. A feature built in
Persatrix works the same on all of them. A provider-hosted path stays possible
later ([§H](#h-later-directions-not-phases)).

## Goals

1. A persona can make several tool calls in one step by writing a short
   script, and only what the script prints reaches its message window.
2. Every call inside a script passes exactly the checks a direct call
   passes, refused the same way and with the same words, and is recorded the
   same way (span, metrics, audit lines).
3. Code mode adds no effect a direct call cannot have. The interpreter itself
   reaches nothing; it only calls tools.
4. Off by default, per agent, with an explicit list of the tools a script
   may call. Turning it off leaves every prompt, golden trace and experiment
   build as it was.
5. Works with every provider that takes tool definitions, with no provider
   feature required.
6. Measurable: the experiment that boards it can isolate it with one switch.
7. Phase 3: a turn's file writes land only when the turn ends cleanly.

## Non-Goals

- **Running code as a tool for its own sake.** No general-purpose Python:
  no imports beyond what the interpreter builds in, no files, no network,
  no packages. A persona that needs to compute something heavy is out of
  scope.
- **The shell inside a script.** `shell_exec` can never be called from code
  ([§E](#e-configuration)).
- **Task agents and workflow steps.** The workflow engine is frozen
  ([ruling (x)](../v0.4.x-sequencing-2026-10-21.md#rulings)). Code mode is for
  personas.
- **The MCP bridge.** It stays unslotted. [§H](#h-later-directions-not-phases)
  says how its tools would join code mode when it comes back.
- **Exposing Persatrix to other agents** (an MCP server, or
  [RFC 0043](0043-inbound-agent-interop-endpoint.md)'s inbound endpoint).
  That is the strategy's interop question, not this RFC's.
- **Changing EXP-002.** Its pre-registration fixes the build and the tools,
  and nothing that build leaves off by default is switched on.

## Design / Implementation

### A. What the model is offered

An agent with code mode on is offered one more tool, `run_code`, with one
parameter, `code`, a string. Its description is built at the start of each
turn from the tools the script may call: each one's name, parameters with
types, defaults, and its own one-line description, written as a Python
signature. For example:

```text
run_code(code): Run a short Python script. In it you can call:
  file_read(path: str) -> str
      Read a file the agent may read.
  file_write(path: str, content: str) -> str
      Write a file the agent may write. Replaces the whole file.
  recall_notes(query: str = "", limit: int = 10) -> str
      Search your notes; an empty query gives the most recent.
Call these with keyword arguments. A failed call raises ToolError.
What the script prints, and the value of its last line, come back to you.
Limits: 40 calls, 20 seconds.
```

The signatures come from what the `@tool` decorator already reads: the
`ToolDefinition.parameters` schema it builds from type hints (names, types,
which are required) and, for default values, which that schema leaves out,
the tool's own Python signature. No tool needs new metadata. Parameters are
strings, integers, numbers and booleans today, all of which a script passes
as Python values.

The direct tools stay on offer beside `run_code`. A single read is still one
plain call; a chain becomes a script. Whether to hide the direct form of the
tools a script can call is [Open Question 5](#open-questions).

### B. How a call inside a script runs

A function call in the script pauses the interpreter and hands the name and
the keyword arguments back to the agent. The agent then runs the call the way
the tool round runs a direct one
([`agents/persona_runtime/tool_round.py`](../../agents/persona_runtime/tool_round.py)):

1. **The code-mode check.** The tool must be on the agent's
   `code_mode.callable` list. If not, the call is refused: "`<name>` cannot
   be called from code".
2. **The same admission.** A `ToolCall` is built with the name, the
   arguments and an id derived from the `run_code` call's id, and passed to
   `admit_call` ([`agents/tools/tool_list.py`](../../agents/tools/tool_list.py))
   with the same tool map, permissions and task tool list the turn uses. So
   the call is refused for a tool the agent is not offered, one the task's
   `allowed_tools` does not name, one whose declared permission the agent's
   config does not grant, or arguments that fail the argument check. The
   refusal text is the one the model would get for a direct call.
3. **The same run.** An admitted call runs through the tool's `@tool`
   wrapper, which records its span and metrics and holds its output to the
   agent's `tool_output_bytes` cap. The tool's own checks (the path check in
   `file_read`, for example) run inside it as they always do.
4. **Back to the script.** A call that succeeded returns the tool's output
   as text, the same text the model would have been shown. A refused or
   failed call raises `ToolError` in the script, carrying the same error
   text. The script can catch it or let it end the script.

`run_code` itself is never on the tool map a script sees, so a script cannot
start another script.

### C. What comes back to the model

The `run_code` result is the script's printed output, then the value of its
last line if it has one, followed by a one-line footer: how many calls the
script made and how many of them were writes. For example:

```text
1 clashes
| T14 | Order shelving | site manager | week 3 |
[run_code: 2 calls, 0 writes, 0.1 s]
```

Three rules shape it:

- **A cap.** The result is held to the agent's `tool_output_bytes` cap like
  any tool's, and to a code-mode cap of its own when that is lower
  (`code_mode.max_output_bytes`, default 16 000 bytes), so a script cannot
  flood the window by printing a whole file.
- **The untrusted-content fence.** Today the output of `file_read`,
  `http_request`, `recall_channel_messages` and `shell_exec` reaches the model
  inside an `<external_data>` envelope (`maybe_wrap_tool_content` in
  [`agents/security.py`](../../agents/security.py)), because it is other
  people's text. A script can copy that text into what it prints. So if any
  call in the script went to a tool the fence covers, the whole result is
  fenced.
- **An honest error.** A script that fails returns the error, its line, and
  the calls made before it, including writes: "Error on line 7: KeyError
  'week'. Before it: 3 calls, 1 write (`/workspace/shop/plan.md`)." Until
  staged writes exist, a write is not undone when a later line fails, and the
  model has to know which writes landed.

### D. The interpreter

The script runs in an interpreter that meets these requirements:

1. It reaches nothing on its own: no file system, network, processes,
   environment variables, clock or imports beyond its built-in subset. The
   only way out is a call to a function the agent hands it.
2. It pauses at each such call and resumes with the result, so the agent's
   own async tool code runs the call.
3. It enforces limits: wall time, a step or instruction budget, memory, and
   recursion depth. It can be stopped from outside within the turn's own
   time limit.
4. It runs on the platforms the agents run on (Linux and macOS; Windows is
   [Open Question 2](#open-questions)), under Python 3.11 and later, with a
   licence that fits the project's.
5. It is small enough to review, and its version is pinned in the CI
   constraints like every other dependency.

Candidates, to be measured in Phase 0:

| Candidate | What it is | For | Against |
|---|---|---|---|
| **Monty** (Pydantic) | A Python-subset interpreter written in Rust, built for model-written code; pauses at external function calls | In-process, starts in microseconds, nothing reachable by default | Young; its README called it experimental when this RFC was written; only a subset of Python |
| CPython in a child process | Full Python under RFC 0009's `ResourceLimiter`, calling back to the agent over a pipe | Full language | Must strip every import and builtin that reaches out; isolation depends on the OS; slow to start |
| WebAssembly (Pyodide in a WASM runtime) | CPython compiled to WASM | Strong isolation | Heavy dependency; slow start; async callbacks are awkward |
| A plan, not a script | A JSON list of calls where an argument can name an earlier result | Nothing to sandbox | No conditions or loops, so most of the gain is lost |

The lean is Monty behind a small `CodeRunner` interface, so a different
interpreter can replace it without touching anything else. Phase 0 decides,
on measurements, not on this table ([Open Question 1](#open-questions)).

### E. Configuration

Code mode is a block on an agent's entry in `config/agents.yaml`, validated
by `schemas/agent.schema.json` and `make validate`:

```yaml
- id: planner
  type: persona
  tools: [file_read, file_write]
  permissions:
    filesystem:
      read: ["/workspace/**"]
      write: ["/workspace/**"]
  code_mode:
    enabled: true
    callable: [file_read, file_write, recall_notes]
    max_calls: 40          # calls one script may make
    max_seconds: 20        # wall time of one script
    max_output_bytes: 16000
```

The rules:

- **Off unless `enabled: true`.** Without the block, nothing changes: the
  agent is offered exactly the tools it was offered before.
- **Deny by default.** `callable` must be listed; an empty or missing list
  makes code mode useless, not open. Each name must be a tool the agent is
  offered, or `make validate` fails.
- **Never the shell.** `shell_exec` cannot be listed. A loop over shell
  commands would multiply the exposure ISSUE-0196 describes.
- **Not `http_request` in Phase 1.** A script that reads private files and
  posts them out in one step, with no model call in between, is the
  exfiltration case this RFC will not open first
  ([Open Question 3](#open-questions)).
- **Limits that fit the turn.** `max_seconds` must be below the agent's
  `event_timeout`. Defaults: 40 calls, 20 seconds, 16 000 bytes.

### F. How it fits the rest of the runtime

- **Budget.** A script costs no model call. The wallet lease
  ([RFC 0023](0023-llm-call-leasing.md)) covers model calls, so it is
  unchanged; a script's CPU is held by the interpreter's limits.
- **Decision records and the hold.** A call inside a script reaches
  `admit_call` like a direct one, so the decision engine's record of a tool
  call ([RFC 0028](0028-agent-decision-policy-engine.md), action class
  `tool_call`) applies to it. When RFC 0028 Phase 2a holds a call for
  approval, a persona's held call returns at once and is released into a
  later turn. A script cannot wait for that, so a tool that a policy may
  hold cannot be called from code: the call is refused with "call
  `<name>` directly so it can be approved" ([Open Question 4](#open-questions)).
- **Turn events.** When [RFC 0041](0041-typed-event-taxonomy-lifecycle-callbacks.md)'s
  typed events land, a script's calls emit the same tool-call and tool-result
  events as direct ones, each naming the `run_code` call it came from.
- **Golden traces and the offline demo.** Off by default, so no golden
  changes. The offline mock provider never asks for tools, so the offline
  demo is untouched either way.
- **Memory tools.** The note tools are bound to each agent and need no entry
  on its `tools` list. They can be on `callable` like any other tool.

### G. Staged writes (Phase 3)

**The problem.** A turn that passes a limit posts nothing, but the files it
has already written stay. EXP-002's pre-registration records this as how the
build behaves. In a society that shares a workspace, a half-finished set of
writes is worse than none: a teammate reads a plan whose budget was updated
and whose register was not. A script makes this likelier, since one script
can write many files and fail on its last line.

**The change.** With `workspace_writes: staged` on an agent (default
`direct`, today's behaviour), `file_write` writes to a staging copy for the
turn, and `file_read` in the same turn sees the staged copy. When the turn
ends cleanly, the staged files are moved into place, each one whole (written
aside, then renamed). When the turn fails (a limit, an error, the timeout),
they are dropped, and the turn's failure record says how many writes were
dropped and which files they were for.

**Two cases it must handle.**

- **Someone else changed the file.** If another agent wrote the same file
  after this turn first read or staged it, landing the staged copy would
  silently undo their work. The staging area keeps a fingerprint of each file
  as first seen; a file whose fingerprint changed is not landed, and the
  agent's next turn is told which.
- **A crash mid-landing.** Renaming several files is not one step. A short
  journal, written before the first rename and removed after the last, lets
  the agent finish or roll back the set at its next start.

Staged writes have their own switch and their own comparison in the
experiment, so the two effects can be told apart. They do not need code mode
and could be split into an RFC of their own at acceptance
([Open Question 7](#open-questions)).

### H. Later directions, not phases

None of these is proposed for building here. Each would need its own route.

- **MCP tools as functions.** When the MCP bridge comes back, the tools it
  finds become functions in the script the same way, typed from each tool's
  input schema and, where a server declares one, its output schema. A large
  set of tools would then be described by name in the `run_code` description
  and looked up on demand, instead of every schema sitting in every prompt.
- **A library the society grows.** A script that worked could be kept as a
  reusable pattern, the kind [RFC 0015](0015-process-automation-pattern-extraction.md)'s
  pattern extraction collects, and offered back to the society as a named function, reviewed by the
  member who checks the team's work. Agents working for weeks would then build
  their own tools.
- **Provider-hosted code execution.** For Claude, Anthropic's programmatic
  tool calling could run the script in its container while the calls still
  run here, through the same checks. That is an optimisation for one
  provider, and comes only after the built-in path is measured.

## Security Considerations

1. **The interpreter is new attack surface in the agent's process.** A bug
   that lets a script escape the interpreter reaches what the agent process
   holds: its memory, its stores, its environment and the provider keys in
   it. Phase 0 includes a review of the chosen interpreter and a suite of
   known Python sandbox escapes (introspection through dunder attributes,
   frames, imports, format strings). If the in-process interpreter does not
   pass, the script runs in a child process under RFC 0009's
   `ResourceLimiter`, with an empty environment. A shell command gets the
   environment `tool_process_env` builds, which drops every `SECURITY_*`
   variable but keeps the provider keys (ISSUE-0196); a script needs no
   variables at all.
2. **No new path to any effect.** Every effect a script has is a tool call
   that passed `admit_call` and ran through the tool's own checks. The
   `callable` list can only narrow what the agent's tools already allow.
3. **More calls per model decision.** A script makes up to `max_calls` calls
   without the model seeing each result. Text a script reads cannot change
   which code runs, since the script is fixed once written. But it can choose
   arguments, if the script uses what it read as a path or content. The
   `callable` list, the per-call path checks and the call cap bound what
   that can do.
4. **Exfiltration in one step.** Reading private data and sending it out
   with no model call in between is why `http_request` is not callable in
   Phase 1 and `shell_exec` never is.
5. **Untrusted text in the result.** Fenced as [§C](#c-what-comes-back-to-the-model)
   says, whenever a call in the script went to a fenced tool.
6. **Resource use.** Calls, wall time, memory, steps and output are each
   capped, and the turn's `event_timeout` still bounds the whole turn.
7. **The audit trail.** Each call inside a script leaves the same span,
   metrics and audit lines as a direct call. Each script adds one record on
   the `agents.tools.audit` logger: its outcome, call count, write count,
   duration and a hash of its text. The text itself is logged under the same
   rule as tool arguments (`tool_payload_capture_mode`), not always. Like
   today's tool audit lines, these reach the orchestrator's log stream, not
   its checksummed audit chain.
8. **Secrets.** The interpreter has no environment. ISSUE-0196's gap is not
   widened, since the shell is not callable.
9. **Staged writes.** The staging area lives where no tool can read or write
   it directly. Each staged file's final path is checked again by the path
   check at landing time, so a link swapped in between cannot redirect a
   write.

## Phased Implementation Plan

### Phase 0: Interpreter spike and PR plan

A spike on a branch that is not merged measures the candidates in
[§D](#d-the-interpreter) against its five requirements and runs the escape
suite. The result, with the chosen interpreter, goes into this RFC's PR plan
once it is accepted. No product code merges in Phase 0.

### Phase 1: `run_code` for personas, off by default

In order, each test-first:

1. The `code_mode` block in the agent schema, and its validation rules.
2. The `CodeRunner` interface and the chosen interpreter behind it, with
   limits.
3. The `run_code` tool: the description built from `callable`, the
   code-mode check, the calls through `admit_call`, `ToolError`.
4. The result: cap, fence, footer, the error with the calls before it, and
   the per-script audit record.
5. The persona guide and the glossary.

### Phase 2: The measurement

Not code: an experiment's pre-registration, run and result, as ruling (u)
requires ([Decision / Next Steps](#decision--next-steps)). Its outcome is
Phase 1's cut clause: if code mode does not do what the pre-registration
says, Phase 1 is removed again.

### Phase 3: Staged writes

[§G](#g-staged-writes-phase-3), behind `workspace_writes: staged`, with its
own comparison in an experiment.

## Files Touched (Estimated)

| Layer | File | Change |
|---|---|---|
| Python agents | `agents/tools/code_mode.py` (new) | `run_code`: description, code-mode check, calls through `admit_call`, result |
| Python agents | `agents/tools/code_runner.py` (new) | `CodeRunner` interface and the interpreter adapter |
| Python agents | `agents/persona_runtime/tool_round.py` | Offer `run_code` when code mode is on; run it |
| Python agents | `agents/security.py` | The fence rule for `run_code`'s result |
| Python agents | `agents/tools/staged_writes.py` (new, Phase 3) | Staging, fingerprints, journal, landing |
| Python agents | `agents/tools/builtin.py` (Phase 3) | `file_read` and `file_write` through the staging area when staged |
| Python agents | `agents/validate.py` | `callable` is offered; no `shell_exec`; `max_seconds` below `event_timeout` |
| Python agents | `agents/pyproject.toml`, the CI constraints | The interpreter dependency, pinned |
| Schemas | `schemas/agent.schema.json` | The `code_mode` block; `workspace_writes` (Phase 3) |
| Docs | `docs/guides/persona-agents.md`, `docs/ai-glossary.md` | How to turn it on; the glossary entries |
| Tests | `tests/unit/python/test_code_mode_*.py` | [Test Strategy](#test-strategy) |

No Go, Rust or proto change.

## Test Strategy

**Unit, test-first.** Each check is written as a failing test before its
code:

- Off by default: an agent without the block is offered exactly today's
  tools. A positive control turns it on and sees `run_code`, so the
  assertion can fail.
- Parity with direct calls: one table of cases (a tool not offered, one the
  task's list does not name, a permission not granted, arguments that fail
  the check, a path the tool refuses) is run once as direct calls and once
  from a script. Each case must be refused in both, with the same text.
- The code-mode check: a tool not on `callable`, `shell_exec` in any form,
  and `run_code` inside a script are refused.
- The interpreter reaches nothing: opening a file, a socket, an environment
  variable, an import, and each escape in the Phase 0 suite fail, each with a
  positive control showing the test would notice success.
- Limits: calls, wall time, memory and output, each at its edge and one past
  it.
- The result: the fence when any fenced tool was called and not otherwise,
  the footer, and the error that names the writes before it.
- A mutation table over the checks, with additive mutations as well as
  removed ones: a check moved after the call, a refusal that returns
  success, an extra tool added to the script's map.

**Integration.** A scripted `LLMClient`, mocked at the boundary, drives one
persona turn in which the model writes a script that reads three files and
writes one. The files, the spans, the metrics and the audit records are
checked.

**Live.** One manual test, a persona with code mode on, a real provider and a
multi-file task, run before the experiment's practice runs.

**Phase 3.** A turn that fails after two writes leaves both files unchanged;
one that ends cleanly lands both; a file another agent changed is not
landed; a journal left by a crash is finished at the next start.

## Open Questions

1. **Which interpreter?** Monty is the lean, on its design. Phase 0 decides
   on measurements: escape suite, limits, start time, platforms, licence,
   maturity.
2. **Windows.** Agents run in Linux containers in production, and RFC 0009
   already gives Windows only a wall-time limit. Does code mode run there, or
   refuse to turn on?
3. **`http_request` from code.** Never, or later behind a rule that a script
   which read a fenced tool's output cannot also call it?
4. **Held tools.** Refusing them inside scripts is simple. The alternative,
   pausing the script and resuming it after approval, would need the
   interpreter's state kept across turns. Is the simple rule enough?
5. **Hide the direct form?** When code mode is on, should the tools on
   `callable` still be offered as direct calls? Keeping both is the default
   here. Hiding them makes the experiment's contrast sharper but changes two
   things at once.
6. **The experiment's design.** Reusing EXP-002's projects, messages, team
   and checker is cheap and keeps everything else equal. Its hidden checks
   will be public by then, though the agents never read the repository. The
   pre-registration must say what reuse is sound, and whether the comparison
   is the society, the one agent, or both.
7. **One RFC or two?** Staged writes stand alone. They could become an RFC of
   their own at acceptance, so that each boards on its own evidence.
8. **The default limits.** 40 calls, 20 seconds and 16 000 bytes are guesses.
   Phase 0 and the practice runs should set them.

## Decision / Next Steps

**Status**: 📋 Proposed, unslotted. Nothing here boards v0.4.0, and EXP-002
runs as pre-registered: code mode is not built before it boards, and it is
off by default after.

**How it can board.** By [ruling (u)](../v0.4.x-sequencing-2026-10-21.md#rulings),
all three conditions:

1. A [goal audit](../methodology/process-glossary.md#goal-audit) proposes
   Phase 1, in a version plan or in an amendment.
2. That amendment says how it serves the goal: longer stretches of tool work
   per turn, for agents that work on one goal for weeks.
3. A merged pre-registration names the comparison that isolates it and the
   outcome that counts against it. The sketch: EXP-002's society against the
   same society with code mode on, nothing else changed; the outcome against
   is no gain in milestones reached per dollar, or more failed hidden checks.
   Calls per turn and turns that end at a limit are measured beside it.

Phase 3 boards the same way, on its own comparison.

**Next steps, in order.**

1. Review of this RFC.
2. After EXP-002's result, the next strategy review takes up whether to
   propose code mode through a goal audit.
3. If it does: the experiment's pre-registration, then the amendment.
4. Once boarded and accepted: the Phase 0 spike and the PR plan.

## Related Documentation

- [EXP-002 pre-registration](../experiments/EXP-002-preregistration.md) — the
  files-based work, the turn limits and the shipped write behaviour this RFC
  starts from.
- [RFC 0009 — Security & Sandboxing](0009-security-sandboxing.md) — the
  permission check, argument check and resource limits a script's calls
  and a child-process interpreter reuse.
- [RFC 0028 — Agent Decision Policy Engine](0028-agent-decision-policy-engine.md)
  — the hold on tool calls that need approval.
- [ISSUE-0196](../issues/ISSUE-0196-shipped-shell-allowlist-voids-the-file-and-network-rules.md)
  — why the shell is not the way to compose calls.
- [Persona agents guide](../guides/persona-agents.md) — tools, permissions
  and memory as they work today.
- [Sequencing Amendment 2026-10-21](../v0.4.x-sequencing-2026-10-21.md#rulings)
  — ruling (u), the route by which this RFC can board.
