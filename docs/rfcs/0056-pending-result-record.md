---
# Allowed values are documented in README.md. The YAML front-matter is the
# source of truth read by `scripts/rfcs.py` to regenerate INDEX.md — keep
# it in sync with the bold-markdown header below (which is what GitHub
# renders for human readers).
id: RFC-0056
title: "Pending-Result Record: A Persona Agent's Next Turn Learns What Its Last Turn Could Not Report"
summary: "When a persona agent's turn ends before it can report work it did, a record keyed to the turn's session, tenant, run and acting level carries that work to the next turn with the same key, fenced as untrusted text. It is stated as requirements for a design spike. It has no switch of its own: it is built with whichever of RFC 0054 or RFC 0055 is built first."
type: feature
status: proposed
author: Maksim Khomutov
created: 2026-12-12
target: "unslotted (built with the first of RFC 0054 and RFC 0055 to board)"
---

# RFC 0056 — Pending-Result Record: A Persona Agent's Next Turn Learns What Its Last Turn Could Not Report

**Type**: feature
**Status**: 📋 Proposed
**Author**: Maksim Khomutov
**Date**: 2026-12-12
**Target**: unslotted (built with the first of [RFC 0054](0054-code-mode-tool-scripts.md) and [RFC 0055](0055-staged-writes.md) to board)
**Depends on**: none
**Relates to**: [RFC 0054](0054-code-mode-tool-scripts.md) (code mode, whose script results it carries) and [RFC 0055](0055-staged-writes.md) (staged writes, whose landed or dropped sets it reports); both began with this record inside RFC 0054, and it moved here when RFC 0054 reached its size cap

---

## Table of Contents

