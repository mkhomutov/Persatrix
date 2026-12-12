---
# Allowed values are documented in README.md. The YAML front-matter is the
# source of truth read by `scripts/rfcs.py` to regenerate INDEX.md — keep
# it in sync with the bold-markdown header below (which is what GitHub
# renders for human readers).
id: RFC-0054
title: "Code Mode: Agents Act Through Short Scripts"
summary: "Let a persona agent make several tool calls in one step by writing a short script, run in a restricted interpreter, whose every call passes the same checks and pre-tool checkpoint as a direct tool call. Off by default; works with every provider that takes tools; Phase 1 scripts may call only file_read, file_write and recall_notes. A companion proposal, RFC 0055, lands a turn's file writes all or nothing. Unslotted: it boards only by ruling (u), through an experiment that reuses EXP-002's projects."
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
**Target**: unslotted (boards only by [ruling (u)](../v0.4.x-sequencing-2026-10-21.md#rulings), after EXP-002's result)
**Depends on**: RFC 0009 (Agent Identity, Security & Sandboxing — the permission check and argument check every call in a script passes), RFC 0028 (Agent Decision Policy Engine — the pre-tool checkpoint, which records each call from its PR 10 and holds one that needs approval from its PR 14)
**Relates to**: RFC 0041 (typed turn events, which a script's calls emit like direct ones), RFC 0044 (golden traces, unchanged while code mode is off), RFC 0015 (pattern extraction, a later home for scripts that worked), RFC 0010 with the MCP bridge, unslotted by [ruling (m)](../v0.4.x-sequencing.md#rulings), and [RFC 0055](0055-staged-writes.md) (staged writes, which began as this RFC's Phase 3)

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
  - [G. Later directions, not phases](#g-later-directions-not-phases)
- [Security Considerations](#security-considerations)
- [Phased Implementation Plan](#phased-implementation-plan)
- [Files Touched (Estimated)](#files-touched-estimated)
- [Test Strategy](#test-strategy)
- [Open Questions](#open-questions)
- [Decision / Next Steps](#decision--next-steps)
- [Related Documentation](#related-documentation)

---

## Summary

Today a [persona agent](../ai-glossary.md#persona-agent) acts one tool call
at a time. Each round of calls costs a model call, and every result lands in
the model's message window, whether the model needs all of it or only one
line. This RFC adds **code mode**: one new tool, `run_code`, that lets the
model write a short script calling its tools as functions. In the script each
[tool](../ai-glossary.md#tool) appears as a Python function, and it is still
a tool, held to every check a tool call meets. The script runs in a
restricted interpreter that can do nothing on its own: it has no files,
network, processes, environment or clock. Every call it makes passes the same
checks a direct call does (the agent's tool list, its permissions, the task's
tool list, the argument check), goes through the same pre-tool checkpoint,
and is logged the same way. Only the script's result comes back to the
model: what it prints, the value of its last line, and a one-line footer.

An example. The persona agent that keeps a project's plan has to check
that no task in the plan goes to the site manager in the weeks the site
manager is away. Today that takes a call to read the plan, a call to read
the leave calendar, and the model reading both in full. With code mode it is one script:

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
watsonx.ai and Ollama. In Phase 1 a script may call only three tools:
`file_read`, `file_write` and `recall_notes`. A companion proposal,
[RFC 0055](0055-staged-writes.md), lands a turn's file writes only when the
turn ends cleanly, all of them or none.

The RFC is **unslotted**. It changes nothing in v0.4.0 and nothing in
EXP-002. It boards only by ruling (u): a goal audit proposes it, an amendment
says how it serves the goal and names the experiment, and that experiment's
merged pre-registration names the comparison that isolates it and the
outcome that counts against it. The
cheapest such experiment reuses EXP-002's projects and checker.

## Motivation

**The goal needs long stretches of tool work.** The project's goal is a
society of AI agents that works on hard tasks for as long as they take
([Amendment 2026-10-18](../v0.3.x-sequencing.md#amendment-2026-10-18--a-society-that-pursues-long-goals-exp-001-measures-v040-opens)).
EXP-002 tests that on eight-week projects whose work is kept in files: a
plan, a budget, a register of decisions. A persona agent there spends most of
a turn reading and rewriting files.

**A turn's limits bite on exactly that work.** As shipped, a persona agent's
turn may make 10 model calls (`max_llm_calls`), each reply holds at most
4 096 tokens, and the whole turn has 300 seconds (`event_timeout`). Each
round of tool calls is one of those model calls. A chain of calls that depend
on each other (read the plan, then the files it names, then check them, then
write the result) costs one model call per link. EXP-002's pre-registration
already had to move one setting off what ships for this reason: a speaker
keeps the floor for 120 seconds, not the default 45, "which most turns that
use tools would overrun".

**Results fill the window.** Every tool result goes into the model's
messages, on top of the [conversation window](../ai-glossary.md#conversation-window)
of 32 000 tokens that EXP-001 and EXP-002 use. A file read to find one line
costs the whole file, and stays there for the rest of the turn.

**Others have measured this.** Letting a model write code that calls tools,
instead of calling them one by one, is now common. Cloudflare's "Code Mode"
turns tool servers into a TypeScript API run in an isolated sandbox.
Anthropic reported large token savings from presenting tool servers as code,
and its API offers programmatic tool calling, where Claude's script calls the
caller's own tools from a hosted container. Several agent harnesses have
added an optional code mode. The CodeAct paper (2024) found that actions
written as code raised task success over JSON tool calls. None of this was
measured on a society of agents working for weeks, which is the claim
Persatrix exists to test. So this RFC proposes the feature and the experiment
together.

**Why not the shell or a CLI.** A model writing shell commands gets some of
the same benefit, but in Persatrix the shell is where the deny-by-default
model is weakest. The shell check reads only a command's leading words, and a
command an operator lists still gets the agent's whole environment, provider
keys included, a gap RFC 0009 Phase 4 files but does not close
([ISSUE-0196](../issues/ISSUE-0196-shipped-shell-allowlist-voids-the-file-and-network-rules.md)).
Code mode gets the composition without a shell: a script can only call tools,
and each tool keeps its own checks.

**Why not tool search.** Some clients load tool definitions only when the
model searches for them, which shrinks a prompt that carries many tools. That
is a different cost. A persona agent is offered a handful of tools, so their
definitions are small, and tool search changes neither the model call each
link of a chain costs nor the results that fill the window.

**Why not provider-hosted code execution.** Anthropic's programmatic tool
calling runs the script in Anthropic's container and works only with Claude.
Persatrix runs five providers plus an offline mock. A feature built in
Persatrix works the same on all of them. A provider-hosted path stays
possible later ([§G](#g-later-directions-not-phases)).

## Goals

1. A persona agent can make several tool calls in one step by writing a
   short script, and only the script's result reaches the model.
2. Every call inside a script passes exactly the checks a direct call
   passes, refused the same way and with the same words, goes through the
   same pre-tool checkpoint, and is recorded the same way (span, metrics, audit
   lines, the pre-tool and post-outcome decision records).
3. Code mode adds no kind of effect a direct call cannot have, and bounds how
   much scripts can do: calls per script and per turn, the bytes written per
   turn, and the size of each value a script passes to a tool.
4. Off by default, per agent, with an explicit list of the tools a script
   may call. Turning it off leaves every prompt, golden trace and experiment
   build as it was.
5. Works with every provider that takes tool definitions, with no provider
   feature required.
6. Measurable: the experiment that boards it can isolate it with one switch.

## Non-Goals

- **Running code as a tool for its own sake.** No general-purpose Python:
  no imports beyond what the interpreter builds in, no files, no network,
  no packages. A persona agent that needs to compute something heavy is out
  of scope.
- **The shell, the network or memory writes inside a script.** `shell_exec`
  can never be called from code; `http_request` and the tools that write
  memory cannot in Phase 1 ([§E](#e-configuration)).
- **Task agents.** Code mode is for persona agents, on every turn they
  take, a workflow step given to one included. Task agents run their own
  tool loop and are not covered; the workflow engine itself is frozen
  ([ruling (x)](../v0.4.x-sequencing-2026-10-21.md#rulings)).
- **The MCP bridge.** It stays unslotted. [§G](#g-later-directions-not-phases)
  says how its tools would join code mode when it comes back.
- **Exposing Persatrix to other agents** (an MCP server, or
  [RFC 0043](0043-inbound-agent-interop-endpoint.md)'s inbound endpoint).
  That is the strategy's interop question, not this RFC's.
- **Staged writes.** Landing a turn's file writes all or nothing is
  [RFC 0055](0055-staged-writes.md), which boards on its own evidence.
- **Changing EXP-002.** Its pre-registration fixes the build and the tools,
  and nothing that build leaves off by default is switched on.

## Design / Implementation

### A. What the model is offered

An agent with code mode on is offered one more tool, `run_code`, with one
parameter, `code`, a string. Its description is built at the start of each
turn from the tools a script may call in that turn: the agent's `callable`
list, less any tool the agent is not offered, any tool whose declared
permission the agent's config does not grant, and any tool the task's
`allowed_tools` leaves out. So a script is never told about a tool the turn
hides or refuses. Each tool is written as a Python signature with its real
return type and a short description written for code mode. A tool's own
description will not do: it speaks of what the model is shown, and
`file_read`'s, for one, says its text arrives inside an `<external_data>`
envelope, which a script never sees. For example:

```text
run_code(code): Run a short Python script. In it you can call:
  file_read(path: str) -> str
      Read a file the agent may read.
  file_write(path: str, content: str) -> str
      Write a file the agent may write. Replaces the whole file.
  recall_notes(query: str = "", limit: int = 10) -> list[dict]
      Search your notes; an empty query gives the most recent.
      Each note has id, topic, content, tags and access_count.
Call these with keyword arguments. A failed call raises ToolError.
What the script prints, and the value of its last line, come back to you.
Limits: 40 calls and 20 seconds a script; 80 calls a turn.
```

Names, types and which parameters are required come from the
`ToolDefinition.parameters` schema the `@tool` decorator already builds.
Default values, which that schema leaves out, come from the tool's own Python
signature. Return types cannot be read off a tool before it runs, so each
Phase 1 tool declares one, with a new optional `returns` argument to `@tool`
(a string, a string, and a list of dictionaries), and its code-mode
description with another, `script_description`. Parameters are strings,
integers, numbers and booleans today, all of which a script passes as Python
values.

The direct tools stay on offer beside `run_code`. A single read is still one
plain call; a chain becomes a script. Whether to hide the direct form of the
tools a script can call is [Open Question 5](#open-questions).

### B. How a call inside a script runs

A call to any function name, described or not, pauses the interpreter and
hands the name and
the keyword arguments back to the agent. The agent runs the call the way the
tool round runs a direct one
([`agents/persona_runtime/tool_round.py`](../../agents/persona_runtime/tool_round.py)),
in this order:

1. **The script's limits.** Every call the script attempts counts against
   the calls allowed per script and per turn before anything else runs, so a
   script that loops on calls that are refused stops at its limit; it cannot
   fill the audit log with refusals until its deadline.
2. **The same admission.** The hand-back accepts only values JSON can
   carry (strings, numbers, booleans, null, lists and dictionaries of them),
   as a model's own call does. A `ToolCall` is built with the name, the
   arguments and an id derived from the `run_code` call's id, and passed to
   `admit_call` ([`agents/tools/tool_list.py`](../../agents/tools/tool_list.py))
   with the same tool map, permissions and task tool list the turn uses. So
   the call is refused for a tool the agent is not offered, one the task's
   `allowed_tools` does not name, one whose declared permission the agent's
   config does not grant, or arguments that fail the argument check, with
   the text the model would get for a direct call. `run_code` is never on
   the map a script's calls are admitted against, so a script cannot start
   another script. When a task's `allowed_tools` list is set, `run_code`
   itself is offered only if the list names it, like any tool.
3. **The code-mode check.** An admitted call must also be to a tool on the
   agent's `callable` list and in the Phase 1 set ([§E](#e-configuration)).
   Otherwise it is refused: "`<name>` cannot be called from code". A write
   must also fit the bytes left for the turn, and every argument must fit
   `max_argument_bytes`.
4. **The pre-tool checkpoint.** The call goes through RFC 0028's pre-tool
   [decision checkpoint](../ai-glossary.md#decision-checkpoint), which will
   sit in the tool round between admission and the run (`tool_list.py` says
   so; RFC 0028's PR plan calls that place the pre-tool seat). Its PR 10
   builds it to record each call, before the run, and its post-outcome
   record after. The checkpoint records a script's call as it records a
   direct one, with two more facts: the `run_code` call it came from, and
   how many writes the script has made so far, so a policy can judge a
   script's calls together and not only one at a time. Phase 1 does not
   start until PR 10 has merged.

   **The same rule stops a script.** From Phase 1's first PR, a script's
   call is not run exactly when the tool round would not run the same call
   made directly: one rule, shared by both paths, decides. This RFC does
   not decide which checkpoint outcomes stop a call; RFC 0028 does, and
   whatever an outcome does to a direct call, it does to a script's call.
   When the rule says not to run, the script stops at once. The
   stop is not a `ToolError`: the script cannot catch it, retry the call or
   go on to another. PR 14 adds holds, for a tool call in a required-HITL
   class (PR 9 keeps tool calls off an agent's own approval list), and they
   stop a script this way with no change to code mode. The
   checkpoint opens the approval as it does for a direct call, and
   `run_code` returns the rejection a held direct call gets, naming the
   approval and saying not to retry, with the calls made before it. When
   the approval releases the call, its result reaches the persona agent's
   next turn, as for a direct call.
5. **The same run.** The call runs through the tool's `@tool` wrapper, which
   records its span and metrics. The tool's own checks (the path check in
   `file_read`, for example) run inside it as they always do.
6. **Back to the script.** A call that succeeded returns the tool's own
   data as a Python value: a string, a list or a dictionary, as the tool
   built it. It is not turned into the text the model would see, and it is
   not wrapped as untrusted text. The agent's `tool_output_bytes` cap does
   not apply to it. Today the `@tool` wrapper applies that cap to every
   call's data, and a list it cannot fit comes back as cut JSON text, so a
   script that asked for a list could be handed a string. A script's calls
   run through the wrapper with the cap off; the cap applies to `run_code`'s
   own result instead ([§C](#c-what-comes-back-to-the-model)). A tool's own
   limit still applies, such as `file_read`'s 100 KB or the 100 notes
   `recall_notes` returns at most. When a tool cuts its
   output, the result says so: `ToolResult` gains a `cut` field, which a
   tool sets from a cut helper that returns the text and whether it cut it.
   The script's result names each cut call, so a count made over a cut file
   is not mistaken for a count over the whole file. A refused or failed call
   raises `ToolError` with the text the model would get. The script can
   catch it or let it end the script. A call past step 1's call limits, the
   interpreter's own limits and a stop by the shared rule (step 4) end the
   script: none is a `ToolError`, and none can be caught.

**Where the script runs.** The interpreter's own steps never run on the
agent's event loop: a long step there would freeze the agent's gRPC server
and every other turn, and the turn's timeout, which can stop work only where
it waits, could not stop it. The steps run in a worker thread that does not
hold Python's global interpreter lock while it steps, or in a child process
if Phase 0 chooses one, under the interpreter's own deadline. Each
tool call is handed back to the event loop and run there as an ordinary
awaited call, inside a copy of the turn's context, so the tool reads the
turn's own session, request scope and acting classification. The script's
deadline is the smaller of `max_seconds` and the time left in the turn.

**When the turn's timeout fires.** The `run_code` call, a coroutine on the
event loop, drives every hand-back from the interpreter. When the timeout
cancels it, it marks the script stopped, asks the interpreter to stop, and
refuses every later hand-back, before its cancellation completes. So the
agent's lock, which the timeout releases, is never released while a call
from the script can still start. A call already running on the loop is
cancelled with the turn, as a direct call is. A worker thread still running
stops at its own deadline and can make no further call.

**Writes.** A call counts as a write when its tool declares the
`filesystem:write` or `memory:write` permission. In Phase 1 that is
`file_write` alone. The path a write names is the call's `path` argument.

### C. What comes back to the model

The `run_code` result is the script's printed output, then the value of its
last line if it has one, followed by a one-line footer: the calls the script
made, the writes among them, any call whose output its tool cut, and the
time it took. For example:

```text
1 clashes
| T14 | Order shelving | site manager | week 3 |
[run_code: 2 calls, 0 writes, 0.1 s]
```

Four rules shape it:

- **A cap.** The result is held to the agent's `tool_output_bytes` cap like
  any tool's, and to a code-mode cap of its own when that is lower
  (`code_mode.max_output_bytes`, default 16 000 bytes), so a script cannot
  flood the window by printing a whole file.
- **The untrusted-content fence.** Today the output of `file_read`,
  `http_request`, `recall_channel_messages` and `shell_exec` reaches the model
  inside an `<external_data>` envelope (`maybe_wrap_tool_content` in
  [`agents/security.py`](../../agents/security.py)), because it is other
  people's text. A script can copy that text into what it prints, into an
  error message, or into a path it writes. So if any call in the script went
  to a tool the fence covers, the whole result is fenced: the output, the
  footer and the error report alike. The tool round fences a tool's data,
  after the cap, but never its error text, so `run_code` puts its whole
  report in its data, a failed script's included, and its error field holds
  only a fixed sentence. Its result carries a flag saying whether any call
  went to a fenced tool, which the tool round reads to fence `run_code`'s
  content after capping it, so a cut cannot drop the closing tag.
- **An honest error.** A script that fails returns the error, its line, and
  every call made before it, with the path of each write: "Error on line 7:
  KeyError 'week'. Before it: 3 calls, 1 write (`/workspace/shop/plan.md`)."
  Without staged writes, a write is not undone when a later line fails, and
  the model has to know which writes landed. With them
  ([RFC 0055](0055-staged-writes.md)), a script that ends early (an error,
  a limit or a stop) has its own staged writes dropped at once, and the
  report says so.
- **A record when the model never reads the result.** A script's result
  can be lost: something may cancel the turn while the script runs (its
  timeout, a timeout around it, a cancelled gRPC call, shutdown), or the
  turn may end after `run_code` returns and before a model call reads the
  result (a timeout or a failure in that call, or the turn's last model
  call already spent). A failure record holds only its cause and a fixed
  sentence, never text from outside. So `run_code` writes a
  **pending-result record**, inside the turn's scope, before it returns
  its result or lets a cancellation through, and removes it once a turn
  whose model calls carried the result ends with its reply accepted. A
  cancelled script also
  leaves the operator one warning line on the `agents.tools.audit` logger,
  with the counts of calls and writes, never the paths or a hash of them,
  since a guessable path is found from its hash, and audit lines never
  carry argument values.

  The record is a note under a reserved topic that `store_note` refuses, that
  no note recall returns (neither the note tools nor the prompt's notes
  section), and that is kept out of the notes cap and its pruning, so it never
  pushes out a real note. No new table or migration is needed. It has a key:
  the turn's session, principal and epoch, as every note has, and the level
  the turn reads at. A tick binds no session and reads at `public`, so its key
  holds a reserved tick session at `public`; any other turn with no session (a
  workflow step, a message with no session header) uses the agent's own
  session from start-up, as its notes do. Each key has at most one record,
  holding everything its next turn must be told, from this RFC or [RFC
  0055](0055-staged-writes.md), so what a turn did at a higher level never
  reaches a lower one. The next turn with the same key, matched exactly and
  never through the `legacy` fallback note recall adds, is shown it, fenced
  like a result, with the paths of the writes, until that turn ends with its
  reply accepted. It is not a section of working memory, which would reach the
  agent's next turn in any room and could be summarised, losing its fence.

### D. The interpreter

The script runs in an interpreter that meets these requirements:

1. It reaches nothing on its own: no file system, network, processes,
   environment variables, clock or imports beyond its built-in subset, and
   no `eval`, `exec` or `compile`, so a script cannot run text it read as
   code. The only way out is a call by function name, handed to the agent
   whether or not the description named it.
2. It pauses at each such call and resumes with the result, so the agent's
   own async tool code runs the call on the event loop
   ([§B](#b-how-a-call-inside-a-script-runs)).
3. It enforces limits: wall time, a step or instruction budget, memory, and
   recursion depth. It can be stopped from outside, from another thread or
   process, before the turn's own time runs out. In a worker thread it
   releases Python's global interpreter lock while it steps, or it runs in
   a child process, so it never stalls the event loop.
4. It runs on the platforms the agents run on (Linux and macOS; Windows is
   [Open Question 2](#open-questions)), under Python 3.11 and later, with a
   licence that fits the project's.
5. It is small enough to review, and its version is pinned in the CI
   constraints like every other dependency.

Candidates, to be measured in Phase 0:

| Candidate | What it is | For | Against |
|---|---|---|---|
| **Monty** (Pydantic) | A Python-subset interpreter written in Rust, built for model-written code; pauses at external function calls | In-process, starts in microseconds, nothing reachable by default | Young; its README called it experimental when this RFC was written; only a subset of Python |
| CPython in a child process | Full Python in a separate process, calling back to the agent over a pipe | Full language | Must strip every import and builtin that reaches out; isolation depends on the OS ([Security 1](#security-considerations)); slow to start |
| WebAssembly (Pyodide in a WASM runtime) | CPython compiled to WASM | Strong isolation | Heavy dependency; slow start; async callbacks are awkward |
| A plan, not a script | A JSON list of calls where an argument can name an earlier result | Nothing to sandbox | No conditions or loops, so most of the gain is lost |

The lean is Monty behind a small `CodeRunner` interface, so a different
interpreter can replace it without touching anything else. Phase 0 decides,
on measurements, not on this table ([Open Question 1](#open-questions)).

### E. Configuration

Code mode is a block on an agent's entry in `config/agents.yaml`:

```yaml
- id: ember-owl              # an example persona agent
  type: persona
  tools: [file_read, file_write]
  permissions:
    filesystem:
      read: ["/workspace/**"]
      write: ["/workspace/**"]
    memory: {read: true}        # recall_notes declares memory:read
  code_mode:
    enabled: true
    callable: [file_read, file_write, recall_notes]
    max_calls: 40               # calls one script may make
    max_seconds: 20             # wall time of one script
    max_output_bytes: 16000     # what one script's result may hand the model
    max_calls_per_turn: 80      # calls all of a turn's scripts may make
    max_write_bytes_per_turn: 262144
    max_argument_bytes: 65536   # the largest value a script passes to a tool
```

The rules, each enforced **when the agent runs**, not only by
`make validate`, since nothing checks an agent's schema when it starts:

- **Off unless `enabled: true`.** Without the block, the agent is offered
  exactly the tools it was offered before. `run_code` is
  built for each agent whose block turns it on and is never put in the
  shared tool registry, so naming it on an agent's `tools` list offers
  nothing; the start-up check refuses that name there, so an agent that
  names it on `tools` today stops starting, which no shipped agent does.
- **The Phase 1 set.** A script may call only `file_read`, `file_write` and
  `recall_notes`, and only those of them the agent's `callable` lists. The
  set is fixed in the code-mode module, not in config. It leaves out
  `shell_exec` always, since a loop over shell commands would multiply the
  exposure ISSUE-0196 describes; `http_request`, since a script could read
  private files and post them out with no model call in between; the tools
  that write memory (`store_note`, `update_note`, `delete_note`), since
  `store_note` with a `contact:<id>` topic feeds a person's record, which
  follows them into every conversation; and `recall_channel_messages`, the
  most untrusted text a persona agent reads. Widening the set is
  [Open Question 3](#open-questions).
- **Deny by default.** `callable` must be listed; an empty or missing list
  makes code mode useless, not open.
- **A block that does not check stops the agent.** When the agent starts,
  it checks its block: unknown keys, a name outside the Phase 1 set, a limit
  that is not a positive number, `max_seconds` not below the agent's
  `event_timeout`. Any of these stops the agent at start-up with an error
  that names the reason, as a bad `resource_limits` block does
  (`agents/server_persona.py`). Turning code mode off instead would let a
  typo run an experiment's arm without it. `make validate` checks the same
  rules earlier, against `schemas/agent.schema.json`.
- **What the turn offers.** Whether a listed tool is offered is decided each
  turn, as [§A](#a-what-the-model-is-offered) says, since the note tools are
  bound to the agent and need no entry on its `tools` list.
- **Volume.** A model's direct `file_write` carries at most what one reply
  holds, 4 096 tokens as shipped. A script can build a value of any size, so each
  argument is held to `max_argument_bytes` (default 64 KB, about four
  replies), each turn's writes to `max_write_bytes_per_turn` (default
  256 KB), and each turn's script calls to `max_calls_per_turn` (default 80),
  however many `run_code` calls the turn makes.

### F. How it fits the rest of the runtime

- **Budget.** A script costs no model call. The wallet lease
  ([RFC 0023](0023-llm-call-leasing.md)) covers model calls, so it is
  unchanged; a script's CPU is held by the interpreter's limits.
- **Decision records and the hold.** Through the pre-tool checkpoint, as
  [§B](#b-how-a-call-inside-a-script-runs) step 4 says. A tool call is the
  `tool_call` action class of [RFC 0028](0028-agent-decision-policy-engine.md)
  whether a script or the model made it. When RFC 0028 Phase 2a holds a
  persona agent's call for approval, the call returns at once and is released
  into a later turn. A script cannot wait for that, so a held call stops the
  script, and the script cannot catch it ([Open Question 4](#open-questions)).
  RFC 0009's Phase 4 plan marks `file_write` as irreversible, so where an
  operator turns approvals on for irreversible tools, every script stops at
  its first write.
- **Turn events.** When [RFC 0041](0041-typed-event-taxonomy-lifecycle-callbacks.md)'s
  typed events land, a script's calls emit the same tool-call and tool-result
  events as direct ones, each naming the `run_code` call it came from.
- **Golden traces and the offline demo.** Off by default, so no golden
  changes. The offline mock provider never asks for tools, so the offline
  demo is untouched either way.

### G. Later directions, not phases

None of these is proposed for building here. Each would need its own route.

- **MCP tools as functions.** When the MCP bridge comes back, the tools it
  finds become functions in the script the same way, typed from each tool's
  input schema and, where a server declares one, its output schema. A large
  set of tools would then be described by name in the `run_code` description
  and looked up on demand, instead of every schema sitting in every prompt.
- **A library the society grows.** A script that worked could be kept as a
  reusable pattern, the kind [RFC 0015](0015-process-automation-pattern-extraction.md)'s
  pattern extraction collects, and offered back to the society as a named
  function, reviewed by the member who checks the team's work. Agents
  working for weeks would then build their own tools.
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
   pass, a child process is not enough by itself. Under the same user on
   Linux, it can still read the agent's starting environment, provider keys
   included, in `/proc/<agent pid>/environ`, and RFC 0009's
   `ResourceLimiter` limits CPU only. So the child must run as another user
   or in its own namespace, with an empty environment and a memory limit as
   well as a CPU limit. If the host cannot give that, Phase 0 fails closed:
   code mode is not built.
2. **No new kind of effect.** Every effect a script has is a tool call that
   passed `admit_call`, the code-mode check and the pre-tool checkpoint, and ran
   through the tool's own checks. The `callable` list and the Phase 1 set
   can only narrow what the agent's tools already allow.
3. **More calls per model decision.** A script makes up to `max_calls` calls
   without the model seeing each result. Text a script reads cannot become
   code, since the interpreter has no `eval`, `exec` or `compile`. But it can
   steer the script: choose arguments, if the script uses what it read as a
   path or as content, and choose which tool to call, where the script
   branches on what it read. The
   Phase 1 set, the per-call path checks and the limits bound what that can
   do. A script can still copy what the agent may read into what it may
   write, as a chain of direct calls can, without a model call in between.
4. **Leaving the agent in one step.** Reading data and sending it somewhere
   others will see it, with no model call in between, is why the Phase 1
   set leaves out `http_request`, `shell_exec`, the memory-writing tools and
   channel recall. `file_write` stays, inside the agent's write paths: a
   shared workspace is where its work is meant to go.
5. **Untrusted text in the result.** Fenced as [§C](#c-what-comes-back-to-the-model)
   says, whenever a call in the script went to a fenced tool: output, footer
   and error report alike.
6. **Resource use.** Calls, writes, bytes written and argument size are
   capped per script and per turn; wall time, memory and steps per script;
   and the turn's `event_timeout` still bounds the whole turn, since the
   interpreter never runs on the event loop.
7. **The audit trail.** Each call inside a script leaves the same span,
   metrics, audit lines and decision records as a direct call, except the
   line for a result cut to the output cap, since a script's calls run with
   the cap off. Each script
   adds one record on the `agents.tools.audit` logger: its outcome, call
   count, write count, duration and its length in bytes; not a hash, which
   would give away a short script's guessable paths. The text itself
   never goes into an audit line, as tool argument values never do. It is
   recorded only on the script's span, under the rule for tool payloads on
   spans (`tool_payload_capture_mode`). Like today's tool audit lines, the
   record reaches the orchestrator's log stream, not its checksummed audit
   chain.
8. **Secrets.** The interpreter has no environment. ISSUE-0196's gap is not
   widened, since the shell is not callable.

## Phased Implementation Plan

### Phase 0: Interpreter spike

A spike on a branch that is never merged measures the candidates in
[§D](#d-the-interpreter) against its five requirements, runs the escape
suite, and measures the default limits on EXP-002-sized files. It may run
before the RFC boards, since nothing merges; its measurements feed the
experiment's pre-registration ([Decision / Next Steps](#decision--next-steps))
and, once the RFC is accepted, its PR plan.

### Phase 1: `run_code` for persona agents, off by default

Starts only after RFC 0028's PR 10 has built the pre-tool checkpoint. The
stop by the shared rule (§B step 4) is built from the first PR and tested
with a stand-in rule; its test with a real hold is added once PR 14 has
merged. In order, each test-first:

1. The `code_mode` block in the agent schema, its start-up check that stops
   the agent, and the Phase 1 set.
2. The `CodeRunner` interface and the chosen interpreter behind it, run off
   the event loop, with limits.
3. The `run_code` tool: the description built per turn, with the declared
   return types and descriptions; the calls through the limits, admission,
   the code-mode check, the pre-tool checkpoint and the run, with the output
   cap off; the turn's context; the stop when the turn times out;
   `ToolError`; and the `cut` field on `ToolResult`.
4. The result: cap, fence over the whole report, footer, the error with the
   calls before it, the audit line, the per-script audit record, and the
   pending-result record, unless RFC 0055 has built it. If RFC 0055 is
   built, a script that ends early drops its own staged writes; whichever
   of the two RFCs is built second adds this.
5. The persona agents guide.

### Phase 2: The measurement

Not code: an experiment's pre-registration, run and result, as ruling (u)
requires ([Decision / Next Steps](#decision--next-steps)). Its outcome is
Phase 1's cut clause: if code mode does not do what the pre-registration
says, Phase 1 is removed again.

## Files Touched (Estimated)

| Layer | File | Change |
|---|---|---|
| Python agents | `agents/tools/code_mode.py` (new) | `run_code`, built per agent and kept out of the shared tool registry: the per-turn description, the Phase 1 set, the code-mode check and limits, the JSON-only hand-back, the calls, the result; the pending-result record, written inside the turn's scope before the result returns or a cancellation goes through, and the audit line on a cancellation |
| Python agents | `agents/tools/code_runner.py` (new) | `CodeRunner` interface; the interpreter adapter, off the event loop |
| Python agents | `agents/persona_runtime/tool_round.py` | Offer `run_code` when code mode is on; run a script's calls through the same admission and pre-tool checkpoint as direct calls; fence `run_code`'s content after the cap |
| Python agents | `agents/decision/` | The pre-tool and post-outcome records of a script's call, with its parent `run_code` call and the write count; the one rule, shared with the tool round, that says whether a call runs |
| Python agents | `agents/server_persona.py` | The start-up check of the `code_mode` block, which stops the agent |
| Python agents | `agents/tools/registry.py` | `ToolResult.cut` and the flag that says a result's report must be fenced; the optional `returns` and `script_description` arguments to `@tool`; a run with the output cap off, for a script's calls; a way to build a tool without putting it in the shared registry, for `run_code` |
| Python agents | `agents/tools/sandbox.py`, `agents/tools/builtin.py`, `agents/tools/memory_tools.py` | A cut helper that says whether it cut; the Phase 1 tools declare `returns` and `script_description` and set `cut` |
| Python agents | `agents/security.py` | The fence rule for `run_code`'s result |
| Python agents | `agents/memory/`, `agents/tools/memory_tools.py` | The pending-result record and its keys, unless RFC 0055 has built them, kept out of the notes cap and pruning; `store_note` refuses its topic, and no note recall returns it |
| Python agents | `agents/persona_runtime/compose_prompt.py`, `agents/persona_runtime/notes_section.py` | The record shown to the next turn with the same key, outside working memory, and kept out of the prompt's notes section |
| Python agents | `agents/persona_runtime/__init__.py` | The script's deadline from the time left in the turn |
| Python agents | `agents/persona_runtime/action_loop.py` | The pending-result record removed once a turn that carried it ends with its reply accepted |
| Python agents | `agents/validate.py` | The same rules `make validate` checks |
| Python agents | `agents/pyproject.toml`, the CI constraints | The interpreter dependency, pinned |
| Schemas | `schemas/agent.schema.json` | The `code_mode` block |
| Docs | `docs/guides/persona-agents.md` | How to turn it on |
| Tests | `tests/unit/python/test_code_mode_*.py` | [Test Strategy](#test-strategy) |

No Go, Rust or proto change.

## Test Strategy

**Unit, test-first.** Each check is written as a failing test before its
code:

- Off by default: an agent without the block is offered exactly today's
  tools, and one that names `run_code` on its `tools` list does not start.
  A positive control turns it on and sees `run_code`, so the assertion can
  fail.
- Parity with direct calls, driven through the persona agent's turn loop
  (`_on_event_inner`) with a scripted model, not by calling the code-mode
  module directly, so a turn loop that dropped the task's tool list would
  fail it. One table of cases (a tool not offered, one the task's
  `allowed_tools` does not name, a permission not granted, arguments that
  fail the check, a path the tool refuses) is run once as direct calls and
  once from a script, in a turn started by a `TASK_ASSIGNED` event that
  carries an `allowed_tools` list, with the note tools included. Each case
  must be refused in both, with the same text.
- The description: a tool the task's list leaves out, the agent is not
  offered, or whose permission the agent's config does not grant is not in
  `run_code`'s description.
- The code-mode check: a tool outside `callable`, every tool outside the
  Phase 1 set (`shell_exec`, `http_request`, the memory-writing tools,
  `recall_channel_messages`), and `run_code` inside a script are refused.
  A block that lists one of them stops the agent at start-up, with an error
  that names it.
- The decision checkpoint: a script's call gets its pre-tool record, with
  its parent and the running write count, and its post-outcome record. From
  the first PR, a stand-in rule decides for both paths: an outcome it
  stops stops a direct call and the script, and one it lets run runs in
  both. The
  script that proves the stop wraps the call in `try/except`, then retries
  it, then calls another tool: none of those later calls runs, so the test
  fails if the stop can be caught. Once PR 14 has merged, the same test
  runs with a real hold, which opens the approval and says not to retry.
- The turn's context: a turn with a session other than the default and an
  acting level above public, with notes planted outside that session and
  above that level. `recall_notes` from a script returns exactly what a
  direct call in the same turn returns, and a control that runs the call
  without the turn's context returns something else, so the test can
  fail.
- The event loop: a script that spins for its whole deadline does not stop
  another coroutine on the loop from running, and the turn's timeout ends
  the turn on time. A script that is calling tools in a loop when the turn
  times out makes no call after the timeout, counted on the tool's side.
- Values: a script gets `recall_notes`' list as a list, even a list larger
  than the agent's `tool_output_bytes` cap; a `file_read` of a file over
  100 KB is named as cut in the footer; a value JSON cannot carry, handed
  to a tool, is refused before admission.
- The pending-result record: at the notes cap, writing one evicts no note,
  and it is not counted or pruned with the notes.
- The interpreter reaches nothing: opening a file, a socket, an environment
  variable, an import, `eval`, `exec`, `compile`, and each escape in the
  Phase 0 suite fail, each with a
  positive control showing the test would notice success.
- Limits: calls per script and per turn, writes and bytes per turn, argument
  size, wall time, memory and output, each at its edge and one past it. A
  call past the call limits, and the wall-time and memory limits, end the
  script even inside a `try/except`; bytes and argument size are refused as
  a `ToolError` the script can catch.
  Refused calls count: a script that loops on a refused call stops at its
  call limit.
- The result, driven through `_on_event_inner`: the fence over output,
  footer and error report when any fenced tool was called, and not
  otherwise, with the closing tag present when the cap cuts the report; the
  error that names the writes before it.
- The record, driven through `on_event` and `on_tick`: for the turn's own
  timeout, a dispatcher's timeout, a cancelled gRPC call and shutdown during
  a script, the audit line and a record; for a timeout and a failure in the
  model call after `run_code` returns, and for the last model call spent, a
  record, kept when a model call read the result and the turn then failed,
  and removed when the turn ends with its reply accepted. The next turn
  with the same key is shown it, and a turn with another session, epoch or
  principal, the `legacy` session or a lower acting level is not; a tick's
  record reaches the next tick and no workflow step, and an empty-context
  tick does not remove it;
  neither `recall_notes` nor the prompt's notes section returns it, and
  `store_note` refuses its topic.
- A mutation table over the checks, with additive mutations as well as
  removed ones: a check moved after the run, a refusal that returns
  success, an extra tool added to the Phase 1 set, the checkpoint skipped, a hold
  turned into a `ToolError`.

**Integration.** A scripted `LLMClient`, mocked at the boundary, drives one
persona agent's turn in which the model writes a script that reads three
files and writes one. The files, the spans, the metrics, the decision
records and the audit records are checked.

**Live.** One manual test, a persona agent with code mode on, a real
provider and a multi-file task, run before the experiment's practice runs.

## Open Questions

1. **Which interpreter?** Monty is the lean, on its design. Phase 0 decides
   on measurements: escape suite, limits, start time, platforms, licence,
   maturity.
2. **Windows.** Agents run in Linux containers in production, and RFC 0009
   already gives Windows only a wall-time limit. Does code mode run there, or
   refuse to turn on?
3. **Widening the Phase 1 set.** Which tools join it later, and under what
   rule? One candidate: a script that called a source (a fenced tool, or a
   tool that reads memory) may not then call a sink that reaches someone
   else (the network, a memory write that crosses conversations, a channel).
   `http_request`, the memory-writing tools and channel recall would each
   join only under such a rule.
4. **Held calls.** Ending the script on a hold is simple. The alternative,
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
7. **Staged writes.** Settled: they are [RFC 0055](0055-staged-writes.md),
   moved out when this RFC reached its size limit, so each boards on its own
   evidence.
8. **The default limits.** The defaults in [§E](#e-configuration) are
   guesses. Phase 0 measures them, and the experiment's pre-registration
   fixes them before any scored run.

## Decision / Next Steps

**Status**: 📋 Proposed, unslotted. Nothing here boards v0.4.0, and EXP-002
runs as pre-registered: code mode is not built before it boards, and it is
off by default after.

**How it can board.** By [ruling (u)](../v0.4.x-sequencing-2026-10-21.md#rulings),
all three conditions:

1. A [goal audit](../methodology/process-glossary.md#goal-audit) proposes
   Phase 1, in a version plan or in the amendment itself.
2. That amendment says how it serves the goal: longer stretches of tool work
   per turn, for agents that work on one goal for weeks.
3. The amendment names the experiment whose result bears on it, and that
   experiment's merged pre-registration names the comparison that isolates
   it and the outcome that counts against it. The sketch: two arms run fresh, on one
   commit and one model, with EXP-002's projects, messages, team and
   checker: the society as it ships, and the same society with code mode on,
   nothing else changed. EXP-002's own arm S is not reused, since it ran on
   an older commit. The two arms get equal budgets, so the outcome against
   is no gain in milestones reached, or more failed hidden checks.
   Milestones per dollar, calls per turn and turns that end at a limit are
   reported beside it, never deciding, as in EXP-002, where a ratio would
   reward an arm for stopping early. The limits are fixed in the
   pre-registration.

[RFC 0055](0055-staged-writes.md)'s staged writes board the same way, on
their own comparison.

**Next steps, in order.**

1. Review of this RFC.
2. The Phase 0 spike, on a branch that is never merged, to measure the
   interpreter and the limits. It may run at any time.
3. After EXP-002's result, the next strategy review considers code mode. It
   can recommend a goal audit; the audit itself sits in a version plan or in
   an amendment.
4. If the audit proposes it: the experiment's pre-registration, with the
   limits fixed, then the amendment that boards Phase 1.
5. Once boarded, accepted, and RFC 0028's PR 10 merged: the PR plan and
   Phase 1. Its hold rule waits for RFC 0028's PR 14.

## Related Documentation

- [EXP-002 pre-registration](../experiments/EXP-002-preregistration.md) — the
  files-based work, the turn limits and the shipped write behaviour this RFC
  starts from.
- [RFC 0009 — Security & Sandboxing](0009-security-sandboxing.md) — the
  permission check and argument check a script's calls reuse.
- [RFC 0028 — Agent Decision Policy Engine](0028-agent-decision-policy-engine.md)
  and its [PR plan](0028-pr-plan.md) — the pre-tool checkpoint (PR 10) and
  the hold on tool calls that need approval (PR 14).
- [ISSUE-0196](../issues/ISSUE-0196-shipped-shell-allowlist-voids-the-file-and-network-rules.md)
  — why the shell is not the way to compose calls.
- [Persona agents guide](../guides/persona-agents.md) — tools, permissions
  and memory as they work today.
- [RFC 0055 — Staged Writes](0055-staged-writes.md) — a turn's file writes
  land all or nothing; it began as this RFC's Phase 3.
- [Sequencing Amendment 2026-10-21](../v0.4.x-sequencing-2026-10-21.md#rulings)
  — ruling (u), the route by which this RFC can board.
