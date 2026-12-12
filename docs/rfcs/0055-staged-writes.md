---
# Allowed values are documented in README.md. The YAML front-matter is the
# source of truth read by `scripts/rfcs.py` to regenerate INDEX.md — keep
# it in sync with the bold-markdown header below (which is what GitHub
# renders for human readers).
id: RFC-0055
title: "Staged Writes: A Turn's File Writes Land All or Nothing"
summary: "Let a persona agent's file writes in one turn go to a staging copy and land together when the turn ends cleanly, or not at all. A turn whose writes cannot land posts none of its messages. The RFC states what a landing must guarantee and leaves how to a Phase 0 design spike. Off by default. Unslotted: it boards only by ruling (u), on a comparison of its own."
type: feature
status: proposed
author: Maksim Khomutov
created: 2026-12-11
target: "unslotted (boards only by ruling (u), after EXP-002's result)"
depends_on:
  - RFC-0009
  - RFC-0028
---

# RFC 0055 — Staged Writes: A Turn's File Writes Land All or Nothing

**Type**: feature
**Status**: 📋 Proposed
**Author**: Maksim Khomutov
**Date**: 2026-12-11
**Target**: unslotted (boards only by [ruling (u)](../v0.4.x-sequencing-2026-10-21.md#rulings), after EXP-002's result)
**Depends on**: RFC 0009 (Agent Identity, Security & Sandboxing — the path check every landed file passes again), RFC 0028 (Agent Decision Policy Engine — PR 11's reader of the approval settings, and the decision records a staged write and a failed landing leave)
**Relates to**: [RFC 0054](0054-code-mode-tool-scripts.md) (code mode, whose scripts make a half-finished set of writes likelier; this RFC began as its Phase 3, and both write [RFC 0056](0056-pending-result-record.md)'s pending-result record)

---

## Table of Contents

- [Summary](#summary)
- [Motivation](#motivation)
- [Goals](#goals)
- [Non-Goals](#non-goals)
- [Design / Implementation](#design--implementation)
  - [A. What staged writes promise](#a-what-staged-writes-promise)
  - [B. Who it changes](#b-who-it-changes)
  - [C. What a landing must guarantee](#c-what-a-landing-must-guarantee)
  - [D. A sketch to start from](#d-a-sketch-to-start-from)
  - [E. Checking the configuration](#e-checking-the-configuration)
- [Security Considerations](#security-considerations)
- [Phased Implementation Plan](#phased-implementation-plan)
- [Files Touched (Estimated)](#files-touched-estimated)
- [Test Strategy](#test-strategy)
- [Open Questions](#open-questions)
- [Decision / Next Steps](#decision--next-steps)
- [Related Documentation](#related-documentation)

---

## Summary

Today a [persona agent](../ai-glossary.md#persona-agent) writes each file the
moment it calls `file_write`. If the turn then fails, because it passes a
limit, hits an error or times out, it posts none of its messages, but the
files it already wrote stay. In a society that shares a workspace, that leaves
a half-finished set of writes for the next reader.

This RFC proposes **staged writes**. With `workspace_writes: staged` on an
agent, a turn's writes go to a staging copy. When the turn ends cleanly they
**land**: they replace the files in the workspace together, or none of them
does. When the turn fails before its landing starts, they are dropped. No
cancellation stops a landing that has started: it finishes, or goes back
whole to the old files on an error, and a crash is recovered as R6 says. A
turn whose writes cannot land fails too, and posts none of the model's own
messages, so they never describe files that did not change.

Landing a set of files all or nothing, with several agent processes sharing
a workspace, is harder than it looks, and the hard part is the edge cases:
cancellation, errors halfway, readers, crashes. Review of the first
drafts found a new case in each round. So this RFC states what a landing must
guarantee ([§C](#c-what-a-landing-must-guarantee)) and leaves how to a Phase 0
design spike, as [RFC 0054](0054-code-mode-tool-scripts.md) leaves its
interpreter. It is off by default, unslotted, and boards only by ruling (u),
on a comparison of its own.

## Motivation

**A failed turn keeps its writes.** EXP-002's pre-registration records this as
how the shipped build behaves: a turn that passes a limit posts nothing, and
the files it has already written stay.

**Half a set of writes is worse than none.** EXP-002's projects keep their
work in files that depend on each other: a plan, a budget, a register of
decisions. A teammate that reads a plan whose budget was updated and whose
register was not works from a state no one meant. The hidden checks that
score a project can fail on that kind of mismatch.

**It gets likelier as turns do more.** A turn that writes several files can
fail after any of them. RFC 0054's scripts make that likelier still, since one
script can write many files and fail on its last line. The two proposals are
separate so that each can be measured, and board, on its own.

## Goals

1. A staged agent's file writes in one turn land together when the turn ends
   cleanly, or none of them does, whatever stops the turn or the landing. No
   cancellation stops a landing that has started. A set that recovery cannot
   settle waits for the operator, with its files refused (R6).
2. A staged agent's landing never silently undoes a write another agent made
   since the turn first read or wrote the file.
3. A turn whose writes do not land posts none of its messages, and changes
   nothing of the agent's own state that a turn which runs out of model calls
   would not.
4. No single read sees part of a set, and a staged turn whose reads span a
   landing fails rather than act on a mixed view.
5. Off by default. An agent that shares no workspace with a staged agent
   reads and writes exactly as today.
6. Measurable: the experiment that boards it can isolate it with one switch.

Goals 2 and 4, and the requirements behind them, hold for the agents in the
staged agent's config file; agents configured elsewhere, and processes
outside the agents, are not checked against it
([Security](#security-considerations) 2 and 3).

## Non-Goals

- **Isolation between agents.** Each turn sees the workspace as it is, plus
  its own staged files; there is no snapshot of the whole workspace.
- **Direct writers' conflicts.** An agent in `direct` mode may overwrite a
  landed file, as it may overwrite any write today.
- **Memory.** Notes and the other memory tiers are not staged.
- **Task agents staging.** Staged writes are for persona agents, on every
  turn they take, a workflow step given to one included. Task agents run
  their own tool loop and never stage: the schema allows `workspace_writes`
  only on a persona agent. The workflow engine itself is frozen
  ([ruling (x)](../v0.4.x-sequencing-2026-10-21.md#rulings)). A task agent
  that shares a staged agent's workspace is a `direct` agent, bound by
  [§B](#b-who-it-changes) and [§E](#e-checking-the-configuration) like any
  other.
- **Changing EXP-002.** Its pre-registration fixes the build, and nothing that
  build leaves off by default is switched on.

## Design / Implementation

### A. What staged writes promise

- **Staging.** With `workspace_writes: staged` on an agent (default
  `direct`), `file_write` writes to a staging copy for the turn, and
  `file_read` in the same turn sees the staged copy.
- **A clean end.** The writes land only when the turn loop accepts the
  model's final answer, after the checks that fail a reply cut off at its
  token limit. The loop sets a flag there; landing reads the flag, not the
  turn's actions, so a turn that ends as idle for any other reason (a
  wallet that refuses a model call, say) lands nothing. RFC 0056 uses the
  same flag.
- **Reads at the end.** A staged turn compares every workspace file it read
  at its end, as R5 compares them at a landing, even when it has nothing to
  land. If any changed, the turn fails as a failed landing does (below),
  since it may have acted on a mix of old and new.
- **A script that does not finish.** When an
  [RFC 0054](0054-code-mode-tool-scripts.md) script ends early inside a turn
  that goes on, by an error, a limit or a stop by RFC 0054's shared rule,
  the writes that script staged are dropped at once; the turn's other
  writes are kept, and a file the script rewrote goes back to what the
  turn staged before it.
- **A failed landing fails the turn.** It posts none of the model's
  messages, as a turn that passes a limit posts none, so no teammate reads
  "budget updated" when the budget did not land; a direct message gets the
  fixed error reply a failed turn gets today. Its failure record has a
  cause of its own, with a fixed message. The
  turn changes no more of the agent's own state than a turn that runs out of
  model calls does: its episode is stored with no actions, and no energy is
  drained for the actions it never sent. Today those steps run before the
  turn returns (`agents/persona_runtime/action_loop.py`); for a staged agent
  they move after the landing.
- **No write held for approval.** RFC 0028 returns a persona agent's held
  call at once and runs it, once released, in a later turn, outside its own
  turn's set; and RFC 0009's plan tags `file_write` as irreversible, a class
  an operator can hold. A held write would land apart from its set. So
  until a design keeps a held write inside its turn's set, a staged agent
  refuses to start where its `file_write` can be held
  ([§E](#e-checking-the-configuration)).
- **Notes stay.** Notes are not staged, so a note the failed turn wrote
  stays. The next turn is told its writes did not land, which is its chance
  to correct the note.
- **A timeout before the landing.** The turn's writes are dropped, and the
  record that says so is written before the cancellation completes, as
  RFC 0056 requires.
- **What the next turn is told.** The agent's next turn with the same key
  (session, principal, epoch and acting level) is shown which writes landed
  and which were dropped, and why, through the pending-result record of
  [RFC 0056](0056-pending-result-record.md), which keeps it until a turn
  shown it ends cleanly: the clean-end flag set, its read check at the end
  passed, any landing succeeded, and the turn returned its answer. Whichever of this RFC and RFC 0054 is
  built first builds it. The operator gets an audit line with the counts
  only, never the paths or a hash of them, as tool audit lines never carry
  argument values.

### B. Who it changes

- **Staged agents**, as [§A](#a-what-staged-writes-promise) says.
- **Agents that share a workspace with a staged agent**, in `direct` mode
  too. Their reads and writes must respect the landing
  ([§C](#c-what-a-landing-must-guarantee) R2, R3), so they can now wait, and
  a read or write can fail as a tool error if its wait runs out. A read or
  write of a set held for the operator is refused (R6), and so is a write to
  a target that is not a regular file, which today blocks on a named pipe
  (R8). An agent that shares
  no workspace with a staged agent reads and writes exactly as today.
- **Agents with `shell_exec`.** The shell check reads only a command's
  leading words
  ([ISSUE-0196](../issues/ISSUE-0196-shipped-shell-allowlist-voids-the-file-and-network-rules.md)),
  so a shell command can reach any file the agent's process can: staged
  copies, the lock, the record a landing keeps for recovery. A shell
  command still gets the provider keys too, and nothing planned limits
  which files it can reach. So staged mode refuses to start when any agent
  in its config file has `shell_exec` on its tools list.

### C. What a landing must guarantee

The Phase 0 spike designs the landing to requirements R1 to R9, and Phase 1
proves each with a test. R10 is a duty of the experiment that runs it:

- **R1 Cancellation.** No cancellation splits a landing: the turn's
  timeout, a timeout around a turn (the chat path's, a cascade's, a
  workflow step's), a cancelled gRPC call, or the agent or its gRPC server
  shutting down. Once a landing starts, no cancellation stops it, the
  episode, energy and state steps after it, or any entry it makes in the
  pending-result record, and the agent's next turn and its shutdown wait
  for them. The landing finishes, or goes back whole to
  the old files on an error (R4); a crash is recovered as R6 says. A
  landing that finished stands even when the turn is then reported failed,
  or its caller has stopped waiting. When the turn will be reported failed,
  those steps store its episode with no actions and drain no energy, as
  Goal 3 asks, and the next turn is told its writes landed and its messages
  were not sent; when only the caller stopped waiting, it is told they may
  not have gone.
- **R2 One at a time.** No two landings, recoveries or settle commands, and
  none of them and another write by an agent in the config file, interleave
  on one workspace, whether they come from different agent processes or
  from one. Today's write locks are held per path inside one
  process, which covers neither.
- **R3 Readers.** No single read by an agent in the config file that shares
  the workspace sees part of a set. A staged turn's several reads are held
  together by the comparison at its end ([§A](#a-what-staged-writes-promise));
  a `direct` agent's are not.
- **R4 Errors.** An error at any step (a full disk, a permission, a target
  that became a folder) leaves every file of the set as it was, restored
  before the turn fails. Every check and copy that can fail is done before
  the first file is replaced. An error while restoring leaves the set to
  R6's operator path, with reads and writes of it refused, as after a
  crash.
- **R5 Changed files.** A set does not land if any file the turn read or is
  about to write has changed since the turn first touched it. The comparison
  is over the whole file's content, taken from the same open file as the
  turn's read, and knows the file by its identity on disk, so a timestamp, a
  size, a read cut at 100 KB, a second name for the file, or a hard link
  cannot fool it. A read that found no file, or a target that is not a
  regular file, counts as a read of that path's absence, so a file created
  there since is a change.
- **R6 Crashes.** A crash at any moment leaves the set recoverable to all old
  or all new. What makes that possible is written durably before the first
  file is replaced. Recovery runs before any read, write or landing that
  finds a recovery record, and when an agent starts. It settles the set all
  or none and leaves no stray copies in the workspace. If a writer outside
  the agents changed a file of the set since, recovery touches none of it
  and reports the set to the operator, so no one's work is overwritten;
  until the operator settles it with a command that puts the set back all
  old or all new, a read or write of a file in that set is refused with an
  error that says why. Recovery checks each path against the path rules of
  the agent that wrote the record, as loaded from the config file, never as
  the record states them; a record that names an agent not in the file
  waits for the operator. The record keeps the writing turn's key. Recovery
  leaves the outcome beside the recovery record, never in another
  agent's memory store, and the writing agent's next turn with that key
  turns it into a pending-result record.
- **R7 Integrity.** No tool any agent in the config file can use reaches
  the staging copies, the lock, the recovery record or the outcome
  recovery leaves beside it ([Security 1](#security-considerations) covers
  other files). A recovery
  record that fails a check of its own integrity is not applied, and its
  set waits for the operator as in R6.
- **R8 No blocking targets.** A target that exists and is not a regular file
  (a named pipe, a device) is refused, for `direct` writes in a shared
  workspace too, so no write can hold the workspace for longer than its own
  bounded copy. Every wait is bounded.
- **R9 Any disk.** It works when the workspace and the agent's own files are
  on different file systems.
- **R10 Restarts.** An experiment whose harness requires a restart to leave
  the workspace exactly as it was, as EXP-002's does, stops its agents
  cleanly between sessions, and a recovery record found at start is a fault
  of the run.

### D. A sketch to start from

Not the design. The drafts this RFC grew from used:

- a staging folder beside the agent's memory store (`memory.db_path`);
- a `landing_dir` shared by the agents of one workspace, holding a lock file
  and a journal: for each target, its path, whether it existed, a copy of it
  as it was, and a hash of the old and the new content;
- landing by copying each staged file to a temporary name in the target's
  own folder, then renaming it into place, so each file lands whole;
- recovery of a journal by the next agent to take the lock.

Each round of review found a case this sketch misses: a cancellation from
outside the turn's timeout, an error between two renames, a reader during a
landing, a lock that does not exclude its own process, a journal the shell
can forge. The spike replaces it with a design that meets every requirement
in [§C](#c-what-a-landing-must-guarantee).

### E. Checking the configuration

When an agent starts, it loads every agent in its config file, as it already
does to refuse a duplicate id (`agents/server_persona.py`). A staged agent
refuses to start when:

- any agent in the file can read or write the staging copies or the landing
  folder;
- an agent that can write a path a staged agent can read or write, or read
  a path it can write, does not use the same landing folder;
- any agent in the file has `shell_exec` ([§B](#b-who-it-changes));
- the approval settings can hold its `file_write`
  ([§A](#a-what-staged-writes-promise)): `hitl.enabled` in
  `config/security.yaml`, read through RFC 0028 PR 11's reader, since no
  agent reads that file today.

Any agent refuses to start when it is a task agent with `workspace_writes`,
or has a `workspace_writes` value other than `direct` or `staged`: start-up
checks no schema, so the schema's refusal alone would let a typo run as
`direct`.

Agent paths are glob patterns, where `*` can cross a folder, with deny rules
beside them. So "can reach" and "overlap" mean that two sets of patterns can
match a common path once deny rules apply, not that one path starts with
another; how to decide that exactly is part of the spike. `make validate`
checks the same rules for each config folder it reads. It reads one folder at
a time, so agents configured in different folders are not checked against
each other.

## Security Considerations

1. **Nothing new to reach,** under R7 and the shell rule of
   [§B](#b-who-it-changes). An agent with `shell_exec` in another config
   file, which no start-up check sees, could still reach the staging copies
   and the recovery record; an operator must not run one against a staged
   workspace.
2. **The path check runs again.** Each staged file's final path is checked at
   landing, and each path in a recovery record, against the rules the
   config file gives the agent that wrote it, before recovery touches the
   file. That narrows the gap between the check and the replacement; it does
   not close it against a process outside the agents' tools that swaps a link
   inside the workspace at that moment.
3. **Agents in other config folders** are not checked against each other, at
   start-up or by `make validate` ([§E](#e-checking-the-configuration)).
4. **Waiting.** Every wait for the workspace is bounded, and a target that is
   not a regular file is refused (R8), so one agent cannot hold the workspace
   indefinitely.
5. **The audit trail.** Every dropped set, refused landing and recovery
   leaves an audit line with counts only, never the paths or a hash of
   them, as in [§A](#a-what-staged-writes-promise). Like today's tool
   audit lines, these reach the orchestrator's log stream, not its
   checksummed audit chain.

## Phased Implementation Plan

### Phase 0: Design spike

A spike on a branch that is never merged designs the landing, the lock and
recovery to the requirements of [§C](#c-what-a-landing-must-guarantee), and
writes a test for each: a crash as a killed child process at every step, a
cross-disk landing forced by the error a rename across file systems gives, an
interleaving driven step by step rather than by timing, a second landing from
the same process, a cancellation from each source R1 names. It also settles
how to decide that two sets of path patterns overlap, and runs RFC 0056's
spike if RFC 0054's has not. The result goes into this RFC's PR plan once
it is accepted. It may run before the RFC boards, since nothing merges.

### Phase 1: Staged writes, off by default

Starts after RFC 0028's PR 11, whose reader the approval check needs. A
staged write's post-outcome record says it was staged, not written, and a
failed landing or read check writes a `defer` record with its reason, as RFC
0028's PR 5 does at every early return it lists. In order, each test-first:

1. `workspace_writes` and the landing folder in the agent schema, the
   start-up checks and the `make validate` rules.
2. Staging, and `file_read` and `file_write` through it. If RFC 0054 is
   built, a script's staged writes dropped when it does not finish; whichever
   of the two RFCs is built second adds this.
3. The landing, the lock and recovery, as the spike designed them, for
   staged and `direct` agents sharing a workspace, and the operator's
   command that settles a set recovery left.
4. The clean-end flag, unless RFC 0054 has built it, the failed turn and its
   cause, the episode, energy and state steps and the record entry after the
   landing, and the shutdown that waits for a landing.
5. RFC 0056's pending-result record, unless RFC 0054 has built it, its
   entries for a set, and the audit lines.
6. The persona agents guide.

### Phase 2: The measurement

Not code: an experiment's pre-registration, run and result, as ruling (u)
requires ([Decision / Next Steps](#decision--next-steps)). Its outcome is
Phase 1's cut clause: if staged writes do not do what the pre-registration
says, Phase 1 is removed again, except RFC 0056's record while RFC 0054
uses it.

## Files Touched (Estimated)

| Layer | File | Change |
|---|---|---|
| Python agents | `agents/tools/staged_writes.py` (new) | Staging, the landing, the lock and recovery, as the spike designs them; the operator's settle command |
| Python agents | `agents/tools/builtin.py`, `agents/tools/bounded_io.py` | `file_read` and `file_write` through the staging area; reads and writes in a shared workspace respect the landing; non-regular targets refused |
| Python agents | `agents/persona_runtime/__init__.py`, `agents/persona_runtime/action_loop.py` | The clean-end flag; the comparison of a turn's reads at its end; landing under the agent's lock; the episode, energy and state steps after it |
| Python agents | `agents/event_loop.py`, `agents/dispatch.py`, `agents/action_executor.py`, `agents/server_servicers.py`, `agents/server_persona.py`, `agents/server.py` | A landing in progress survives the timeouts around a turn and is waited for at shutdown |
| Python agents | `agents/persona_types.py` | The failed-landing cause |
| Python agents | `agents/server_persona.py`, `agents/decision/` | The start-up checks across the config file; the approval settings from `config/security.yaml`, through RFC 0028 PR 11's reader |
| Python agents | `agents/validate.py` | The same checks for `make validate` |
| Python agents | RFC 0056's files | The pending-result record, if RFC 0054 has not built it |
| Schemas | `schemas/agent.schema.json` | `workspace_writes` on persona agents only, `landing_dir`, the wait bound |
| Docs | `docs/guides/persona-agents.md` | How to turn it on |
| Tests | `tests/unit/python/test_staged_writes*.py` | [Test Strategy](#test-strategy) |

No Go, Rust or proto change.

## Test Strategy

**Unit, test-first.** Each of R1 to R9 in [§C](#c-what-a-landing-must-guarantee)
gets the test the spike wrote for it. Beside those:

- Off by default: an agent without `workspace_writes` writes at once, as
  today, and an agent that shares no workspace with a staged agent waits for
  nothing. A positive control turns staging on and sees the file unchanged
  until the turn ends.
- A turn that fails after two writes leaves both files unchanged; one that
  ends cleanly lands both; one that ends as idle because the wallet refused a
  model call lands neither.
- A turn whose target, or a file it only read, another agent changed lands
  none of its writes and posts none of its messages; a staged turn that only
  read, and read a file that changed before its end, fails too.
- A reply cut off at its token limit sets no clean-end flag.
- If RFC 0054 is built: a script that does not finish drops its own staged
  writes, the turn's other writes land, and a file the script rewrote lands
  as the turn staged it before the script.
- A file read as missing, then created by another agent's landing, blocks
  the turn's own landing.
- A turn timed out before its landing lands nothing and stores no episode
  beyond today's, and the next turn with the same key is told its writes
  were dropped.
- Two agents starting on one recovery record recover it once.
- A turn whose timeout fires during its landing keeps the landed writes,
  stores its episode with no actions, drains no energy, and the next turn
  is told its writes landed and its messages were not sent; one whose
  caller stopped waiting keeps them too, and the next turn is told its
  messages may not have gone.
- A read-only staged turn whose end-of-turn read check fails posts none of
  its messages and stores its episode with no actions.
- A set that recovery leaves for the operator refuses reads and writes of
  its files until the operator's command settles it, and then they resume.
- A crash after a landing: recovery leaves the next turn with the same key
  a record of what became of the set.
- The agent's own state: a turn whose landing fails stores its
  episode with no actions, drains no energy, and the next turn does not see
  its unsent reply; it is shown which writes were dropped.
- Configuration: a staged agent does not start when another agent in its
  file can reach its landing folder, can write a path it reads or writes,
  or read a path it writes, without sharing the folder, or has
  `shell_exec`, or where its `file_write` can be held for approval; a task
  agent counts like any other; and an agent does not start when it is a
  task agent with `workspace_writes` or has a value other than `direct` or
  `staged`;
  `make validate` refuses the same file.
- A mutation table over the checks, with additive mutations as well as
  removed ones: a comparison skipped, the lock skipped by `direct` writers or
  by readers, a recovery that settles part of a set, the episode stored
  before the landing, a landing started without the clean-end flag.

**Integration.** A scripted `LLMClient`, mocked at the boundary, drives two
persona agents on one workspace: one turn lands, one is refused because the
other changed a file it read, and a landing killed between two replacements
is recovered.

**Live.** One manual test with a real provider and a multi-file task, run
before the experiment's practice runs.

## Open Questions

1. **How strict is the comparison?** Refusing a landing when any file the
   turn read has changed keeps the turn's work consistent, but in a busy
   workspace it may refuse many turns. The practice runs should count how
   often, and whether only the written files should count, which would
   give up Goal 4's second clause and the read check at a turn's end.
2. **The shell.** If a later change limits which files a shell command can
   reach, which nothing planned today does, can the refusal of
   [§B](#b-who-it-changes) be lifted?
3. **Windows.** File locks and renames behave differently there. Does staged
   mode run there, or refuse to turn on?
4. **The experiment.** A comparison of its own, or a third arm beside RFC
   0054's two, which would share their cost but complicate the reading?
5. **The default wait.** The spike and the practice runs should set it.

## Decision / Next Steps

**Status**: 📋 Proposed, unslotted. Nothing here boards v0.4.0, and EXP-002
runs as pre-registered.

**How it can board.** By [ruling (u)](../v0.4.x-sequencing-2026-10-21.md#rulings),
all three conditions:

1. A [goal audit](../methodology/process-glossary.md#goal-audit) proposes
   Phase 1, in a version plan or in the amendment itself.
2. That amendment says how it serves the goal: work that stays consistent
   across a team's files when a turn fails, for agents that work on one goal
   for weeks.
3. The amendment names the experiment whose result bears on it, and that
   experiment's merged pre-registration names the comparison that isolates
   it and the outcome that counts against it. The sketch: two arms run
   fresh, on one commit and one model, with EXP-002's projects, messages,
   team and checker: the society as it ships, and the same society with
   staged writes on, nothing else changed. The outcome against is no fewer
   failed hidden checks, or fewer milestones reached. Turns whose writes were
   dropped, landings refused and recoveries are reported beside it, never
   deciding.

**Next steps, in order.**

1. Review of this RFC.
2. The Phase 0 spike, on a branch that is never merged. It may run at any
   time.
3. After EXP-002's result, the next strategy review considers it beside RFC
   0054. It can recommend a goal audit; the audit itself sits in a version
   plan or in an amendment.
4. If the audit proposes it: the experiment's pre-registration, then the
   amendment that boards Phase 1.
5. Once boarded and accepted: the PR plan, from the spike's design, and
   Phase 1.

## Related Documentation

- [RFC 0054 — Code Mode](0054-code-mode-tool-scripts.md) — where this
  proposal began.
- [RFC 0056 — Pending-Result Record](0056-pending-result-record.md) — what
  the next turn is told about a set that landed, was dropped or did not
  land.
- [EXP-002 pre-registration](../experiments/EXP-002-preregistration.md) — the
  shipped write behaviour, and the restart rule a landing must meet.
- [RFC 0009 — Security & Sandboxing](0009-security-sandboxing.md) — the path
  check every landed file passes again.
- [ISSUE-0196](../issues/ISSUE-0196-shipped-shell-allowlist-voids-the-file-and-network-rules.md)
  — why an agent with `shell_exec` can reach the landing's own files.
- [Persona agents guide](../guides/persona-agents.md) — tools, permissions
  and memory as they work today.
- [Sequencing Amendment 2026-10-21](../v0.4.x-sequencing-2026-10-21.md#rulings)
  — ruling (u), the route by which this RFC can board.