- [Summary](#summary)
- [Motivation](#motivation)
- [Goals](#goals)
- [Non-Goals](#non-goals)
- [Design / Implementation](#design--implementation)
  - [A. When a record is written](#a-when-a-record-is-written)
  - [B. What the record must guarantee](#b-what-the-record-must-guarantee)
  - [C. A sketch to start from](#c-a-sketch-to-start-from)
- [Security Considerations](#security-considerations)
- [Phased Implementation Plan](#phased-implementation-plan)
- [Files Touched (Estimated)](#files-touched-estimated)
- [Test Strategy](#test-strategy)
- [Open Questions](#open-questions)
- [Decision / Next Steps](#decision--next-steps)
- [Related Documentation](#related-documentation)

---

## Summary

A [persona agent](../ai-glossary.md#persona-agent) sometimes does work in a
turn that the turn never gets to report. Today a turn that passes a limit
keeps the files it wrote, but nothing tells its next turn which: one that
runs out of model calls stores its episode with no actions, and one that
times out stores none. Two proposals add cases of their own: a script whose
result was lost ([RFC 0054](0054-code-mode-tool-scripts.md)), and a set of
writes that landed, or was dropped, as its turn failed ([RFC
0055](0055-staged-writes.md)).

This RFC proposes a **pending-result record**: what the agent's next turn
must be told about such work. It is kept under a key, the turn's session,
principal, epoch and acting level, so it reaches only the next turn in the
same session, tenant and run, at the same acting level. It is shown to
that turn fenced as untrusted text, and removed once a turn that saw it ends
cleanly.

The RFC states what the record must guarantee and leaves its design to a
design spike. It has no switch and no experiment of its own: whichever of
RFC 0054 and RFC 0055 is built first builds it, under that RFC's switch.

## Motivation

**A failed turn says almost nothing.** When a persona agent's turn fails,
its failure record holds only a cause and a fixed sentence, never text from
outside: a tool result, a file's contents, or a provider's error message can
carry instructions, so none of it goes into a record that later reaches a
model. That is right, and it means the next turn cannot learn from the
failure what the failed turn did.

**Some of that work stays done.** EXP-002's pre-registration records that a
turn which passes a limit keeps the files it already wrote. RFC 0054 adds
scripts that make several writes in one tool call, and whose result can be
lost after the writes are made. RFC 0055 adds landings that can finish as
the turn is reported failed. In each case the agent's next turn should know
which writes happened, or it will redo them, contradict them, or tell a
teammate something false.

**Notes are the wrong place.** A persona agent's notes are its own: the
model writes them, recalls them and prunes them. A record the runtime
writes for the agent must not be something the model can overwrite, forget
to recall, or lose to pruning; and it must not go into working memory,
where it would reach the agent's next turn in any room.

## Goals

1. A persona agent's next turn with the same key is told what its last turn
   could not report, every time, for each way of ending that
   [§A](#a-when-a-record-is-written) names. A crash of the agent process is
   covered only for a staged set whose landing had started, by RFC 0055's
   recovery.
2. Nothing in the record reaches another session, tenant, run or acting
   level.
3. The record is untrusted text, shown fenced, and never runs as
   instructions.
4. It cannot be written, read, changed or pruned through the note tools.

## Non-Goals

- **Reporting the work's content.** The record carries a script's footer,
  with its counts of calls and writes, and the paths of files written,
  landed or dropped; it never carries a file's contents.
- **A switch of its own.** It exists only under RFC 0054's or RFC 0055's
  switch, so an agent with neither on works as today, including a turn that
  passes a limit after a direct write.
- **Task agents.** Neither RFC 0054 nor RFC 0055 runs on one.

## Design / Implementation

### A. When a record is written

- **By code mode** ([RFC 0054 §C](0054-code-mode-tool-scripts.md#c-what-comes-back-to-the-model)).
  A script's result is lost if no turn that carried it ends cleanly:
  something may cancel the turn while the script runs (its timeout, a
  timeout around it, a cancelled gRPC call, shutdown), or the turn may time
  out, fail a model call or spend its last one after `run_code` returns.
  `run_code` writes the record.
- **By staged writes** ([RFC 0055 §A](0055-staged-writes.md#a-what-staged-writes-promise)).
  A set of writes that was dropped, failed to land, or landed as its turn
  was reported failed; and the outcome recovery leaves after a crash, which
  the writing agent's next turn with that key turns into a record.

One record per key holds everything from both.

### B. What the record must guarantee

The design spike designs the record to these requirements, each with a
test:

- **Written in time.** Its writer writes it inside the turn's scope before
  the result returns or a cancellation goes through. A write already
  started in its worker thread when the turn is cancelled is listed as
  possibly landed. A landing that finishes after the cancellation
  (RFC 0055 R1) adds its entry before the agent's next turn with the key,
  or its shutdown, goes ahead, as R1 makes them wait for it.
- **Kept until told.** It is removed only once a turn that was shown it, or
  whose model calls carried the result, ends cleanly. A clean end is marked
  by a flag set where the turn loop accepts the model's final answer (the
  clean-end flag RFC 0055 also uses), never read from what `on_event` or
  `on_tick` returns: a tick that times out or that the wallet refuses
  returns a plain `DO_NOTHING`, which no failure check tells from an idle
  tick. The turn must then return that answer, and for a staged agent its
  end-of-turn read check must pass and any landing succeed.
- **Keyed.** Its key is the turn's session, principal and epoch, as every
  note has, and the level the turn reads at. A tick binds no session, and
  still does not: its key is marked as a tick's, apart from any session id,
  at `public`, so no session header or start-up session can name it, and
  the tick's own memory reads and writes keep today's session. Any other
  turn with no session (a workflow step, a message with no session header)
  uses the agent's session from start-up, as its notes do, which is
  `legacy` when none is set. One record per key, matched exactly and never
  through the `legacy` fallback note recall adds, so no other run, tenant,
  session or acting level sees it.
- **Bounded.** It holds each lost script's footer and the paths of its
  writes, and each set's paths and outcome. When that would pass the limit
  of the store it is kept in (a note holds 10 KB), the oldest entries are
  cut first, and the record says how many were cut. An entry that alone
  would pass it keeps its footer and the paths that fit, and says how many
  it left out.
- **Out of reach.** `store_note`, `update_note` and `delete_note` cannot
  write, change or remove it; no note recall returns it (neither the note
  tools nor the prompt's notes section); it never counts toward the notes
  cap or is pruned with the notes; and it is never in working memory. No
  note the model wrote through the note tools, before a switch was turned
  on or since, is read as a record.
- **Seen.** A record under the tick's key counts as something for a tick
  to act on, so the next tick reaches the model, and the tick scheduler
  runs that tick even when it has marked the agent idle. Ticks count toward
  idle as today, so an agent whose ticks keep timing out goes on trying
  while the record waits, as it does after a provider error.
- **Fenced.** The next turn with the key is shown it fenced like a tool
  result.

### C. A sketch to start from

A note under a reserved topic, in the agent's own notes table, needs no new
table: the notes table already carries session, principal and epoch, and
the note tools can refuse the topic. Today `store_note` accepts any topic,
so a note the model wrote under that topic before the switch would look
like a record; telling them apart needs a mark the note tools cannot set,
which may need a migration. The prompt builder
(`compose_prompt.py`) would show it outside working memory. The spike
checks this against every requirement, or replaces it.

## Security Considerations

1. **Untrusted text.** The record holds paths and a script's footer, which
   came from tools; it is fenced, as their results are.
2. **No leak across keys.** Strict matching on principal and epoch, as
   notes already use, keeps it inside its tenant and run; the acting level,
   matched exactly too, keeps it from any other level.
3. **No new way in.** The model cannot write a record through the note
   tools, and a note it wrote under the reserved topic before the switch is
   never read as one, so it cannot plant a record that a later turn trusts
   more than a note.
4. **The operator's view.** The writer's audit line carries counts only,
   never the paths or a hash of them, since a guessable path is found from
   its hash.

## Phased Implementation Plan

### Phase 0: Design spike

Runs inside the design spike of whichever of RFC 0054 and RFC 0055 runs
first, on a branch that is never merged. It designs the record to
[§B](#b-what-the-record-must-guarantee) and writes a test for each
requirement.

### Phase 1: Built with its first user

Built by the first of RFC 0054 and RFC 0055 to board, in that RFC's
Phase 1, under its switch. The second RFC adds its own writer.

## Files Touched (Estimated)

| Layer | File | Change |
|---|---|---|
| Python agents | `agents/memory/`, `agents/tools/memory_tools.py` | The record as the spike designs it, with the mark that tells it from a note: kept out of the notes cap and pruning; `store_note`, `update_note` and `delete_note` refuse it, and no note recall returns it |
| Python agents | `agents/persona_runtime/compose_prompt.py`, `agents/persona_runtime/notes_section.py` | The record shown to the next turn with the same key, outside working memory, and kept out of the prompt's notes section |
| Python agents | `agents/persona_runtime/__init__.py`, `agents/persona_runtime/action_loop.py` | The clean-end flag, and the record removed only when it is set; a tick's record key marked as a tick's, with the tick's session scope unchanged; a record under the tick's key counts as context in the empty-context check |
| Python agents | `agents/tick.py` | An idle agent with a record under the tick's key still gets its next tick |
| Tests | `tests/unit/python/test_pending_result_record.py` | [Test Strategy](#test-strategy) |

No Go, Rust or proto change.

## Test Strategy

**Unit, test-first**, driven through `on_event` and `on_tick`:

- Each way a turn can end that RFC 0054 or RFC 0055 names leaves a record:
  the turn's own timeout, a dispatcher's timeout, a cancelled gRPC call and
  shutdown during a script; a timeout and a failure in the model call after
  `run_code` returns, and the last model call spent; a landing that fails,
  and one that finishes as the turn is reported failed.
- It is kept when a model call read the result and the turn then failed,
  timed out after its reply, or was a tick that timed out or was refused by
  the wallet, and when a staged turn's read check or landing failed, or its
  landing finished as the turn was reported failed; it is removed once a
  turn shown it ends cleanly.
- The next turn with the same key is shown it, and a turn with another
  session, epoch or principal, or a lower or higher acting level, is not;
  a record under `legacy` is not shown to a turn in another session; with
  the start-up session `legacy`, a turn with no session sees the record the
  last such turn left. A tick's record reaches the next tick, which reaches
  the model even when the agent was idle, and no workflow step; a turn
  whose session header or start-up session spells the tick's mark does not
  see it, and a tick's notes and episodes keep today's session.
- Neither `recall_notes` nor the prompt's notes section returns it;
  `store_note`, `update_note` and `delete_note` refuse it; a note stored
  under the reserved topic before the switch was on is not read as a
  record.
- At the notes cap, writing one evicts no note, and it is not counted or
  pruned with the notes; one past its bound keeps its newest entries, says
  how many were cut, and is still stored; one entry past the bound alone
  keeps its footer and says how many paths it left out.
- A mutation table: the key's principal, epoch or acting level dropped,
  the `legacy` fallback added, removal moved before the turn's end or keyed
  to the return value, the acting level matched as "this level or above",
  the record put in working memory, the fence dropped, the note mark or
  the tick mark ignored. Each must fail a test.

## Open Questions

1. **Showing it more than once.** If the turn that was shown it fails, the
   next is shown it again. Should it say so?

## Decision / Next Steps

This RFC boards with the first of RFC 0054 and RFC 0055, under the route
that RFC boards by ([ruling (u)](../v0.4.x-sequencing-2026-10-21.md#rulings)),
and is never built alone. If the RFC that built it is later removed by its
cut clause while the other still uses it, the record stays with the other:
both RFCs' cut clauses except RFC 0056's files.

1. Review of this RFC.
2. The spike, inside the first of the two RFCs' spikes.
3. Phase 1, inside that RFC's Phase 1.

## Related Documentation

- [RFC 0054 — Code Mode](0054-code-mode-tool-scripts.md) — a script's lost
  result.
- [RFC 0055 — Staged Writes](0055-staged-writes.md) — a set's outcome.
- [EXP-002 pre-registration](../experiments/EXP-002-preregistration.md) —
  a failed turn keeps the files it wrote.
- [Glossary — Pending-Result Record](../ai-glossary.md#pending-result-record).
