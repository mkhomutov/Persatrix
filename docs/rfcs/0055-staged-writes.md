---
# Allowed values are documented in README.md. The YAML front-matter is the
# source of truth read by `scripts/rfcs.py` to regenerate INDEX.md — keep
# it in sync with the bold-markdown header below (which is what GitHub
# renders for human readers).
id: RFC-0055
title: "Staged Writes: A Turn's File Writes Land All or Nothing"
summary: "Let a persona agent's file writes in one turn go to a staging copy and land together when the turn ends cleanly, or not at all, under a workspace lock that every agent sharing the workspace takes. A turn whose writes cannot land posts nothing. Off by default. Unslotted: it boards only by ruling (u), on a comparison of its own."
type: feature
status: proposed
author: Maksim Khomutov
created: 2026-12-11
target: "unslotted (boards only by ruling (u), after EXP-002's result)"
depends_on:
  - RFC-0009
---

# RFC 0055 — Staged Writes: A Turn's File Writes Land All or Nothing

**Type**: feature
**Status**: 📋 Proposed
**Author**: Maksim Khomutov
**Date**: 2026-12-11
**Target**: unslotted (boards only by [ruling (u)](../v0.4.x-sequencing-2026-10-21.md#rulings), after EXP-002's result)
**Depends on**: RFC 0009 (Agent Identity, Security & Sandboxing — the path check every landed file passes again)
**Relates to**: [RFC 0054](0054-code-mode-tool-scripts.md) (code mode, whose scripts make a half-finished set of writes likelier; this RFC began as its Phase 3)

---

## Table of Contents

- [Summary](#summary)
- [Motivation](#motivation)
- [Goals](#goals)
- [Non-Goals](#non-goals)
- [Design / Implementation](#design--implementation)
  - [A. Staging](#a-staging)
  - [B. The landing folder](#b-the-landing-folder)
  - [C. When landing happens](#c-when-landing-happens)
  - [D. Landing, all or nothing](#d-landing-all-or-nothing)
  - [E. A crash halfway](#e-a-crash-halfway)
  - [F. What the next turn is told](#f-what-the-next-turn-is-told)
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
limit, hits an error or times out, it posts nothing, but the files it already
wrote stay. In a society that shares a workspace, that leaves a half-finished
set of writes for the next reader.

This RFC proposes **staged writes**. With `workspace_writes: staged` on an
agent, a turn's writes go to a staging copy. When the turn ends cleanly they
land together, or none of them does. When the turn fails, they are dropped.
A turn whose writes cannot land fails too, and posts nothing, so its messages
never describe files that did not change.

It is off by default, and it changes nothing for an agent that does not share
a workspace with a staged agent. Like [RFC 0054](0054-code-mode-tool-scripts.md),
where it began as a phase of code mode, it is unslotted and boards only by
ruling (u), on a comparison of its own.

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
   cleanly, or none of them does.
2. A write never silently undoes another agent's write made since the turn
   read or wrote the file.
3. A turn whose writes do not land posts nothing and is remembered as having
   sent nothing. Its notes are not staged and stay.
4. A crash halfway through a landing is recovered without touching any file
   another writer has changed since.
5. Off by default. An agent that shares no workspace with a staged agent
   writes exactly as today.
6. Measurable: the experiment that boards it can isolate it with one switch.

## Non-Goals

- **A database transaction.** Each file lands whole, and a journal holds the
  set together; there is no isolation between agents beyond the lock and the
  fingerprints.
- **Other tools that touch the workspace.** `shell_exec` reads and writes the
  workspace directly, around the staging area
  ([Open Question 2](#open-questions)).
- **Memory.** Notes and the other memory tiers are not staged.
- **Task agents and workflow steps.** The workflow engine is frozen
  ([ruling (x)](../v0.4.x-sequencing-2026-10-21.md#rulings)).
- **Changing EXP-002.** Its pre-registration fixes the build, and nothing that
  build leaves off by default is switched on.

## Design / Implementation

### A. Staging

With `workspace_writes: staged` on an agent (default `direct`), `file_write`
writes to a staging copy for the turn, and `file_read` in the same turn sees
the staged copy. The staging area lives in the agent's own data folder,
outside every path any agent's file permissions allow, so no tool can read or
write it. A target that exists and is not a regular file (a named pipe, a
device) is refused when the write is staged. When the turn fails (a limit,
an error, the timeout), the staged files are dropped.

The turn also takes a fingerprint of every workspace file it reads or stages,
the first time it touches it.

### B. The landing folder

A staged agent names a `landing_dir`, where the workspace lock and the
journal live. It is shared by every agent that writes to the same workspace,
and it lies outside every path any agent's file permissions allow, so no tool
can read, write or forge what is in it.

The checks, in two places:

- **When an agent starts**, it loads every agent in its config file, as it
  does today to refuse a duplicate id (`agents/server_persona.py`). It
  refuses to start if any agent's read or write paths reach a `landing_dir`
  or a staged agent's staging folder, or if an agent whose write paths
  overlap a staged agent's names no `landing_dir`, or a different one.
- **`make validate`** checks the same rules earlier.

**What changes for `direct` agents.** An agent that names a `landing_dir`
takes the workspace lock for every `file_write`, in `direct` mode as well, so
a landing and its write cannot interleave, and recovers a journal it finds
there first ([§E](#e-a-crash-halfway)). Such a write can now fail as a
tool error if the lock does not come in time. An agent that names no
`landing_dir` writes exactly as today. So staged writes change only the
agents that share a workspace with a staged agent.

### C. When landing happens

After the turn has chosen its actions and before they are handed back:
outside the turn's timeout, which cannot interrupt it, and still under the
agent's own lock, so the agent's next turn cannot start until the landing
has finished or given up.

A turn whose landing does not happen is a failed turn. It posts nothing, as a
turn that passes a limit posts nothing, so no teammate reads "budget updated"
when the budget did not land. Its failure record has a cause of its own.

The agent must also not remember a reply it never sent. Today a turn stores
its episode, with its reply, and saves its state as its last two steps, inside
the timed part of the turn (`agents/persona_runtime/action_loop.py`). For a
staged agent those two steps move after the landing. A turn that lands stores
its episode with its actions. A turn whose landing does not happen stores it
with none, as a turn that runs out of model calls is stored today.

### D. Landing, all or nothing

1. Take the workspace lock: a lock file in the landing folder, which the
   operating system holds for one process at a time. Today's write locks are
   held per path inside one process, which does not cover two agent
   processes sharing a workspace. Waiting for the lock is bounded
   (`landing_lock_seconds`, default 10). A landing that gives up drops its
   writes and fails the turn; a direct write that gives up fails as a tool
   error.
2. Recover any journal left in the landing folder ([§E](#e-a-crash-halfway)).
3. Compare the fingerprint of every file the turn read or is about to write
   with the one taken when the turn first touched it. If any differs, another
   writer changed it since, and the turn's work may rest on what it no longer
   says: nothing lands, the lock is released, and the turn fails.
4. Write a journal in the landing folder. For each target it records the
   path, whether the file existed, a copy of it as it was, and the
   fingerprints of the old and the new version.
5. For each staged file, check its final path again with the path check,
   copy it to a temporary name in the target's own folder, and rename it
   into place. Copying first means a workspace on another disk works; the
   rename within one folder is what makes each file land whole.
6. Remove the journal and release the lock.

### E. A crash halfway

A crash during step 5 leaves the journal. The operating system releases the
lock when the process dies, so other agents may write before the crashed
agent restarts. Whichever agent next takes the workspace lock therefore
recovers the journal first, for each entry in turn:

- If the agent's own path check refuses the entry's path, it skips the entry
  and keeps it in the journal, for an agent whose path check allows it, or
  for the operator.
- If the file's current fingerprint still matches the new version, the file
  gets its old copy back, or is removed if it did not exist before.
- If another writer has changed the file since, it is left alone.

The journal is removed only once every entry is restored or left alone. While
an entry stays, every agent that takes the lock logs it, and landings go on,
since the entry's file is not theirs to settle. Every recovery is logged,
with each file it restored, removed, skipped or left.

An experiment whose harness requires a restart to leave the workspace exactly
as it was, as EXP-002's does, must stop its agents cleanly between sessions
and treat a journal it finds as a fault of the run.

### F. What the next turn is told

A turn whose writes were dropped or did not land leaves two records: one
warning line on the `agents.tools.audit` logger for the operator, naming the
files and the reason (a failed turn, a changed file, a lock not taken), and a
pending-result record for the agent's next turn in the same session. That
record is the one [RFC 0054 §C](0054-code-mode-tool-scripts.md#c-what-comes-back-to-the-model)
describes for a timed-out script, and whichever RFC is built first builds it.
It is fenced like a tool result, since a path can carry text the agent read.

## Security Considerations

1. **Nothing new to reach.** The staging area and the landing folder are
   outside every path an agent's permissions allow, so a tool cannot read a
   staged file early, forge a journal, or take the lock out of turn.
2. **The path check runs again.** Each staged file's final path is checked
   at landing, under the workspace lock, and each journal path is checked
   again before recovery touches the file. That narrows the gap between the
   check and the rename; it does not close it against a process outside the
   agents' tools that swaps a link inside the workspace at that moment.
3. **Agents in other config files.** An agent checks every agent in its own
   config file when it starts. An agent configured in another file, which
   it never loads, is held only by `make validate` run over both.
4. **Denial of service.** An agent that holds the lock delays every writer
   in the workspace by at most `landing_lock_seconds`; a landing writes only
   files the turn staged, so a landing is short.
5. **The audit trail.** Every dropped set, refused landing and recovery
   leaves an audit line naming its files. Like today's tool audit lines, these
   reach the orchestrator's log stream, not its checksummed audit chain.

## Phased Implementation Plan

### Phase 1: Staged writes, off by default

In order, each test-first:

1. `workspace_writes`, `landing_dir` and `landing_lock_seconds` in the agent
   schema, the start-up check and the `make validate` rules.
2. The staging area, the fingerprints, and `file_read` and `file_write`
   through it.
3. The workspace lock, taken by every agent that names a `landing_dir`.
4. Landing and its journal; recovery.
5. Landing after the turn has chosen its actions, the moved episode and
   state steps, the failed turn and its cause, and the records for the next
   turn.
6. The persona agents guide.

### Phase 2: The measurement

Not code: an experiment's pre-registration, run and result, as ruling (u)
requires ([Decision / Next Steps](#decision--next-steps)). Its outcome is
Phase 1's cut clause: if staged writes do not do what the pre-registration
says, Phase 1 is removed again.

## Files Touched (Estimated)

| Layer | File | Change |
|---|---|---|
| Python agents | `agents/tools/staged_writes.py` (new) | Staging, fingerprints, the landing folder, workspace lock, journal, landing, recovery |
| Python agents | `agents/tools/builtin.py`, `agents/tools/bounded_io.py` | `file_read` and `file_write` through the staging area; every write by an agent that names a `landing_dir` takes the workspace lock |
| Python agents | `agents/persona_runtime/__init__.py`, `agents/persona_runtime/action_loop.py` | Landing after the turn has chosen its actions, under the agent's lock; the episode and state steps after the landing |
| Python agents | `agents/persona_types.py` | The failed-landing cause |
| Python agents | `agents/server_persona.py` | The start-up check of `landing_dir`, which stops the agent |
| Python agents | `agents/validate.py` | The rules across agents |
| Python agents | `agents/memory/`, `agents/persona_runtime/memory_context.py` | The pending-result record, if RFC 0054 has not built it |
| Schemas | `schemas/agent.schema.json` | `workspace_writes`, `landing_dir`, `landing_lock_seconds` |
| Docs | `docs/guides/persona-agents.md` | How to turn it on |
| Tests | `tests/unit/python/test_staged_writes*.py` | [Test Strategy](#test-strategy) |

No Go, Rust or proto change.

## Test Strategy

**Unit, test-first.** Each check is written as a failing test before its
code:

- Off by default: an agent without `workspace_writes` writes at once, as
  today, and an agent with no `landing_dir` takes no lock. A positive control
  turns staging on and sees the file unchanged until the turn ends.
- A turn that fails after two writes leaves both files unchanged; one that
  ends cleanly lands both.
- A turn whose target, or a file it only read, another agent changed lands
  none of its writes and posts nothing.
- The agent's memory: a turn whose landing does not happen stores its episode
  with no actions, and the next turn does not see its unsent reply.
- Two agent processes landing on one workspace never interleave, and the
  agent's next turn does not start before a landing ends.
- A landing that cannot get the lock in time drops its writes; a direct write
  that cannot fails as a tool error.
- A named pipe as a target is refused; a workspace on another disk lands.
- An agent does not start when any agent in its config file has paths that
  reach a `landing_dir` or a staging folder, and `make validate` refuses the
  same config.
- Recovery after a crash: the next lock holder restores a file it landed,
  removes a file it created, leaves a file changed since alone, skips an
  entry whose path fails its path check, and keeps the journal while that
  entry stays.
- A mutation table over the checks, with additive mutations as well as
  removed ones: a fingerprint not compared, the lock skipped by direct
  writers, a journal removed with an entry still in it, the episode stored
  before the landing.

**Integration.** A scripted `LLMClient`, mocked at the boundary, drives two
persona agents on one workspace: one turn lands, one is refused because the
other changed a file it read, and a crash between two renames is recovered.

**Live.** One manual test with a real provider and a multi-file task, run
before the experiment's practice runs.

## Open Questions

1. **How strict is the fingerprint?** Refusing a landing when any file the
   turn read has changed keeps the turn's work consistent, but in a busy
   workspace it may refuse many turns. The practice runs should count how
   often, and whether only the written files should count.
2. **`shell_exec`.** It reads and writes the workspace around the staging
   area. Should staged mode refuse to start for an agent that has it?
3. **Windows.** Lock files behave differently there. Does staged mode run
   there, or refuse to turn on?
4. **The experiment.** A comparison of its own, or a third arm beside RFC
   0054's two, which would share their cost but complicate the reading?
5. **The default wait.** `landing_lock_seconds` at 10 is a guess. The
   practice runs should set it.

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
3. A merged pre-registration names the comparison that isolates it and the
   outcome that counts against it. The sketch: two arms run fresh, on one
   commit and one model, with EXP-002's projects, messages, team and
   checker: the society as it ships, and the same society with staged writes
   on, nothing else changed. The outcome against is no fewer failed hidden
   checks, or fewer milestones reached. Turns whose writes were dropped,
   landings refused and recoveries are reported beside it, never deciding.

**Next steps, in order.**

1. Review of this RFC.
2. After EXP-002's result, the next strategy review considers it beside RFC
   0054. It can recommend a goal audit; the audit itself sits in a version
   plan or in an amendment.
3. If the audit proposes it: the experiment's pre-registration, then the
   amendment that boards Phase 1.
4. Once boarded and accepted: the PR plan and Phase 1.

## Related Documentation

- [RFC 0054 — Code Mode](0054-code-mode-tool-scripts.md) — where this
  proposal began, and the pending-result record both use.
- [EXP-002 pre-registration](../experiments/EXP-002-preregistration.md) — the
  shipped write behaviour, and the restart rule a landing journal must meet.
- [RFC 0009 — Security & Sandboxing](0009-security-sandboxing.md) — the path
  check every landed file passes again.
- [Persona agents guide](../guides/persona-agents.md) — tools, permissions
  and memory as they work today.
- [Sequencing Amendment 2026-10-21](../v0.4.x-sequencing-2026-10-21.md#rulings)
  — ruling (u), the route by which this RFC can board.
