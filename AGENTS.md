# Persatrix — Project Guidelines

The one entry point for AI coding agents in this repository: a rule for every
assistant goes here. `CLAUDE.md` imports this file, and
`.github/copilot-instructions.md` points to it. Agents cut a long file
without failing (Antigravity at 24 000 bytes, Codex at 32 KiB), so keep it well
under that and link to the document that owns the
detail.

Polyglot AI agent orchestration framework: **Go** orchestrator, **Python** agent runtime, **Rust** CLI. Agents communicate via gRPC (protobuf) and REST/SSE. Workflows are DAG-based YAML with Jinja2-like templating.

## Response Style

Be brief by default. Expand only when asked.

- **Answer first**, background second.
- Routine answers stop once the question is answered. Code explanations: a few points and one example.
- Reviews: list findings; skip long recap.
- Do not restate the prompt, repeat unchanged context, or add preambles.
- Ask at most one clarifying question; prefer acting on the most reasonable interpretation.
- Status updates: what changed and what comes next, briefly.
- Prefer links to existing docs over embedding large guidance text.

## Writing docs & comments

Plain English a non-programmer can follow — short, real-world purpose first.
Full rules: [Documentation Guide § Writing Style](docs/documentation-guide.md#writing-style).

## Architecture

```
CLI (Rust)  ←──REST──→  Orchestrator (Go)  ←──gRPC──→  Agents (Python)
  cli/                   cmd/orchestrator/               agents/
                         internal/                        memory/
                                                          sub_agents/
                                                          tools/
```

Component boundaries:
- **Go orchestrator** (`internal/`): scheduling, registry, security, cost, telemetry. No LLM logic.
- **Python agents** (`agents/`): LLM calls, tools, persona behavior, memory, and the sub-agent code (`agents/sub_agents/`), which only tests call so far.
- **Rust CLI** (`cli/`): thin REST client; all business logic is server-side.
- **Protos** (`proto/`): cross-language gRPC contract — change carefully.

Phased stubs: several `internal/` packages are intentional TODO stubs; ROADMAP.md shows when each is planned. Do not remove them — implement one only when ROADMAP.md schedules it for the release in progress.

## Build and Test

All commands are in the [Makefile](Makefile). Prefer Make targets.

```shell
make all            # proto + full build
make test           # all suites (Go + Python + integration)
make lint           # golangci-lint + ruff + mypy + clippy
make validate       # YAML configs against JSON schemas
make docker-up      # docker compose up -d
```

CI runs on every PR. See [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

## Running long commands

The full Python unit suite (`pytest tests/unit/python/`) takes ~5.5 min — run
it in the foreground with an explicit ≥10-min timeout. Don't run long commands
with guessed defaults, and don't pipe them through `tail`/buffering filters
when you need to detect completion: output stays empty until the run ends, so
a killed run looks identical to a live one.

`make` and the pre-commit hook run the main checkout's `.venv` Python by
default, from a linked worktree too. Outside them, call that interpreter by
its full path: the system `python3` lacks the dev dependencies. That `.venv`
imports `persatrix_agents` from the main checkout, so from a worktree
`make run-agent` and `lint-imports` see main's code, not the worktree's.
Proto regeneration must use the CI-pinned toolchain (protoc
34.1, protoc-gen-go 1.36.11, protoc-gen-go-grpc 1.6.1) — newer local tools
produce stubs that fail the staleness gate.

Detailed test invocations: `go test ./internal/planner -v -run TestName`,
`<main checkout>/.venv/bin/python -m pytest tests/unit/python/test_agents.py::test_name -v`.
`make proto-check` is the CI gate for Python stubs in sync + no orphans
(ISSUE-0023).

Among the steps of CI's Python job are what `make lint-python`,
`make test-python`, `make test-agents`, `make test-integration` and
`make proto-check` run; the job runs more besides, listed in
`.github/workflows/ci.yml`. `make test-python` does not reach `agents/tests/`;
`make test-agents` does.

## Key paths

The Python package imports as `persatrix_agents` (via `agents/pyproject.toml`);
run the agent server with `python -m persatrix_agents.server`. Every other
file is listed in [FILEMAP.md](FILEMAP.md).

## Code Conventions

Language-specific rules live in the instruction files under `.github/instructions/`. Key cross-cutting rules:

- **Agent IDs:** `^[a-z0-9][a-z0-9-]*[a-z0-9]$`
- **Persona names:** nickname-style, not human-like (e.g. `ember-owl`). Use `make generate-persona-nickname COUNT=5`.
- **Permissions:** deny-by-default. Whitelist explicitly in `config/agents.yaml`.
- **Config YAML:** always run `make validate` after editing. Schemas in `schemas/`.
- **Workflow templating:** `{{ variable }}` syntax (Jinja2-like) in a step's `input`.
- **Workflow steps always run.** A step's `condition`, `approval_required` and `approval_timeout` pass `make validate` and are then ignored: the step runs, without a pause ([ISSUE-0202](docs/issues/ISSUE-0202-workflow-condition-and-approval-validate-then-do-nothing.md)). Leave them out of a new workflow.

Key patterns: `@tool(name=...)` auto-generates a tool's parameter schema; three-tier memory (Episodic/Relationship/Working); optimization profiles in `config/optimization.yaml`.

What is checked before a tool runs (`admit_call` in `agents/tools/tool_list.py`): that the agent runs that tool at all, that a task's `allowed_tools` list allows it when the list names any tool, that the agent's config grants every permission the tool declares with `@tool(permissions=[...])`, and that the arguments fit the tool's signature and any limit it declares with `@tool(narrow=...)`. Anything else, such as which path, command or domain a call may reach, is for the tool's own body to check, as the built-in file, shell and HTTP tools do. Sub-agents are not in use, and no rule limits what one may do ([ISSUE-0285](docs/issues/ISSUE-0285-sub-agent-permission-rule-and-delegation-timeout-are-not-built.md)). The details, with the seven names a tool may declare, are in [the Python rules](.github/instructions/python-agents.instructions.md).

## TDD

All new unit-level code follows Red-Green-Refactor:

1. Write a failing test first. Confirm it fails before writing the implementation.
2. Write the minimum implementation to make it pass. Then refactor.
3. **Do not** write production code without a corresponding failing test (unit layer only).

Per-language details are in `.github/instructions/`. Key rules:
- **Go:** failing `_test.go` before `*.go`; table-driven tests; interface mocks in `internal/testutil/` (created on first use — it does not exist yet).
- **Python:** failing pytest in `tests/unit/python/` first; mock `LLMClient` at the boundary; no real network calls.
- **Rust:** `#[cfg(test)]` unit tests inline (the whole suite today); `cli/tests/` for CLI integration tests and `mockito` for HTTP mocks, both added on first use — neither exists yet.
- **Integration tests** (`tests/integration/`) are exempt — write them after the unit layer validates the pieces.

## Where to read how things work

[FILEMAP.md](FILEMAP.md) lists every tracked file. Deferred and cross-cutting findings are issues in `docs/issues/`; `make issues` lists them. `templates/personas.yaml` holds the persona archetypes that the blueprints name with `extends:`; nothing applies them yet ([ISSUE-0267](docs/issues/ISSUE-0267-extends-template-references-are-documented-and-not-built.md)).

How things work today: the guides in `docs/guides/`, [observability.md](docs/observability.md) and [ROADMAP.md](ROADMAP.md). The two specs, [ai-agents-orchestration-spec.md](docs/ai-agents-orchestration-spec.md) and [persatrix-extension-spec.md](docs/persatrix-extension-spec.md), are the April 2026 design, written before most of the code. Read them for intent, never as a description of what is built, and never to judge what protects a deployment.

## Terminology

Use the canonical terms in [`docs/ai-glossary.md`](docs/ai-glossary.md) by
default in outputs, edits, plans, and reviews.

- Glossary terms are mandatory; prefer canonical wording over ad-hoc phrasing.
- Avoid synonyms unless clarity requires one — then map back to the canonical
  term once and continue with the canonical term.
- If a user message uses a non-canonical synonym, acknowledge it once and switch
  to the canonical term in the response.
- Do not introduce new project terms without updating `docs/ai-glossary.md` in
  the same change.

## Methodology

How releases are planned, reviewed, and shipped: [docs/methodology/README.md](docs/methodology/README.md) — the release cycle (Phases 0–2: one version plan, implementation PRs, the tag PR), scope locks / cuttable items / amendments, the review process, and the process glossary. The RFC-level sub-cycle stays in [docs/development-workflow.md](docs/development-workflow.md).

**Where the release in progress stands** — which of its rows may start, in what order, and what else may land meanwhile — is in [ROADMAP.md](ROADMAP.md)'s header, the version plan it links (for v0.4.0, [the order it gives](docs/v0.4.0-plan.md#resumed-in-a-changed-order)) and the rulings of the sequencing amendments the header names. Read them before starting work on a row. This file keeps no copy of that state, because a copy goes stale between amendments.

## Status Hygiene

Follow [Status Hygiene rules](docs/development-workflow.md#status-hygiene). In brief:
- Verify consistency across RFC files, PR plans, and [ROADMAP.md](ROADMAP.md) before and after every task.
- PR merged → update PR plan checklist + RFC count immediately; the next commit made through the pre-commit hook regenerates `docs/merged-prs.md` and flips the PR's plan row (with none coming, flip it by hand), and `make plan-status-check` flags a row still saying "PR open" after that.
- All PRs for an RFC merged → RFC and ROADMAP status → `✅ Implemented`.
- New RFC → add to ROADMAP RFC Tracker.
- **Local-only files MUST NEVER be referenced** in any committed file (docs, code, comments, tests, commit messages, PR descriptions, or issue refs). "Local-only" means any path ignored by `.gitignore` — notably `docs/pr-reviews/` (PR review reports) and any other gitignored artifact. If a finding from a local review needs to be recorded, paraphrase the finding inline; do not link the source file by path or filename.

## Branching

Trunk-based. Branches: `feature/vNNN-component-description` (also `docs/`, `fix/`, `ci/`), hours to days, rebase then squash-merge to `main`. PRs target < 500 changed lines (guidance, not enforced). Release tags are cut from `main`; there are no release branches. See [BRANCHING.md](docs/BRANCHING.md).

## Before and after every task

Verify the current branch (`git branch --show-current`) — a concurrent
session may have switched it. Then status hygiene per
[ROADMAP §How to Update](ROADMAP.md#how-to-update-this-file); keep the
ROADMAP header's latest-changes note short.

## Working in this repository

- **Review before merge.** Every PR is reviewed, findings are numbered
  `F-n` and each takes one of four dispositions —
  [review process](docs/methodology/review-process.md).
- **Local-only files are never referenced** in committed files; paraphrase
  the finding instead ([the paraphrase rule](docs/methodology/review-process.md#the-paraphrase-rule)).
- **Size caps**: a code file warns over 700 lines and fails over 800 — split
  it at a real seam when you edit it for another reason, never in a sweep; a
  split is good when the new file can be described without naming the file it
  came from;
  docs ≤ 3 000 words (RFCs 8 000), split at ~2 900 — never a patch release's
  version plan ([release cycle](docs/methodology/release-cycle.md#phase-0--the-plan-pr)).
  Never trim. Measure words
  with the checker, not `wc -w` ([how](docs/documentation-guide.md#size-limits)).
- **FILEMAP.md** is regenerated by the pre-commit hook from tracked files —
  `git add` new files before committing so it sees them.
- **Version-train gate**: work slotted for a later version does not merge
  while the current release is uncut, even when asked; flag the sequencing.

## Documentation

- Methodology (release cycle, decisions, review, testing, enforcement, automation, templates): `docs/methodology/README.md`
- RFC-level lifecycle: `docs/development-workflow.md`
- Glossaries: `docs/ai-glossary.md` (product), `docs/methodology/process-glossary.md` (process)
- Branching and commits: `docs/BRANCHING.md`
- RFCs: `docs/rfcs/README.md`, live list `docs/rfcs/INDEX.md` (`make rfcs`)
- Issues: `docs/issues/README.md`, live list `docs/issues/INDEX.md` (`make issues`)
- Specs, the April 2026 design and not a description of what is built (for that: `docs/guides/`, `ROADMAP.md`): `docs/ai-agents-orchestration-spec.md`, `docs/persatrix-extension-spec.md`

## Assistant-specific files

This file is the shared source for every assistant. Claude Code reads the repo-root [CLAUDE.md](CLAUDE.md), which imports this file and adds only Claude-specific guidance. The language rules are in `.github/instructions/`, and each holds for its folders:

| Before editing in | Read |
|---|---|
| `agents/`, `tests/`, `evaluators/` | [Python rules](.github/instructions/python-agents.instructions.md) |
| `internal/`, `cmd/` | [Go rules](.github/instructions/go-orchestrator.instructions.md) |
| `cli/` | [Rust rules](.github/instructions/rust-cli.instructions.md) |
| any config YAML | [YAML rules](.github/instructions/yaml-config.instructions.md) |

Copilot applies each by its `applyTo` paths. Claude Code gets the first three from a short `CLAUDE.md` in each of those folders, which it loads when it works there. Codex, Antigravity and other assistants load none of them by themselves: open the file the table names.
