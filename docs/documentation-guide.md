# Documentation Guide

## Context

You are updating documentation for **Persatrix** — a polyglot AI agent orchestration framework built with Go (orchestrator), Python (agents), and Rust (CLI). The project maintains documentation across architecture, specs, and configuration.

## Writing Style

**Applies to every doc and every code comment — new or changed.**

Persatrix is read by people who are not all programmers: developers at any
level, founders sizing it up for a business, researchers using it for a study,
and brand-new teammates on day one. Write so any of them can follow along.

- **Plain English.** Short sentences, everyday words. Spell out a technical
  term the first time you use it, or link the [glossary](ai-glossary.md).
- **Lead with the point.** Say what the thing does and why it matters in the
  real world before explaining how it works inside.
- **Cut everything optional.** If a sentence still makes sense without a word,
  delete the word. Drop filler like "simply", "just", "of course".
- **Show it.** One real example or command beats a paragraph describing it.

One test before you commit: *could someone who has never seen this code tell
what it's for and why it's useful?* If not, rewrite.

## Core Principles

When updating documentation:

1. **Accuracy First**: Documentation must accurately reflect the current codebase state
2. **Security Focus**: Security-related docs require extra scrutiny (agent permissions, network boundaries)
3. **Cross-Reference Integrity**: Updates may require changes to multiple related documents
4. **Consistency**: Use standardized terminology
5. **Completeness**: Update all affected docs in the same change, not just one file

## Pre-Update Checklist

Before updating any documentation, verify:

- [ ] **Current Code State**: Read the actual implementation files referenced in the doc
- [ ] **Related Docs**: Identify all docs that reference the same feature/component
- [ ] **Cross-References**: Note all internal doc links that may need updating

## Documentation Categories

### Specification Documents
**Files**: `docs/ai-agents-orchestration-spec.md`, `docs/persatrix-extension-spec.md`

These two are the April 2026 design, kept as a record. They were written
before most of the code and do not describe what is built; each says so at
its top. Current behaviour belongs in the guide or RFC for the feature.

When updating:
- Do not bring them up to date, and do not describe new behaviour in them
- Where the code contradicts a claim, add a note at the claim: dated, or
  `📋 **Planned**` for something not built, saying what is true today and
  linking the guide or source file that shows it. A reader may land in the
  middle of the file and never see the banner
- Security claims come first: a control the spec describes and the code
  lacks gets a note when it is found. The specs have not been swept line
  by line, so a claim with no note is unchecked, not confirmed
- Leave the design text as written; the audit doc compares the two specs
  with each other, not with the code. A plan written before this rule that
  schedules an edit to the design text adds a dated note at the claim
  instead

### Architecture Documentation
**Files**: `docs/diagrams/`, the Architecture section of
`AGENTS.md`, and each RFC's own design. The
architecture sections of `docs/ai-agents-orchestration-spec.md` are the April
2026 design, not the current one.

When updating:
- Verify component boundaries are accurately described
- Update data flow descriptions if gRPC/REST contracts change
- Check that module organization matches actual directory structure

### Configuration Documentation
**Files**: `config/agents.yaml`, `config/optimization.yaml`, `config/mcp-servers.yaml`

