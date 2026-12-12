# Contributing to Persatrix

Thank you for your interest in contributing to the Persatrix project!

## Table of Contents

- [Quality Gates & CI](#quality-gates--ci)
- [Development Setup](#development-setup)
- [Making Changes](#making-changes)
- [Pull Request Process](#pull-request-process)
- [Architecture](#architecture)

---

## Quality Gates & CI

This project enforces quality gates to ensure code quality and security. **All checks must pass before a PR can be merged.**

### Local Quality Checks

Before opening a PR, run the quality gate locally:

```bash
make test    # all test suites
make lint    # all linters
make validate # config validation
```

### CI Workflows

- **[`ci.yml`](.github/workflows/ci.yml)** — Runs on every PR and push to `main`. Twelve jobs: Go build + gofmt + pinned golangci-lint (`make lint-go`) + unit and integration tests + sanitizer sync; web console build + test; Docker build-context hygiene; proto staleness; Python lint + types + three test trees + the `stable` golden-trace replay + import direction; the Python unit tree again on Python 3.12, which the agent image runs; the bored-persona cost gate; Rust build + rustfmt + clippy + test; config validation + index freshness; docs hygiene (links, markup, markers, FILEMAP); file sizes; third-party licences. Each job's comment names the incident it guards. Which jobs branch protection requires is in the [enforcement matrix](docs/methodology/enforcement-matrix.md).
- **[`commitlint.yml`](.github/workflows/commitlint.yml)** — Enforces Conventional Commit format on PR titles, and on the commit subject of a one-commit PR, which GitHub squashes under that subject (for automated changelog generation).
- **[`scheduled-audit.yml`](.github/workflows/scheduled-audit.yml)** — Weekly check of published security advisories against the Rust crates, the Go modules, CI's Python pins and the web console's npm packages. A finding opens a `Scheduled Dependency Audit Failure` issue that names the audit and the command to re-run it.
- **[`scheduled-image-smoke.yml`](.github/workflows/scheduled-image-smoke.yml)** — Weekly: builds the product images from `main`, checks that every package in the agent image is at the version CI pins (`make image-pins-check`), and runs the offline demo with a verdict (`make smoke-offline`; no key, no spend). A failure opens a `Scheduled Image Smoke Failure` issue that names the check and its command. No job in `ci.yml` builds a product image.
- **[`perf-baseline-capture.yml`](.github/workflows/perf-baseline-capture.yml)** — Maintainer-dispatched capture of the recall-latency baseline that arms the perf gate.
- **[`python-constraints-refresh.yml`](.github/workflows/python-constraints-refresh.yml)** — Weekly: tries the newest Python releases on the Python checks and, when they pass, posts a link that opens the PR moving CI's pins in `.github/python-constraints.txt` and `.github/python-constraints-providers.txt`.
- **[`dependabot.yml`](.github/dependabot.yml)** — Monthly grouped dependency-update PRs per ecosystem, the Rust release in `cli/rust-toolchain.toml` and the Docker and compose images among them, titled `chore(deps): …` so the title check passes.

Which CI jobs branch protection requires is versioned in [`docs/methodology/branch-protection.json`](docs/methodology/branch-protection.json); `make branch-protection-show` diffs it against the live setting. Every CI job is in that set; a job that is ever left out is named in the same file as not required, with the reason.

### Pre-commit Hook

Install the git hooks to run fast checks automatically: `pre-commit` runs
the checks in `scripts/pre_commit.py`, and `commit-msg` refuses a commit
message that names a file inside `docs/pr-reviews/`, which CI would refuse
later.

```bash
python scripts/install_hooks.py            # prints where the hooks were installed
python scripts/pre_commit.py               # run manually (same checks the hook runs)
```

The hooks go wherever git reads hooks from, which is not always
`.git/hooks/`: linked worktrees share the main checkout's hooks directory,
and `core.hooksPath` overrides it entirely. Run the installer from any
worktree and it resolves the right one. Because the hooks live outside
version control, pulling a change to `scripts/install_hooks.py` does not
update them — re-run with `--force`, which overwrites both. The pre-commit
run warns when an installed hook has drifted or is missing.

The hooks run their checks with the Python that `PYTHON` names. Without it,
and with no virtual environment activated, they run the main checkout's
`.venv/bin/python`, from a linked worktree too; otherwise, or where there is
no `.venv`, the first `python3`, then `python`, on the `PATH`.

---

## Development Setup

### Prerequisites

- **Go 1.26+** — Orchestrator
- **A C compiler** (gcc or clang; MinGW-w64 on Windows) — on Linux and Windows, `make test` runs Go's race detector, which needs one
- **Python 3.11+** — Agents. Prefer 3.11–3.13: on 3.14 the pinned grpcio-tools 1.71.2 has no ready-made wheel, so pip compiles it from C++ source, which can fail ([ISSUE-0145](docs/issues/ISSUE-0145-proto-toolchain-pinned-to-protobuf-5x.md))
- **SQLite 3.35.5+** in that Python (`python -c "import sqlite3; print(sqlite3.sqlite_version)"`) — each persona's memory store is a SQLite file. A persona's agent stops at start on an older one: its memory migration 21 drops two columns, and SQLite 3.35.5 fixed defects in the column drop that could corrupt the file
- **Rust 1.86+**, through rustup — CLI. `cli/rust-toolchain.toml` pins the release CI uses, and rustup installs it the first time cargo runs in `cli/`
- **Node.js `^22.22.2 || ^24.15.0 || >=26.0.0`** — only for the web console (`make ui`, `make ui-test`): Node 22 from 22.22.2, Node 24 from 24.15.0, or Node 26 and later. `npm ci` refuses any other version, because `web/.npmrc` enforces the range in `web/package.json`
- **protoc 34.1**, with the Go plugins **protoc-gen-go v1.36.11** and **protoc-gen-go-grpc v1.6.1** — Protocol buffer compiler (for gRPC codegen). These are the versions CI pins: other versions rewrite the committed stubs, and CI's proto staleness check then fails. CI installs protoc through `.github/actions/setup-protoc`, which pins the release and its file's SHA-256
- **Windows only:** `make` — install via [GnuWin32](https://gnuwin32.sourceforge.net/packages/make.htm) or `winget install GnuWin32.Make`, then add `C:\Program Files (x86)\GnuWin32\bin` to your PATH

### Quick Start

```bash
# Create a virtual environment for the project's Python packages, and switch to it
python3 -m venv .venv
source .venv/bin/activate
# Windows PowerShell, for the two lines above: python -m venv .venv ; .venv\Scripts\Activate.ps1

# Install Python agent dependencies into it (dev mode)
make build-agents

# Build all components
make all

# Run tests
make test
```

Create the virtual environment once, and activate it in every new shell before you run `make`. The Python targets run the `python3` on your path (`python` on Windows, where a virtual environment has no `python3`), and tools such as `ruff` and `pytest` are found the same way. With none active, on Linux and macOS they run the main checkout's `.venv/bin/python` when it exists, from a linked git worktree too, which has no `.venv` of its own. Without that file they run the system `python3`, and `make build-agents` installs into it. From a linked worktree, `make build-agents` refuses to install into the main checkout's `.venv`, which every worktree shares, unless you name the interpreter.

To choose the interpreter yourself, name it by its full path: `make build-agents PYTHON="$PWD/.venv/bin/python"`. Use the full path because some targets change folder before they run it. `PYTHON` picks the interpreter only: a target that runs a tool by name, such as `make lint` with `lint-imports`, still needs the environment activated.

### Component-Specific Commands

```bash
# Go orchestrator
make build-orchestrator    # → bin/persatrix-server
make test-go               # go test ./... -v -race -cover (every Go package)

# Python agents
make build-agents          # pip install -e "./agents[dev]" into the targets' Python, at CI's pins (.github/python-constraints.txt)
make python-constraints    # after changing agents/pyproject.toml: re-resolve those pins
make build-agents-providers  # add the optional Gemini and watsonx SDKs at CI's pins, then:
make lint-providers test-providers  # check both adapters against the real SDKs
make test-python           # pytest tests/unit/python/ -v --tb=short

# Rust CLI
make build-cli             # → cli/target/release/persatrix

# Config validation
make validate              # validate YAML against JSON schemas
```

---

## Making Changes

### Branching Strategy

Trunk-based development. See [BRANCHING.md](docs/BRANCHING.md) for details.

- Branches: `feature/vNNN-component-description` for version work; `docs/`, `fix/`, `ci/` otherwise — hours to days
- Rebase onto `main`, then squash merge; release tags are cut from `main` (no release branches)
- PRs target < 500 changed lines (guidance; split code PRs, see BRANCHING §Pull requests)

### Significant Design Changes

For changes that affect architecture, cross-component interfaces, or introduce new subsystems, follow the [RFC process](docs/rfcs/README.md) before implementation. See the [Development Workflow](docs/development-workflow.md) for the RFC lifecycle, and the [Methodology](docs/methodology/README.md) for how a version is planned, reviewed, and released (the release cycle, scope locks, and the review process).

### Code Conventions

#### Go (Orchestrator)

- Structured logging with `go.uber.org/zap` (not `fmt.Sprintf`)
- Testing with `github.com/stretchr/testify`
- Race detector enabled: `go test -race`

#### Python (Agents)

- **Type hints required** — `X | None` not `Optional[X]`, `dict[str, Any]` not `Dict[str, Any]`
- **Linting:** ruff (configured in pyproject.toml)
- **Async-first:** all agent methods are `async def`
- **Testing:** pytest with `asyncio_mode = "auto"`

#### Rust (CLI)

- `clap` v4 derive macros for CLI argument parsing
- Exhaustive `match` on command enums (no catch-all `_`)
- `tokio` async runtime

### Documentation & Comments

Write docs and comments so anyone can follow them — a developer new to the
project, a founder evaluating it for their business, or a researcher using it
for their work. Use plain English, keep it short, and lead with what the thing
does in the real world and why it matters. Full rules:
[Documentation Guide § Writing Style](docs/documentation-guide.md#writing-style).

### Commit Messages

Use [Conventional Commits](https://www.conventionalcommits.org/):

```
feat: add agent health check endpoint
fix: resolve gRPC timeout on large payloads
docs: update workflow templating guide
ci: add scheduled dependency audit
refactor: extract agent registry interface
test: add integration tests for DAG executor
```

### Licensing

This repository is licensed under the Business Source License 1.1 (`BUSL-1.1`).
By submitting a contribution, you agree that your contribution will be distributed
under the same license terms as the rest of the repository, including the stated
change date and transition to Apache License, Version 2.0 in [LICENSE](LICENSE).

### Sign-off (DCO) — extracted MIT repositories

[RFC 0045](docs/rfcs/0045-open-core-extraction-policy.md) plans to extract a few
small, generically-useful primitives into standalone permissive (MIT)
repositories. **Those repositories will require a Developer Certificate of
Origin (DCO) sign-off on every contribution** — a `Signed-off-by:` line added
with `git commit -s` asserting you have the right to submit the code under the
repo's license. The DCO defends both the MIT library and the BUSL product that
consumes it against code a contributor does not own.

This is a scaffold note recorded with the dependency-direction CI gate
([RFC 0045 §B](docs/rfcs/0045-open-core-extraction-policy.md#b-the-dependency-direction-invariant)).
**This BUSL repository does not require a `Signed-off-by:` line today** — the
requirement attaches to each extracted repo when it is created (RFC 0045 §E),
and a brief legal confirmation that MIT-with-DCO inbound is cleanly consumable
in the BUSL product is the one residual open question there.

---

## Pull Request Process

1. Create a feature branch from `main`
2. Make your changes (keep PRs < 500 lines)
3. Run `make test && make lint` locally
4. Open a PR with a Conventional Commit title
5. Address review feedback
6. Squash merge once approved

### PR Checklist

- [ ] Tests pass (`make test`)
- [ ] Linters pass (`make lint`)
- [ ] Config validation passes (`make validate`)
- [ ] PR title follows Conventional Commits format
- [ ] Documentation updated if needed
- [ ] No TODO placeholders removed (they track phased development)

---

## Architecture

See [copilot-instructions.md](.github/copilot-instructions.md) for the full architecture overview.

```
CLI (Rust)  ←──REST──→  Orchestrator (Go)  ←──gRPC──→  Agents (Python)
  cli/                   cmd/orchestrator/               agents/
                         internal/                        memory/
                                                          sub_agents/
                                                          tools/
```

### Component Boundaries

- **Go orchestrator** owns workflow execution, scheduling, agent registry, cost tracking, telemetry, security gates. No LLM call logic.
- **Python agents** own LLM interaction, tool execution, persona behavior, memory, and the sub-agent code, which only tests call so far. Each agent is a gRPC service.
- **Rust CLI** is a thin client for the orchestrator's REST API. All business logic lives server-side.
- **Protos** define the gRPC contract — change carefully.