When updating:
- Validate against JSON schemas in `schemas/`
- Run `make validate` after changes
- `config/mcp-servers.yaml` has no schema yet, so `make validate` skips it;
  check it by hand. Nothing reads it until the
  [MCP bridge](ai-glossary.md#mcp-bridge) ships.
- Document permission changes carefully (deny-by-default model)

## Status Markers

Use these standardized markers consistently:

| Marker | Meaning |
|--------|---------|
| ✅ **Implemented** | Feature is complete and tested |
| 🚀 **Stable** | Proven in production (RFC lifecycle) |
| 🚧 **In Progress** | Currently being worked on (phase-level) |
| 🚧 **Implementing** | Implementation in progress (RFC lifecycle) |
| ⚠️ **Partial** | Partially implemented |
| ⚠️ **Partially Implemented** | Some phases complete, others remain (RFC lifecycle) |
| 📋 **Planned** | Designed but not yet started |
| 📋 **Proposed** | Complete and open for review (RFC lifecycle) |
| 🔮 **Future** | Post-current-phase roadmap item |

This is the full set `scripts/checks/doc_status_markers.py` accepts; the RFC
lifecycle markers are defined in [rfcs/README.md](rfcs/README.md#rfc-lifecycle).

## Ownership Map

One canonical document per topic. Link to it; do not copy from it.

| Topic | Canonical Document |
|-------|-------------------|
| The April 2026 design: a record, not a description of what is built | `docs/ai-agents-orchestration-spec.md` (core), `docs/persatrix-extension-spec.md` (personas, memory, channels, mesh); `docs/persatrix-spec-audit.md` compares the two with each other |
| How personas, memory and channels work today | `docs/guides/persona-agents.md`, `docs/guides/channels.md`, and the RFC that built each feature |
| REST routes | the code: `server.go`, `channel_routes.go`, `auth_handlers.go` and `ui.go` in `internal/server/` register them, and `auth_policy.go` says who may call each under `auth.mode: enabled`; no list is kept by hand |
| Architecture diagrams | `docs/diagrams/` (one file per diagram; conventions in [development-workflow.md §Phase 7](development-workflow.md#phase-7--documentation--diagrams)) |
| Terminology — product | `docs/ai-glossary.md` |
| Terminology — process | `docs/methodology/process-glossary.md` |
| How a release is made | `docs/methodology/release-cycle.md` |
| Scope locks, cuttable items, amendments | `docs/methodology/decisions.md` |
| PR review | `docs/methodology/review-process.md` |
| Testing layers and rules | `docs/methodology/testing-strategy.md` |
| Which rules are enforced, and how | `docs/methodology/enforcement-matrix.md` |
| Make targets, scripts, hooks, workflows | `docs/methodology/automation-catalogue.md`; the hook's steps in `docs/methodology/pre-commit-hook.md`, the workflows in `docs/methodology/github-workflows.md` |
| RFC-level lifecycle | `docs/development-workflow.md` |
| RFC format and lifecycle; live RFC table | `docs/rfcs/README.md`; `docs/rfcs/INDEX.md` (generated) |
| Internal issue tracker; live issue table | `docs/issues/README.md`; `docs/issues/INDEX.md` (generated) |
| Manual tests index and conventions | `docs/manual-tests/README.md` |
| Version status, RFC master index, merged PRs | `ROADMAP.md` |
| Version scope decisions | `docs/v0.4.x-sequencing.md`, the current line's (active amendment at the top), with any `docs/v0.4.x-sequencing-YYYY-MM-DD.md` beside it once it nears its cap; `docs/v0.3.x-sequencing.md` holds the v0.3.x line's, frozen |
| One version's plan (scope locks and release checklist inside) and its evidence | `docs/vX.Y.Z-plan.md` and `docs/manual-tests/vX.Y.Z-execution-report.md` |
| Operator and user guides | `docs/guides/` (auth, autonomous channels, channels, epochs, model providers, persona agents, sessions, web console and its channel settings, version bump, demo) |
| Log schema and observability | `docs/observability.md` |
| Golden-trace evals | `docs/evaluators-guide.md`; `evaluators/eval_sets/README.md` |
| Prompt assets | `docs/prompt-organization.md` |
| Open-core licence tiers | `docs/open-core-reserved-seams.md` (policy in RFC 0045) |
| Project strategy — standing review (direction, decision rules, review log) | `docs/project-strategy.md`; what the four September reviews found, how their disagreements were settled, the five checks the synthesis added and what became of each recommendation in `docs/project-strategy-four-reviews.md`; numbers and commands in `docs/project-strategy-evidence.md`; the record of the review held after EXP-001's result in `docs/project-strategy-review-2026-11-28.md`; the record of the review held after EXP-002's pre-registration merged in `docs/project-strategy-review-2026-12-02.md` |
| Pre-registered experiments (materials, arms, scoring, result) | `docs/experiments/EXP-NNN-*.md`; materials in `evaluators/experiments/EXP-NNN/`, and a run's published records in its `runs/` folder |
| Companion discussion documents (spawn RFCs, own no code) | `docs/memory-quality-roadmap.md`, `docs/storage-architecture-roadmap.md`, `docs/agent-runtime-vocabulary-roadmap.md`, `docs/memory-scope-axes.md` |
| Branching, commits, PR titles | `docs/BRANCHING.md` |
| Agent configuration | `config/agents.yaml` |
| Workflow definitions | `workflows/*.yaml` |
| Protobuf contracts | `proto/*.proto` |
| Contributor setup and quality gates | `CONTRIBUTING.md` |
| Security policy | `SECURITY.md` |
| Agent working rules | `AGENTS.md` at the repo root (shared source), `CLAUDE.md` beside it (Claude-specific, imports the shared file), `.github/copilot-instructions.md` (points to it), `.github/instructions/*.md` (per language; Claude Code gets the Python, Go and Rust ones through a short `CLAUDE.md` in `agents/`, `tests/`, `evaluators/`, `internal/`, `cmd/` and `cli/`) |

## Where Documents Live, and When They Freeze

| Kind | Path | Lifecycle | Template |
|------|------|-----------|----------|
| Standing reference (specs, guides, methodology, glossaries) | `docs/`, `docs/guides/`, `docs/methodology/`, `docs/diagrams/` | Edited whenever the thing they describe changes; `Last updated` bumped | — |
| RFCs and their PR plans | `docs/rfcs/NNNN-*.md`, `docs/rfcs/NNNN-pr-plan.md` | Live until `✅ Implemented`; then edited only for divergence notes and status | `rfcs/RFC_TEMPLATE.md`, `templates/PR_PLAN_TEMPLATE.md` |
| Issues | `docs/issues/ISSUE-NNNN-*.md` | Live until `resolved`; resolved files stay for `grep` | `issues/ISSUE-TEMPLATE.md` |
| Manual tests | `docs/manual-tests/MT-*.md` | Live; versioned (`v1.1`, `v1.2`) when a leg changes | `templates/MANUAL_TEST_TEMPLATE.md` |
| Version-cycle documents | `docs/vX.Y.Z-plan.md`, the one document of a patch release since ruling (e) of the sequencing Amendment 2026-09-12; v0.3.16 and earlier also wrote `-scope-locks.md`, `-plan-amendment-*.md`, `-release-prep-plan.md`, `-release-baseline.md`, `-release-checklist.md` | Edited during the cycle; **frozen once the tag PR dates the changelog**, except for the Released stamp | `templates/VERSION_PLAN_TEMPLATE.md` |
| Release evidence | `docs/manual-tests/vX.Y.Z-execution-report.md` | Written once against the tag; never edited after | `templates/EXECUTION_REPORT_TEMPLATE.md` |
| Experiments | `docs/experiments/EXP-NNN-preregistration*.md` and `EXP-NNN-result*.md`, the path strategy §4 names; a run's records in `evaluators/experiments/EXP-NNN/runs/` | The arms, the scoring and the decision arithmetic freeze when the pre-registration merges; the materials, the harness mechanics and the spend caps change only through a PR that says why, until the first scored meeting; the result is written once, and the run's records are copied in with it byte for byte and never edited | — |

**Archival rule.** A version-cycle document is *archived* when its version has
shipped — the changelog carries its dated section and the tag PR has
stamped it Released. Archived
documents are not moved (every plan is linked from ROADMAP, issues, and later
plans, and moving them would break those links); they are frozen in place.
Frozen release documents are **release evidence**, so they are exempt from the
word cap: execution reports and checklists are excluded by pattern in
`scripts/checks/file_size.py`, and plans, scope locks, amendments,
release-prep plans and baselines are excluded **once `CHANGELOG.md` carries
their version's dated heading** — written by the tag PR, before the tag
([ISSUE-0139](issues/ISSUE-0139-released-plans-have-no-archival-mechanism.md)).
Only an open patch release's plan may hold an allowlist entry, as the last
resort at the cap, and the tag PR that dates its changelog drops it.

## Historical Artifacts Policy

- ❌ **Do not** keep deprecated CI workflows, scripts, or config files — delete once replacements are active
- ❌ **Do not** leave stale status markers — update when work is done
- ❌ **Do not** keep empty placeholder directories — either populate or remove them
- ✅ **Do** consolidate any unique information into the canonical document before deleting
- ✅ **Do** update all cross-references when removing an artifact
- ✅ **Do** keep release evidence (execution reports, checklists, released plans) — these are records, not deprecated artifacts; freeze them, never trim them (see [Where Documents Live](#where-documents-live-and-when-they-freeze))

## Size Limits

| Scope | Limit | Rationale |
|-------|-------|-----------|
| **Code files** (`.go`, `.py`, `.rs`, `.js`, `.ts`, `.svelte`, `.css`, `.toml`, `.yaml`) | **A warning over 700 lines; fails over 800** | Effective code review, with no cliff at the size worth splitting |
| **Documentation files** (`.md`) | **≤ 3 000 words** | Thorough doc review |
| **RFCs** (`docs/rfcs/*.md`) | **≤ 8 000 words** | Design documents carry required sections the prose cap would punish |

When a file grows too long, **split it** into focused, single-responsibility
modules — move a stable half to its own file rather than deleting rationale
to make room ("split, don't trim").

- **A code file over 700 lines** is listed as a warning on every run and
  fails only over 800. Every line counts: code, comments and blank lines
  alike. Split it at a real seam — a part that makes sense on its own — when
  a change edits it for another reason. A split is good when the new file can
  be described without naming the file it came from. Never trim it back
  under 700, and never split files in a sweep before a release. Until ruling
  (e) of the [sequencing Amendment 2026-09-12](v0.3.x-sequencing.md#amendment-2026-09-12--close-v0316-small-then-measure-before-any-train-opens),
  500 lines was the failure itself: files piled up on it, every fix to one of
  them cost a split or a deleted comment, and splitting them by line count
  only refilled the pile. That ruling made 500 lines the warning and 800 the
  failure.
- **The warning moved from 500 lines to 700** by the maintainer's decision
  of 2026-11-21 on
  [ISSUE-0231](issues/ISSUE-0231-size-check-counts-comment-lines.md); the
  checker changed in
  [#1146](https://github.com/mkhomutov/Persatrix/pull/1146). About
  half the lines of the Go and Python code are comments, so the warning came
  at about 250 lines of code, and file lengths went on piling up just under
  500. Counting code lines only was considered and not taken: it needs a
  comment parser for each of five languages, and a miscount would fail CI.
  The failure stays at 800.
  [Ruling (ab)](v0.4.x-sequencing-2026-11-29.md#rulings) of the sequencing
  Amendment 2026-11-29 carries the new figure and amends ruling (e), whose
  own text still says 500. The plans and the comment that still give 500 as
  the mark are listed in
  [ISSUE-0288](issues/ISSUE-0288-plans-and-the-sequencing-record-still-say-500-lines.md).
- **A document** still fails one word over its cap. Split it before the cap
  arrives — at about 2 900 words for a 3 000-word cap: a document *at* the
  cap turns every later fix into deleted context. A patch release's version
  plan is the exception: it is never split, and at the cap it cuts scope or,
  as a last resort, takes an allowlist entry its tag PR drops
  ([release cycle §Phase 0](methodology/release-cycle.md#phase-0--the-plan-pr)).

**How words are counted.** `scripts/checks/file_size.py` strips YAML
front-matter and fenced code blocks before counting, so `wc -w` over-reports.
Measure with the tool:

```bash
python -c "from scripts.checks.file_size import _count_words; print(_count_words(open('docs/some-file.md').read()))"
```

The checker also prints a **near-cap** notice for files within 3 % of their
limit — for code, the last 24 lines under 800. Files that already exceeded a
cap when the gate was introduced are listed in
`scripts/checks/file_size_allowlist.py`, each with a reason and an exit
condition; execution reports, checklists, generated indexes, the notices
file and an experiment's published run records are excluded by pattern
because their length is data, not prose.
Which of these rules are enforced, and where, is in the
[enforcement matrix's documents half](methodology/enforcement-matrix-documents.md).
