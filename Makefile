.PHONY: all build build-orchestrator build-orchestrator-ui ui ui-test ui-html-check build-cli build-agents uv-install python-constraints python-constraints-upgrade python-constraints-check python-constraints-uv proto proto-go proto-python proto-python-check proto-orphans-check proto-check clean reset test lint lint-go lint-python lint-rust golangci-lint-version golangci-lint-install run run-ui validate dockerignore-check image-pins-check smoke-offline smoke-offline-logs help demo-autonomous demo-autonomous-start demo-autonomous-convene demo-offline demo-ollama generate-persona-nickname generate-sanitizer-patterns generate-sanitizer-patterns-check check-licenses check-licenses-go check-licenses-python check-licenses-rust go-licenses-install go-licenses-pinned notices notices-check cargo-license-install cargo-license-pinned bump-version issues issues-check rfcs rfcs-check imports-check eval-replay eval-record eval-record-offline eval-drift eval-verdict
.PHONY: build-agents-providers lint-providers test-providers check-licenses-providers

# ─── Config ─────────────────────────────────────────────
GO_MODULE     := github.com/mkhomutov/persatrix
GO_BIN        := bin
PROTO_DIR     := proto
PROTO_GO_OUT  := internal/generated
PROTO_PY_OUT  := agents/generated
# The Python the targets run, and the one `make build-agents` installs into:
# that recipe runs `$(PYTHON) -m pip`, so this one variable picks the
# interpreter and its installer. There is no separate pip variable
# (ISSUE-0228). With no PYTHON= on the command line it is:
# - the main checkout's .venv/bin/python, when that file exists, because the
#   system python3 lacks the dev dependencies. git's common directory names
#   the main checkout from a linked worktree too, which has no .venv of its
#   own, so every worktree runs the same environment.
# - otherwise python3: in CI, which has no .venv; under an activated virtual
#   environment, whose python3 comes first on the path; and when the main
#   checkout's path has a space in it, which the recipes do not quote.
# - on Windows, python. A virtual environment there has python.exe and no
#   python3.exe, so `python3` names one outside it.
# A PYTHON exported in the environment does not count: other tools read that
# name too. Two things to know when you set it:
# - Give a full path (PYTHON="$PWD/.venv/bin/python"). `lint-python` changes
#   into agents/ before it runs it, and a relative path names nothing there.
# - It picks the interpreter only. `imports-check` runs `lint-imports` from
#   the path, so `make lint` needs the virtual environment activated.
# tests/unit/python/test_makefile_default_python.py pins each case.
ifeq ($(OS),Windows_NT)
PYTHON        := python
else
# The main checkout's .git, which git names the same from every worktree.
MAIN_GIT_DIR  := $(shell git rev-parse --path-format=absolute --git-common-dir 2>/dev/null)
# One word ending in /.git, or nothing: a path with a space, a bare
# repository, or a git too old for --path-format (it echoes the flag back).
MAIN_CHECKOUT := $(if $(filter 1,$(words $(MAIN_GIT_DIR))),$(patsubst %/.git,%,$(filter %/.git,$(MAIN_GIT_DIR))))
VENV_PYTHON   := $(if $(MAIN_CHECKOUT),$(wildcard $(MAIN_CHECKOUT)/.venv/bin/python))
PYTHON        := $(if $(VIRTUAL_ENV),python3,$(or $(VENV_PYTHON),python3))
endif
# `make build-agents` installs agents/ in editable mode. From a linked
# worktree, with the default above or with that .venv activated, it would
# point the main checkout's .venv, which every checkout shares, at this
# worktree's code, and leave it pointing at a folder that is gone once the
# worktree is removed. The two install targets refuse that; a PYTHON= on the
# command line is taken as meant, and any other activated environment is the
# user's own. SHARED_VENV is the main checkout's .venv when PYTHON runs it.
SHARED_VENV = $(if $(VIRTUAL_ENV),$(filter $(MAIN_CHECKOUT)/.venv,$(VIRTUAL_ENV)),$(if $(VENV_PYTHON),$(MAIN_CHECKOUT)/.venv))
SHARED_VENV_GUARD = $(if $(and $(filter file,$(origin PYTHON)),$(SHARED_VENV),$(filter-out $(CURDIR),$(MAIN_CHECKOUT))),$(error $(SHARED_VENV_REFUSAL)))
SHARED_VENV_REFUSAL = $@ would install this worktree's agents/ into $(SHARED_VENV), the main checkout's environment, which every worktree shares. Run it in the main checkout, or pass PYTHON= to name the interpreter
CARGO         := cargo
NPM           := npm
WEB_DIR       := web
# The one golangci-lint pin (ISSUE-0142). `make lint-go` refuses any other
# version and CI reads it with `make -s golangci-lint-version`; the enabled
# linter set is in .golangci.yml. Bump here and nowhere else.
GOLANGCI_LINT_VERSION := v2.13.2
GOLANGCI_LINT := golangci-lint
# The one uv pin. uv writes CI's Python pins (PYTHON_CONSTRAINTS below) and
# `make python-constraints-check` compares its output byte for byte, so the
# python-constraints targets refuse any other version and CI installs this one
# with `make uv-install`. Bump here and nowhere else.
UV_VERSION    := 0.12.19
UV            := uv
# The versions CI installs the agents' Python dependencies at. `make
# build-agents` passes the file to pip with -c; see "Python constraints".
PYTHON_CONSTRAINTS := .github/python-constraints.txt
# The same pins, plus the optional provider SDKs (the `providers` extra:
# Gemini and watsonx) and what only they need. `make build-agents-providers`
# installs from it; see "Python constraints".
PYTHON_CONSTRAINTS_PROVIDERS := .github/python-constraints-providers.txt
# The license tools' pins. go-licenses runs in CI's required license check,
# and both tools write THIRD_PARTY_NOTICES.md in `make notices`; another
# version can accept different licenses or write a different file. The
# targets that run them install the pin when the tool is missing and refuse
# any other version, and CI installs go-licenses with `make
# go-licenses-install`. Bump here and nowhere else. go-licenses stays on v1:
# v2 is a separate module that classifies licenses differently, so moving to
# it is a change of its own. The targets run the binary whose version they
# checked: GO_LICENSES, which can point at a pinned build PATH does not find
# first, and the cargo-license cargo installed, whose version it recorded
# (in CARGO_INSTALL_ROOT, else CARGO_HOME; an install.root in cargo's config
# is not read). `cargo license` would run whichever copy PATH finds.
GO_LICENSES_VERSION   := v1.6.0
GO_LICENSES_MODULE    := github.com/google/go-licenses
GO_LICENSES           := go-licenses
CARGO_LICENSE_VERSION := 0.7.0
CARGO_LICENSE         := $(or $(CARGO_INSTALL_ROOT),$(CARGO_HOME),$(HOME)/.cargo)/bin/cargo-license
# On Windows, executables require the .exe extension; EXE is empty on Unix.
EXE           := $(if $(filter Windows_NT,$(OS)),.exe,)

# ─── Default ────────────────────────────────────────────
all: proto build

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# ─── Protobuf ───────────────────────────────────────────
proto: proto-go proto-python ## Generate Go + Python code from protobuf definitions

proto-go: ## Generate Go gRPC stubs from protobuf definitions
	@echo "→ Generating Go protobuf stubs..."
	@mkdir -p $(PROTO_GO_OUT)
	protoc --go_out=. --go-grpc_out=. \
		--go_opt=module=$(GO_MODULE) --go-grpc_opt=module=$(GO_MODULE) \
		-I $(PROTO_DIR) $(PROTO_DIR)/*.proto
	@echo "✓ Go protobuf stubs generated"

proto-python: ## Generate Python gRPC stubs from protobuf definitions (incl. mypy stubs)
	@echo "→ Generating Python protobuf stubs..."
	@mkdir -p $(PROTO_PY_OUT)
	@# --mypy_out emits *_pb2.pyi alongside *_pb2.py via the `protoc-gen-mypy`
	@# plugin from the `mypy-protobuf` dev dependency (see agents/pyproject.toml).
	@# Replaces the hand-maintained stub previously committed under
	@# agents/generated/task_pb2.pyi; ISSUE-0017.
	$(PYTHON) -m grpc_tools.protoc --python_out=$(PROTO_PY_OUT) --grpc_python_out=$(PROTO_PY_OUT) \
		--mypy_out=$(PROTO_PY_OUT) \
		-I $(PROTO_DIR) $(PROTO_DIR)/*.proto
	@# grpc_tools.protoc emits top-level 'import X_pb2' which fails at runtime
	@# when the package is installed as persatrix_agents.generated.* (agents/generated/
	@# is not on sys.path). Rewrite to 'from . import X_pb2' so the stubs work in
	@# the installed layout. ISSUE-0016 / PR #246 finding M1.
	@# `newline='\n'` pins LF on disk regardless of platform — Python text-mode
	@# write defaults to os.linesep, which produces CRLF on Windows and breaks
	@# byte-parity gates against the LF-only blobs. v0.3.0 release-prep PR 4.
	@$(PYTHON) -c "\
import re, pathlib; \
[f.write_text(re.sub(r'^import (\\w+_pb2\\b)', r'from . import \\1', \
  f.read_text(encoding='utf-8'), flags=re.MULTILINE), encoding='utf-8', newline='\\n') \
 for f in pathlib.Path('$(PROTO_PY_OUT)').glob('*_pb2_grpc.py')]"
	@echo "✓ Python protobuf stubs generated"

proto-python-check: ## Fail if agents/generated/*.pyi / *_pb2.py / *_pb2_grpc.py is stale relative to proto/*.proto (ISSUE-0017 + ISSUE-0023)
	@echo "→ Checking generated Python protobuf stubs are in sync with proto/..."
	@# Regenerate *.py + *.pyi + *_grpc.py into a tmp dir, apply the
	@# same relative-import rewrite the proto-python target applies,
	@# then byte-compare against the committed copies. Catches the
	@# three drift classes called out in ISSUE-0023:
	@#   1. .pyi stale (was the only class covered before this change)
	@#   2. _pb2.py hand-edited or .proto-changed-without-regen
	@#   3. _pb2_grpc.py hand-edited or .proto-changed-without-regen
	@tmpdir=$$(mktemp -d) || exit 1; \
	$(PYTHON) -m grpc_tools.protoc --python_out=$$tmpdir --grpc_python_out=$$tmpdir \
		--mypy_out=$$tmpdir \
		-I $(PROTO_DIR) $(PROTO_DIR)/*.proto || { rm -rf $$tmpdir; exit 1; }; \
	$(PYTHON) -c "\
	import re, pathlib; \
	[f.write_text(re.sub(r'^import (\\w+_pb2\\b)', r'from . import \\1', \
	  f.read_text(encoding='utf-8'), flags=re.MULTILINE), encoding='utf-8', newline='\\n') \
	 for f in pathlib.Path('$$tmpdir').glob('*_pb2_grpc.py')]; \
	" || { rm -rf $$tmpdir; exit 1; }; \
	stale=0; \
	for f in $$tmpdir/*.py $$tmpdir/*.pyi; do \
		base=$$(basename $$f); \
		if ! diff -q "$(PROTO_PY_OUT)/$$base" "$$f" >/dev/null 2>&1; then \
			echo "✗ $(PROTO_PY_OUT)/$$base is stale; run: make proto-python"; \
			stale=1; \
		fi; \
	done; \
	rm -rf $$tmpdir; \
	if [ $$stale -ne 0 ]; then exit 1; fi
	@echo "✓ agents/generated/*.py + *.pyi are in sync with proto/"

proto-orphans-check: ## Fail if generated stubs survive after their proto source was deleted (ISSUE-0023)
	@$(PYTHON) scripts/checks/proto_drift.py

proto-check: proto-python-check proto-orphans-check ## Run every proto-source-of-truth gate (Python freshness + orphan detection)
	@echo "✓ proto/ source-of-truth gates passed"

# ─── Build ──────────────────────────────────────────────
build: build-orchestrator build-cli ## Build all components

build-orchestrator: ## Build Go orchestrator binary
	@echo "→ Building orchestrator..."
	@mkdir -p $(GO_BIN)
	go build -o $(GO_BIN)/persatrix-server$(EXE) ./cmd/orchestrator
	@echo "✓ Orchestrator built → $(GO_BIN)/persatrix-server$(EXE)"

ui: ## Build the embedded web console (RFC 0048) into internal/ui/assets/
	@echo "→ Building web console (Svelte/Vite)..."
	cd $(WEB_DIR) && $(NPM) ci && $(NPM) run build
	@echo "✓ Web console built → internal/ui/assets/ (embed via WithUI, serve with --enable-ui)"

ui-test: ## Run the web console's unit tests (Vitest)
	cd $(WEB_DIR) && $(NPM) ci && $(NPM) test

ui-html-check: ## Fail if a {@html} directive appears under web/src (RFC 0039 amendment §A3 XSS gate, CI)
	$(PYTHON) scripts/checks/ui_html_directive.py

build-orchestrator-ui: ui build-orchestrator ## Build the orchestrator with the real console bundle embedded (release/asset lane)

build-cli: ## Build Rust CLI binary
	@echo "→ Building CLI..."
	cd cli && $(CARGO) build --release
	@mkdir -p $(GO_BIN)
	@cp cli/target/release/persatrix$(EXE) $(GO_BIN)/persatrix$(EXE) 2>/dev/null || true
	@echo "✓ CLI built → $(GO_BIN)/persatrix$(EXE)"

build-agents: ## Install Python agent dependencies at the versions CI pins (.github/python-constraints.txt)
	$(SHARED_VENV_GUARD)
	@echo "→ Installing Python agent dependencies..."
	@# Run from the repository root, not from agents/, so a PYTHON given
	@# as a relative path still names the same file in this recipe.
	$(PYTHON) -m pip install -c $(PYTHON_CONSTRAINTS) -e "./agents[dev]"
	@echo "✓ Agent dependencies installed"

build-agents-providers: ## Add the optional provider SDKs (Gemini, watsonx) at the versions CI pins (.github/python-constraints-providers.txt)
	$(SHARED_VENV_GUARD)
	@echo "→ Installing the agents with the optional provider SDKs..."
	$(PYTHON) -m pip install -c $(PYTHON_CONSTRAINTS_PROVIDERS) -e "./agents[dev,providers]"
	@echo "✓ Provider SDKs installed"

# ─── Python constraints ─────────────────────────────────
# CI installs the agents' dependencies at the versions in PYTHON_CONSTRAINTS:
# every workflow installs through `make build-agents`, which passes the file
# to pip with -c. Without it, CI took the newest release PyPI had at that
# minute, so one release could fail every open PR at once — OpenTelemetry
# 1.45.0 did on 2026-09-25 (#1002). agents/pyproject.toml keeps the ranges;
# the file records one resolution of them, for CI's Python 3.11 and every
# platform (--universal). After changing a dependency, run `make
# python-constraints`: it keeps every pin the new ranges still allow. The
# weekly .github/workflows/python-constraints-refresh.yml offers the newest
# releases as a PR once the Python checks pass on them. A second file,
# PYTHON_CONSTRAINTS_PROVIDERS, adds the optional provider SDKs; every target
# below writes or checks both.
#
# The check compares uv's output byte for byte, so nothing of the caller's
# may steer the resolution: --no-config skips every uv.toml, and env -u
# clears the variables that pick an index, a cut-off date, a strategy or
# extra constraints.
UV_COMPILE = env -u UV_CONFIG_FILE -u UV_INDEX -u UV_DEFAULT_INDEX -u UV_INDEX_URL \
	-u UV_EXTRA_INDEX_URL -u UV_FIND_LINKS -u UV_INDEX_STRATEGY -u UV_EXCLUDE_NEWER \
	-u UV_RESOLUTION -u UV_PRERELEASE -u UV_CONSTRAINT -u UV_OVERRIDE \
	$(UV) pip compile --no-config agents/pyproject.toml --extra dev --universal \
	--python-version 3.11 --custom-compile-command "make python-constraints" --quiet
# The file with the SDKs, PYTHON_CONSTRAINTS_PROVIDERS: the same command with
# the `providers` extra added (ISSUE-0220). It is written first, and the plain
# file after it with `-c` on it, so every package the two files share is at
# the providers file's version, and the install with the SDKs differs from
# the plain one by the SDKs and what only they need. The other way round, the
# plain file took the newest release of a package that an SDK caps, and then
# no release of the SDK fitted: httpx 0.29.0 against the `httpx<0.29` of
# every ibm-watsonx-ai release stopped the weekly refresh from 2026-11-30.
# Now a cap in an SDK holds that package back in both files, the plain
# install's too, until a release of the SDK lifts it.
UV_COMPILE_PROVIDERS = $(UV_COMPILE) --extra providers
# The plain file, PYTHON_CONSTRAINTS: the same command, held to the file above.
UV_COMPILE_PLAIN = $(UV_COMPILE) -c $(PYTHON_CONSTRAINTS_PROVIDERS)

uv-install: ## Install the pinned uv with pipx (CI runs this; --force replaces another version)
	pipx install --force "uv==$(UV_VERSION)"

python-constraints-uv:
	@installed="$$($(UV) --version 2>/dev/null | cut -d' ' -f2)"; \
	if [ "$$installed" != "$(UV_VERSION)" ]; then \
		echo "python-constraints: uv $(UV_VERSION) is required, found '$${installed:-none}'"; \
		echo "  its output is compared byte for byte; run: make uv-install, or point UV= at it"; \
		exit 1; \
	fi

python-constraints: python-constraints-uv ## Re-resolve both constraints files after editing agents/pyproject.toml, keeping every pin they can
	$(UV_COMPILE_PROVIDERS) -o $(PYTHON_CONSTRAINTS_PROVIDERS)
	$(UV_COMPILE_PLAIN) -o $(PYTHON_CONSTRAINTS)

python-constraints-upgrade: python-constraints-uv ## Move every pin in both constraints files to the newest release agents/pyproject.toml allows
	$(UV_COMPILE_PROVIDERS) --upgrade -o $(PYTHON_CONSTRAINTS_PROVIDERS)
	$(UV_COMPILE_PLAIN) --upgrade -o $(PYTHON_CONSTRAINTS)

# Re-resolve into a copy, then compare. uv keeps the copy's pins where the
# ranges allow (a yanked release included), so the copy changes only when
# agents/pyproject.toml asks for something the file does not pin.
# $(1) is the constraints file, $(2) the command that writes it.
define constraints_check
	@tmp=$$(mktemp) || exit 1; \
	cp $(1) "$$tmp"; \
	$(2) -o "$$tmp" || { rm -f "$$tmp"; exit 1; }; \
	if ! diff -u $(1) "$$tmp"; then \
		rm -f "$$tmp"; \
		echo "✗ $(1) is stale relative to agents/pyproject.toml; run: make python-constraints"; \
		exit 1; \
	fi; \
	rm -f "$$tmp"
	@echo "✓ $(1) matches agents/pyproject.toml"
endef

python-constraints-check: python-constraints-uv ## Fail if a constraints file no longer matches agents/pyproject.toml (CI)
	$(call constraints_check,$(PYTHON_CONSTRAINTS_PROVIDERS),$(UV_COMPILE_PROVIDERS))
	$(call constraints_check,$(PYTHON_CONSTRAINTS),$(UV_COMPILE_PLAIN))

# ─── Run ────────────────────────────────────────────────
run: build ## Run the orchestrator
	$(GO_BIN)/persatrix-server$(EXE) --config config/

run-ui: ui build-orchestrator ## Build the console bundle + orchestrator and run locally with the web console enabled (RFC 0048 — local UI iteration)
	@echo "→ Web console enabled at http://localhost:8080/ui"
	$(GO_BIN)/persatrix-server$(EXE) --config config/ --enable-ui

run-agent: ## Run a Python agent process (AGENT=coder PORT=50051)
	PYTHONPATH="agents/generated" $(PYTHON) -m persatrix_agents.server --agent $(AGENT) --port $(or $(PORT),50051)

generate-persona-nickname: ## Generate nickname-style persona id/name pairs (COUNT=1 SEED=)
	$(PYTHON) scripts/persona_nickname_generator.py --count $(or $(COUNT),1) $(if $(SEED),--seed $(SEED),)

# The paths of the four files cmd/genpatterns writes, and `-check` compares,
# are its flag defaults, which the Python freshness test also relies on.
generate-sanitizer-patterns: ## Regenerate the Python mirrors of Go's security tables: sanitizer patterns + enums (RFC 0009 PR 3 + #254), secret-redactor patterns + parity samples (RFC 0028 PR 3a)
	@echo "→ Regenerating the Python security mirrors from Go canonical sources..."
	@go run ./cmd/genpatterns
	@echo "✓ Python security mirrors regenerated"

generate-sanitizer-patterns-check: ## Fail if any generated Python security mirror is stale relative to the Go source
	@echo "→ Checking generated security mirrors are in sync with the Go source..."
	@go run ./cmd/genpatterns -check
	@echo "✓ Python security mirrors are in sync"

# ─── Test ───────────────────────────────────────────────
test: test-go test-python test-agents test-integration ## Run all tests

# `./...` is every package in the module, so a new Go test tree runs with no
# edit here or in CI. Listing trees by hand left the orchestrator's own tests
# under cmd/ in no target and no CI job (ISSUE-0177). CI's `Go` job runs this
# target; tests/unit/python/test_go_test_gate_ci.py pins both.
test-go: ## Run every Go test: unit, cmd/ and integration
	go test ./... -v -race -cover

test-python: ## Run Python agent tests
	$(PYTHON) -m pytest tests/unit/python/ -v --tb=short

test-integration: ## Run integration tests
	PYTHONPATH="agents/generated" $(PYTHON) -m pytest tests/integration/ -v --tb=short -c agents/pyproject.toml

# Replaces the former `test-persona`, which was broken and unrun: it passed
# `--agent $(AGENT)`, an option no conftest ever registered, so pytest exited
# on "unrecognized arguments: --agent" before collecting a single test. Its
# `-k persona` filter also never selected persona-consistency tests — it
# matched only the tick short-circuit cases. The whole tree is the real
# unit, so run it as one. Invoked from the repo root (not `cd agents`) with
# the agents config, mirroring test-integration: rootdir must be the repo
# root for the schema-pinning tests to resolve their fixtures.
test-agents: ## Run the agents/ unit test tree
	$(PYTHON) -m pytest agents/tests/ -v --tb=short -c agents/pyproject.toml

# Runs every test that needs a real provider SDK: the Gemini and watsonx
# adapters against their SDKs with the network replaced, and the one test
# that asks the Gemini SDK to accept a tool's schema. In every other run
# these tests skip, because the SDKs are an optional extra; here the variable
# turns a missing SDK into a failure, so they cannot skip in the one run that
# exists to run them (ISSUE-0220). What they do not cover: the Gemini tests
# send through the SDK's httpx client, while the product, which has aiohttp
# installed, sends through the SDK's aiohttp one (ISSUE-0252); and neither
# adapter is tested on an error reply or a retry (ISSUE-0253).
test-providers: ## Run the tests that need a real provider SDK (needs make build-agents-providers)
	PERSATRIX_REQUIRE_PROVIDER_SDKS=1 $(PYTHON) -m pytest tests/unit/python/test_llm_sdk_boundary_gemini.py tests/unit/python/test_llm_sdk_boundary_watsonx.py tests/unit/python/test_tool_arg_check.py::TestNarrowing::test_every_keyword_passes_gemini_schema_validation -v --tb=short

# ─── Eval (RFC 0044 golden-trace harness) ───────────────
# Phase 1 (v0.3.11) ships the runner; the seed recipes + `.golden.yaml`
# sidecars land in PR 4 (gated on RFC 0041 typed events), so an empty
# `evaluators/eval_sets/` makes these a clean no-op today. Pass TARGET=<id>
# to scope to one recipe, REPORT=<path> to write the structured JSON artifact.
# Replay pins the offline optimization overlay: Phase-1 goldens are recorded
# against the mock (`make eval-record-offline`), and a replay must resolve the
# same model aliases the record did. The action loop hashes the raw alias
# (`quality`, env-independent), but the RFC 0020 close-summary and RFC 0051
# critic paths hash the *resolved physical* model, so replaying under a different
# optimization config would shift those requests and miss the cassette. Replay
# does not need the offline responses file (it plays the golden, not the mock).
#
# LIMITATION: this pins the offline overlay for EVERY target, so it replays only
# goldens recorded under that overlay. The release-prep live re-record of
# EVAL-MEMORY-001 bakes in the real physical models and would miss the cassette
# here until this target resolves the overlay per recipe — a follow-up parked in
# docs/rfcs/0044-pr-plan.md (§Notes).
#
# TIER=stable scopes the sweep to the recipes declared `tier: stable` — the
# RFC 0044 §F merge gate the required Python CI job runs (v0.3.16 PR C2). An
# empty tier exits 1: a gate over no recipes is vacuous, not green.
eval-replay: ## Replay golden-trace evals deterministically (RFC 0044). TARGET / TIER / REPORT optional.
	PERSATRIX_OPTIMIZATION_CONFIG=config/demo/offline/optimization.yaml \
	$(PYTHON) -m evaluators.runner --mode replay $(if $(TARGET),--target $(TARGET),) $(if $(TIER),--tier $(TIER),) $(if $(REPORT),--report $(REPORT),)

eval-record: ## Record a golden from a live run (author-only; overwrites the sidecar). TARGET=<id>.
	$(PYTHON) -m evaluators.runner --mode record $(if $(TARGET),--target $(TARGET),)

# Record a golden deterministically against the offline mock ($0, no API key) —
# the pre-0041 seed path (RFC 0044 Phase 1). The offline optimization overlay
# points the `quality` alias at the mock (config/demo/offline/optimization.yaml)
# and the eval fixtures feed the curated replies; the resulting golden replays
# with `make eval-replay` (which needs neither, since replay plays the cassette).
eval-record-offline: ## Re-record a seed golden against the mock, deterministically ($0). TARGET=<id>.
	PERSATRIX_OPTIMIZATION_CONFIG=config/demo/offline/optimization.yaml \
	PERSATRIX_OFFLINE_RESPONSES=evaluators/eval_sets/offline_responses.eval.yaml \
	$(PYTHON) -m evaluators.runner --mode record $(if $(TARGET),--target $(TARGET),)

# Render the RFC 0049 / ISSUE-0132 shadow verdict over a replay report.
# `--audience` is explicit, not inferred: "no audience traces" must read
# as a RED verdict (a vacuous measurement is the exact failure the
# v0.3.16 shadow guards against), so the flag names the expectation
# rather than the traces answering for themselves.
eval-verdict: ## Render the shadow->live promotion verdict (RFC 0049 PR 4 + ISSUE-0132). REPORT=<path> from `make eval-replay REPORT=...`.
	@test -n "$(REPORT)" || { echo "REPORT=<path> is required (make eval-replay REPORT=<path> writes it)"; exit 2; }
	$(PYTHON) -m evaluators.shadow_measurement $(REPORT) --audience

eval-drift: ## Live drift check against recorded goldens (reports, never gates). TARGET optional.
	$(PYTHON) -m evaluators.runner --mode drift $(if $(TARGET),--target $(TARGET),)

# ─── Lint ───────────────────────────────────────────────
lint: lint-go lint-python lint-rust ## Lint all code

golangci-lint-version: ## Print the pinned golangci-lint version (CI reads this)
	@echo $(GOLANGCI_LINT_VERSION)

golangci-lint-install: ## Install the pinned golangci-lint into $(go env GOPATH)/bin
	go install github.com/golangci/golangci-lint/v2/cmd/golangci-lint@$(GOLANGCI_LINT_VERSION)

lint-go: ## Lint Go with the pinned golangci-lint and the committed .golangci.yml
	@# ISSUE-0142: a different version means a different linter set, so an
	@# unpinned binary is refused rather than run. CI installs this same pin
	@# and runs this same target.
	@installed="$$($(GOLANGCI_LINT) version --short 2>/dev/null || true)"; \
	installed="$${installed#v}"; \
	if [ "v$$installed" != "$(GOLANGCI_LINT_VERSION)" ]; then \
		echo "lint-go: golangci-lint $(GOLANGCI_LINT_VERSION) is required, found '$${installed:-none}'"; \
		echo "         run: make golangci-lint-install"; \
		exit 1; \
	fi
	$(GOLANGCI_LINT) run ./...

lint-python: imports-check
	cd agents && $(PYTHON) -m ruff check . && $(PYTHON) -m mypy .
	@# scripts/ — the checks, generators, hook and release tooling — is linted
	@# and type-checked by CI (ISSUE-0134); it belongs in the local target too.
	$(PYTHON) -m ruff check scripts/
	$(PYTHON) -m mypy scripts/
	@# ISSUE-0056 + ISSUE-0062: the line above runs `cd agents`, leaving the
	@# repo-root tests/ tree unchecked. Lint and type-check it from the repo
	@# root via the root ruff.toml / mypy.ini. RFC 0044 adds the sibling
	@# evaluators/ tree (the golden-trace eval harness) — a repo-root package,
	@# not under agents/ — so it rides the same root invocation.
	$(PYTHON) -m ruff check tests/ evaluators/
	$(PYTHON) -m mypy tests/ evaluators/

# `lint-python` runs where the optional provider SDKs are not installed, and
# both mypy configs tell it not to report them missing. This run reads no
# config (an empty --config-file), so a missing SDK, or one that ships no
# types, is an error here. With no config, the package's two settings are
# given as flags; tests/unit/python/test_provider_sdk_gates.py holds them to
# [tool.mypy] in agents/pyproject.toml.
#
# What this sees is small: the three calls the adapters make on the SDKs' own
# classes, `genai.Client(...)` twice and `Credentials(...)`. The adapters hold
# the client as `Any` and build `ModelInference` from a dict, so a wrong
# keyword on a later call is not a type error. `make test-providers` is what
# checks those calls.
lint-providers: ## Type-check the Gemini and watsonx adapters against their real SDKs (needs make build-agents-providers)
	cd agents && $(PYTHON) -m mypy --config-file= --python-version 3.11 --warn-return-any llm_gemini.py llm_watsonx.py

imports-check: ## Fail if an MIT-candidate primitive imports orchestrator-coupled (BUSL) code (RFC 0045 §B dependency-direction gate)
	@# RFC 0045 §B — the MIT↛BUSL dependency-direction gate. Runs the
	@# `[tool.importlinter]` forbidden contract in agents/pyproject.toml so a
	@# leaf MIT-candidate (wallet client, prompt-safety kit, mock provider)
	@# that grows an import into orchestrator-internal (BUSL) code fails the
	@# build before the next mirror/release ships BUSL source under MIT terms.
	@# `lint-imports` auto-discovers the contract from the cwd's pyproject and
	@# needs the editable install (`make build-agents`) so root_package
	@# `persatrix_agents` resolves. Regression suite:
	@# tests/unit/python/test_dependency_direction_imports.py. `--no-cache`
	@# keeps the one-shot CI gate deterministic and leaves no cache dir behind.
	cd agents && lint-imports --no-cache

lint-rust:
	cd cli && $(CARGO) clippy -- -D warnings

# ─── License checks ─────────────────────────────────────
# Canonical allow-list: scripts/checks/allowed_licenses.txt
# Rust mirror: deny.toml [licenses].allow — keep in sync.
check-licenses: check-licenses-go check-licenses-python check-licenses-rust ## Run third-party license checks for Go, Python, and Rust

go-licenses-install: ## Install the pinned go-licenses into $(go env GOPATH)/bin (CI runs this)
	go install $(GO_LICENSES_MODULE)@$(GO_LICENSES_VERSION)

go-licenses-pinned:
	@# Installs the pin when go-licenses is missing, as the check always did.
	@# v1 has no version command, so read the module and version Go recorded
	@# in the binary; a build without that record cannot be verified.
	@command -v $(GO_LICENSES) >/dev/null 2>&1 || $(MAKE) --no-print-directory go-licenses-install
	@bin="$$(command -v $(GO_LICENSES))" || { \
		dir="$$(go env GOBIN)"; dir="$${dir:-$$(go env GOPATH)/bin}"; \
		echo "go-licenses is installed in $$dir, which is not on PATH"; \
		echo "  add it to PATH, or point GO_LICENSES= at $$dir/go-licenses"; \
		exit 1; \
	}; \
	installed="$$(go version -m "$$bin" 2>/dev/null | awk '$$1 == "mod" { print $$2 "@" $$3; exit }')"; \
	if [ "$$installed" != "$(GO_LICENSES_MODULE)@$(GO_LICENSES_VERSION)" ]; then \
		echo "go-licenses $(GO_LICENSES_VERSION) is required, found '$${installed:-unknown}' at $$bin"; \
		echo "  run: make go-licenses-install, or point GO_LICENSES= at the pinned build"; \
		exit 1; \
	fi

check-licenses-go: go-licenses-pinned ## Check Go module licenses against the allow-list
	@echo "→ Checking Go dependency licenses..."
	@# modernc.org/mathutil ships its license under a non-standard filename
	@# (LICENSE-MATHUTIL) that go-licenses cannot auto-detect. Upstream license
	@# is BSD-3-Clause; verified manually and recorded in THIRD_PARTY_NOTICES.md.
	@ALLOWED=$$(grep -v '^\s*#' scripts/checks/allowed_licenses.txt | grep -v '^\s*$$' | paste -sd, -); \
		$(GO_LICENSES) check ./cmd/... ./internal/... \
			--allowed_licenses="$$ALLOWED" \
			--ignore=$(GO_MODULE) \
			--ignore=modernc.org/mathutil
	@echo "✓ Go licenses OK"

check-licenses-python: ## Check Python dependency licenses against the allow-list
	@echo "→ Checking Python dependency licenses..."
	@# pytest-timeout 2.4.0 declares `License: MIT` and the OSI-MIT classifier,
	@# but its metadata also carries the legacy `License :: DFSG approved`
	@# Trove classifier; `pip-licenses --from=mixed` concatenates both into
	@# "DFSG approved; MIT License", which the strict-split allow-list checker
	@# rejects (the SPDX token is "MIT", not "MIT License"). Genuinely MIT,
	@# reviewed exception. Added in v0.3.0 release-prep PR 4. See ISSUE-0024
	@# for why the dep is required (pytest hangs without it).
	@$(PYTHON) scripts/checks/python_licenses.py --exception Persatrix-agents --exception pytest-timeout

# The same check under a name of its own, for the run that has the optional
# provider SDKs installed (after `make build-agents-providers`). It reads
# whatever is installed, so there it reads the SDKs and what they bring in.
# The weekly refresh runs both, and a failure line then says which one failed.
check-licenses-providers: check-licenses-python ## Check the licenses of the provider SDKs and what they install (needs make build-agents-providers)

check-licenses-rust: ## Check Rust crate licenses via cargo-deny
	@echo "→ Checking Rust dependency licenses..."
	@command -v cargo-deny >/dev/null 2>&1 || (cd cli && $(CARGO) install cargo-deny --locked --version 0.19.0)
	cd cli && $(CARGO) deny check licenses
	@echo "✓ Rust licenses OK"

# ─── Third-party notices ────────────────────────────────
cargo-license-install: ## Install the pinned cargo-license (make notices runs it)
	cd cli && $(CARGO) install cargo-license --locked --version $(CARGO_LICENSE_VERSION)

cargo-license-pinned:
	@# Installs the pin when cargo-license is missing, as `make notices` always
	@# did. It has no version command, so read the version cargo recorded when
	@# it installed it.
	@$(CARGO) install --list | grep -q '^cargo-license v' || $(MAKE) --no-print-directory cargo-license-install
	@installed="$$($(CARGO) install --list | sed -n 's/^cargo-license v\(.*\):$$/\1/p')"; \
	if [ "$$installed" != "$(CARGO_LICENSE_VERSION)" ]; then \
		echo "cargo-license $(CARGO_LICENSE_VERSION) is required, found '$${installed:-unknown}'"; \
		echo "  run: make cargo-license-install"; \
		exit 1; \
	fi

notices: go-licenses-pinned cargo-license-pinned ## Regenerate THIRD_PARTY_NOTICES.md from Go, Python, and Rust dependency graphs
	@echo "→ Regenerating THIRD_PARTY_NOTICES.md..."
	@GO_LICENSES="$(GO_LICENSES)" CARGO_LICENSE="$(CARGO_LICENSE)" $(PYTHON) scripts/generate_third_party_notices.py
	@echo "✓ THIRD_PARTY_NOTICES.md updated"

notices-check: go-licenses-pinned cargo-license-pinned ## Fail if THIRD_PARTY_NOTICES.md is stale relative to current deps
	@GO_LICENSES="$(GO_LICENSES)" CARGO_LICENSE="$(CARGO_LICENSE)" $(PYTHON) scripts/generate_third_party_notices.py --check

# ─── Validate ───────────────────────────────────────────
validate: ## Validate all YAML configs against JSON schemas
	@echo "→ Validating configuration..."
	$(PYTHON) agents/validate.py config/
	@# Each demo mounts its own optimization.yaml over the shipped one
	@# (ISSUE-0211): check those files too.
	@for d in config/demo/*/; do $(PYTHON) agents/validate.py $$d || exit 1; done
	@echo "→ Checking instructions_file references resolve..."
	$(PYTHON) scripts/checks/prompt_refs.py
	@echo "✓ All configs valid"

# ─── Docker ─────────────────────────────────────────────
# NOTE(RFC 0048): the orchestrator image builds the web console bundle in a
# Node stage inside Dockerfile.orchestrator, so docker-build / demo-* embed the
# real console with NO host JS toolchain and no prior `make ui` — even a bare
# `docker compose up --build` from a clean clone works. For local (non-Docker)
# UI iteration use `make run-ui` (or `make build-orchestrator-ui`) instead.
docker-build: ## Build Docker images
	docker compose build

dockerignore-check: ## Fail if .dockerignore lets nested web/node_modules leak into the build context (ISSUE-0104, CI), or keeps the agent image's pins file out of it (ISSUE-0219)
	$(PYTHON) scripts/checks/dockerignore_context.py --strict

# ISSUE-0219 — the agent image is what CI tests. Dockerfile.agent installs
# from PYTHON_CONSTRAINTS_PROVIDERS, and this target proves it of a fresh
# build: the image without extras and the one with both provider SDKs, each
# compared with the pins inside its own Python (the file pins some packages
# by Python version, so the image's Python has to do the reading). The weekly
# image run (.github/workflows/scheduled-image-smoke.yml) runs this target
# and the next one; they are the same commands here.
AGENT_PINS_IMAGE := persatrix-agent-pins
image-pins-check: ## Build the agent image with and without the provider SDKs; fail if a package in it is not at its pin (ISSUE-0219)
	docker build -f Dockerfile.agent -t $(AGENT_PINS_IMAGE):plain .
	docker build -f Dockerfile.agent --build-arg AGENT_EXTRAS=providers -t $(AGENT_PINS_IMAGE):providers .
	$(PYTHON) scripts/checks/image_pins.py $(AGENT_PINS_IMAGE):plain $(AGENT_PINS_IMAGE):providers

# `demo-autonomous` builds both product images and starts the stack, and only
# warns when the convening does not land. This adds the verdict: it fails
# unless the roundtable's agents post in this run. No key, no provider call.
#
# "In this run" needs a mark. The channel's history is on a volume that
# `make docker-down` keeps, so a checkout that has run the demo before holds
# an earlier run's messages, and those once earned a pass for a run in which
# nobody spoke. So the check writes down which messages are there when the
# stack is up and nothing is convened yet, and counts only the others. The
# mark is a list of message ids as the orchestrator reports them: no clock is
# compared, since the host and the containers do not share one.
SMOKE_MARK := $(GO_BIN)/offline-smoke-mark.json
smoke-offline: demo-autonomous-start ## The offline demo with a verdict: fail unless the roundtable's agents post in this run (builds the images; no key, no spend)
	$(PYTHON) scripts/checks/offline_smoke.py --mark $(SMOKE_MARK)
	@$(MAKE) --no-print-directory demo-autonomous-convene
	$(PYTHON) scripts/checks/offline_smoke.py --since $(SMOKE_MARK)

smoke-offline-logs: ## Print the last log lines of each service of the offline stack (after a failed smoke-offline)
	docker compose -f docker-compose.yaml -f docker-compose.offline.yaml logs --no-color --tail=120

docker-up: ## Start all services
	docker compose up -d

docker-down: ## Stop all services
	docker compose down

docker-logs: ## Tail logs
	docker compose logs -f

demo-anthropic: ## Run the demo society on Anthropic (Claude) — needs ANTHROPIC_API_KEY; spends real money
	@echo "→ Starting Persatrix on Anthropic (Claude) — REAL cloud calls, REAL spend."
	@echo "  Needs ANTHROPIC_API_KEY in your environment or .env. Set a hard cap at https://console.anthropic.com/ first."
	@# Provider selection is config-driven (RFC 0033 — no force-knob, no default
	@# provider): the base config ships UNCONFIGURED, so this overlay mounts an
	@# alias config pointing every agent at `provider: anthropic`. Anthropic is a
	@# peer of openai / ollama / offline. --build matches the other demos.
	docker compose -f docker-compose.yaml -f docker-compose.anthropic.yaml up -d --build
	@echo "✓ Anthropic society up. Try:  ./bin/persatrix chat ember-owl"
	@echo "  Stop with: make docker-down"

# The demo is two halves, so that `smoke-offline` can look at the roundtable
# between them: the start (build, boot, arm) and the convening.
demo-autonomous: demo-autonomous-start ## Run the RFC 0052 offline autonomous brainstorm — the `roundtable` roster convenes ITSELF on the mock provider (zero keys, zero spend, no human turn)
	@$(MAKE) --no-print-directory demo-autonomous-convene

demo-autonomous-start: build-cli ## The first half of demo-autonomous: build the images, start the offline stack and arm the roundtable, without convening it
	@echo "→ Starting the offline autonomous brainstorm (RFC 0052) — mock provider, no API key, no spend."
	@# Reuses the offline overlay: config/demo/offline/optimization.yaml points
	@# every alias at `provider: mock`, and PERSATRIX_OFFLINE_RESPONSES feeds the
	@# curated replies (config/offline_responses.yaml — incl. the monorepo
	@# roundtable scenario). The `roundtable` channel ships DISARMED in
	@# config/channels.yaml (a default-deploy safety posture — an armed channel is
	@# convenable, and would spend, on any default boot); this target arms it at
	@# RUNTIME and demo-autonomous-convene convenes it, so the bundled config
	@# stays safe at rest. Together they are the exact MT-AUTONOMOUS-001 operator
	@# flow (arm via CLI → convene via CLI), just on the mock provider. --build
	@# matches the other demos.
	docker compose -f docker-compose.yaml -f docker-compose.offline.yaml up -d --build
	@echo "→ Waiting for the orchestrator to become healthy..."
	@t=120; while ! curl -sf http://localhost:8080/healthz >/dev/null 2>&1; do \
		t=$$((t-2)); \
		if [ $$t -le 0 ]; then echo "✗ orchestrator did not become healthy in time — is Docker running?"; exit 1; fi; \
		sleep 2; \
	done
	@echo "→ Arming group:roundtable (nova-sparrow convenes; ember-owl chairs the synthesis)..."
	@# /healthz can go green a beat before the config-edit REST surface is ready,
	@# so retry the arm a few times rather than aborting the whole demo on a
	@# transient miss (demo-autonomous-convene retries for the same reason).
	@for i in $$(seq 1 10); do \
		if $(GO_BIN)/persatrix channel config set group:roundtable autonomous.enabled=true; then break; fi; \
		if [ $$i -eq 10 ]; then echo "✗ could not arm group:roundtable — is config editing enabled on the orchestrator?"; exit 1; fi; \
		sleep 2; \
	done

demo-autonomous-convene: ## The second half of demo-autonomous: convene the armed roundtable (the stack must be up)
	@echo "→ Convening — retrying while the persona agents finish registering..."
	@for i in $$(seq 1 20); do \
		if $(GO_BIN)/persatrix channel convene group:roundtable --json 2>/dev/null; then \
			echo ""; \
			echo "✓ Convened with ZERO human turns. The roundtable is brainstorming 'Should we adopt a monorepo?'"; \
			echo "  Watch it:  open http://localhost:8080/ui  (Channels → roundtable), or"; \
			echo "             $(GO_BIN)/persatrix agent interactions ember-owl  (once it closes — the synthesis + summaries)"; \
			echo "  Stop:      make docker-down"; \
			exit 0; \
		fi; \
		sleep 3; \
	done; \
	echo ""; \
	echo "⚠ Auto-convene did not land yet — the agents may still be registering, or it is already convening."; \
	echo "  Convene it yourself once the agents are up:  $(GO_BIN)/persatrix channel convene group:roundtable"

demo-offline: ## Run the demo society with ZERO cost — no API key, no network (mock provider)
	@echo "→ Starting Persatrix in offline mode (mock provider — no API calls, no spend)..."
	@# Provider selection is config-driven (RFC 0033 — no force-knob): the
	@# offline overlay mounts an alias config pointing every agent at
	@# `provider: mock`, so no API key is needed. --build so the agent image
	@# always bakes the current source (the Dockerfile COPYs + pip-installs
	@# agents/, so `up` alone would reuse a stale image). Layer caching keeps
	@# it fast when nothing changed.
	docker compose -f docker-compose.yaml -f docker-compose.offline.yaml up -d --build
	@echo "✓ Offline society up. Try:  ./bin/persatrix chat ember-owl"
	@echo "  Stop with: make docker-down"

demo-ollama: ## Run the demo society on a REAL local model via Ollama — no API key, no cloud spend (set PERSATRIX_OLLAMA_MODEL to change the model)
	@echo "→ Starting Persatrix on a local Ollama model ($(or $(PERSATRIX_OLLAMA_MODEL),llama3.2)) — no cloud calls, no per-token spend..."
	@echo "  First run pulls the model into the ollama-models volume — a few GB; this can take minutes."
	@# Provider selection is config-driven (RFC 0033 — no force-knob): the
	@# ollama overlay mounts an alias config pointing every agent at
	@# `provider: ollama` (base_url on the compose bridge). PERSATRIX_OLLAMA_MODEL
	@# overrides the pulled model AND the agents in lock-step. No API key needed.
	@# --build so the agent image bakes the current source (matches demo-offline).
	docker compose -f docker-compose.yaml -f docker-compose.ollama.yaml up -d --build
	@echo "✓ Local-model society up. Try:  ./bin/persatrix chat ember-owl"
	@echo "  Stop with: make docker-down  (the pulled model persists in the ollama-models volume)"

demo-openai: ## Run the demo society on OpenAI (cloud peer) — needs OPENAI_API_KEY; spends real money
	@echo "→ Starting Persatrix on OpenAI (gpt-6-sol / gpt-6-luna) — REAL cloud calls, REAL spend."
	@echo "  Needs OPENAI_API_KEY in your environment or .env. Set a hard cap at https://platform.openai.com/ first."
	@# Provider selection is config-driven (RFC 0033 — no force-knob): the
	@# openai overlay mounts an alias config pointing every agent at
	@# `provider: openai` — the release's one-line provider swap as a demo. The
	@# base compose plumbs OPENAI_API_KEY into every agent (closes MT F-5).
	@# --build matches the other demos.
	docker compose -f docker-compose.yaml -f docker-compose.openai.yaml up -d --build
	@echo "✓ OpenAI society up. Try:  ./bin/persatrix chat ember-owl"
	@echo "  Stop with: make docker-down"

demo-gemini: ## Run the demo society on Google Gemini (cloud peer) — needs GEMINI_API_KEY (or GOOGLE_API_KEY); spends real money
	@echo "→ Starting Persatrix on Gemini (gemini-3.8-flash / gemini-3.5-flash-lite) — REAL cloud calls, REAL spend."
	@echo "  Needs GEMINI_API_KEY (or GOOGLE_API_KEY) in your environment or .env. Set a hard cap in Google AI Studio first."
	@# Provider selection is config-driven (RFC 0033 — no force-knob): the
	@# gemini overlay mounts an alias config pointing every agent at
	@# `provider: gemini` (native google-genai SDK — RFC 0053 OQ #1). Unlike the
	@# openai overlay it (1) installs the google-genai EXTRA via the
	@# AGENT_EXTRAS build arg — so `--build` is REQUIRED, not just conventional —
	@# and (2) plumbs GEMINI_API_KEY / GOOGLE_API_KEY (the base compose plumbs
	@# only ANTHROPIC/OPENAI).
	docker compose -f docker-compose.yaml -f docker-compose.gemini.yaml up -d --build
	@echo "✓ Gemini society up. Try:  ./bin/persatrix chat ember-owl"
	@echo "  Stop with: make docker-down"

demo-watsonx: ## Run the demo society on IBM watsonx.ai (cloud peer) — needs WATSONX_API_KEY + WATSONX_PROJECT_ID (non-secret); spends real money
	@echo "→ Starting Persatrix on watsonx.ai (llama-4-maverick / granite-4-h-small) — REAL cloud calls, REAL spend."
	@echo "  Needs, in your environment or .env: WATSONX_API_KEY (secret) AND WATSONX_PROJECT_ID"
	@echo "  (non-secret; or WATSONX_SPACE_ID). WATSONX_URL is optional (defaults to us-south)."
	@echo "  Set a cap in IBM Cloud first."
	@# Provider selection is config-driven (RFC 0033 — no force-knob): the
	@# watsonx overlay mounts an alias config pointing every agent at
	@# `provider: watsonx` (native ibm-watsonx-ai SDK — RFC 0053 §C). Unlike the
	@# openai overlay it (1) installs the ibm-watsonx-ai EXTRA via the
	@# AGENT_EXTRAS build arg — so `--build` is REQUIRED, not just conventional —
	@# and (2) plumbs the SECRET WATSONX_API_KEY plus the non-secret
	@# WATSONX_PROJECT_ID/URL env fallbacks (provider_config wins, RFC 0053 §C).
	@# Preflight: the factory fails CLOSED at agent startup on an absent
	@# project_id/space_id (llm_factory.py — RFC 0053 §C). That is correct, but
	@# it surfaces only as crash-looping agents + an EMPTY web-console persona
	@# picker (the orchestrator still boots and serves the UI), which reads as a
	@# broken build rather than an unfinished config. Catch it HERE — before
	@# compose builds/boots anything — with an actionable message. The id is
	@# NON-secret config resolvable from EITHER channel (resolve_watsonx_config),
	@# so this passes when a non-empty project_id OR space_id is set in ANY of:
	@# the mounted config, the live env, or .env (docker compose reads .env; this
	@# recipe's shell does not, so grep it directly). space_id counts too. All
	@# three empty → this blocks. The value pattern rejects "" (empty quotes).
	@if ! { \
		grep -Eq '^[[:space:]]*(project_id|space_id):[[:space:]]*("[^"]+"|[^[:space:]"])' config/demo/watsonx/optimization.yaml \
		|| [ -n "$$WATSONX_PROJECT_ID$$WATSONX_SPACE_ID" ] \
		|| { [ -f .env ] && grep -Eq '^[[:space:]]*(export[[:space:]]+)?WATSONX_(PROJECT_ID|SPACE_ID)=[[:space:]]*("[^"]+"|[^[:space:]"#])' .env; }; \
	}; then \
		echo "✗ No watsonx project_id found (config, env, or .env all empty → fail-closed at startup)."; \
		echo "  watsonx needs a project_id (or space_id) — NON-secret config the client cannot be"; \
		echo "  built without (RFC 0053 §C). Without it every agent fails closed at startup and the"; \
		echo "  web-console persona picker comes up empty. Set it in EITHER channel:"; \
		echo "    • .env (recommended — keeps your id out of VCS):  WATSONX_PROJECT_ID=<your-project-id>"; \
		echo "      (and, for a non-us-south region, WATSONX_URL=https://<region>.ml.cloud.ibm.com); or"; \
		echo "    • config/demo/watsonx/optimization.yaml: set project_id in all three alias blocks."; \
		echo "  Then re-run:  make demo-watsonx"; \
		exit 1; \
	fi
	docker compose -f docker-compose.yaml -f docker-compose.watsonx.yaml up -d --build
	@echo "✓ watsonx society up. Try:  ./bin/persatrix chat ember-owl"
	@echo "  Stop with: make docker-down"

reset: ## Stop the stack and purge ALL named volumes (channels DB / orchestrator-data, persona memory / ember-owl-data + iron-fox-data + nova-sparrow-data, agent scratch / workspace) — operator workaround for F-3 cross-run state bleed; see docs/issues/ISSUE-0051
	@echo "→ Stopping stack and removing named volumes..."
	@# `docker compose down -v` is idempotent: it tears down whatever is up
	@# (no-op if already down) and removes every volume declared in this
	@# compose project — currently orchestrator-data, ember-owl-data,
	@# iron-fox-data, nova-sparrow-data, and workspace. Re-running after a
	@# successful reset succeeds cleanly.
	docker compose down -v
	@echo "✓ Stack stopped; wiped channels DB (orchestrator-data),"
	@echo "  persona memory (ember-owl-data, iron-fox-data, nova-sparrow-data),"
	@echo "  and agent scratch (workspace)."
	@echo "  Restart with: make docker-up"
	@echo "  Note: this is an operator workaround for F-3 cross-run state bleed."
	@echo "  Root-cause fix (per-session memory namespacing) tracked in"
	@echo "  docs/issues/ISSUE-0051-per-session-memory-namespacing-channels.md"

# ─── Clean ──────────────────────────────────────────────
clean: ## Remove build artifacts
	rm -rf $(GO_BIN) $(PROTO_GO_OUT) $(PROTO_PY_OUT)
	cd cli && $(CARGO) clean
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true

# ─── Issues ─────────────────────────────────────────────
issues: ## Regenerate docs/issues/INDEX.md from per-issue front-matter
	$(PYTHON) scripts/issues.py --print

issues-check: ## Fail if docs/issues/INDEX.md is stale or front-matter is invalid (CI)
	$(PYTHON) scripts/issues.py --check

# ─── RFCs ───────────────────────────────────────────────
rfcs: ## Regenerate docs/rfcs/INDEX.md from per-RFC YAML front-matter
	$(PYTHON) scripts/rfcs.py --print

merged-prs: ## Regenerate docs/merged-prs.md from the squash-merge subjects on main
	$(PYTHON) scripts/merged_prs.py

amendment-evidence-check: ## Fail if a sequencing amendment since 2026-09-12 has no filled-in External evidence section (CI)
	$(PYTHON) scripts/checks/amendment_evidence.py

local-only-refs-check: ## Fail if a tracked file names a file inside a local-only folder such as docs/pr-reviews/ (CI)
	$(PYTHON) scripts/checks/local_only_refs.py

merged-prs-check: ## Fail if docs/merged-prs.md does not match git log, or (exit 3) a shallow clone cannot tell (CI)
	$(PYTHON) scripts/merged_prs.py --check

plan-status-check: ## Fail if a plan's progress table says "PR open" for a PR that has merged, or (exit 3) a shallow clone cannot tell (CI)
	$(PYTHON) scripts/checks/plan_status.py

plan-status-fix: merged-prs ## Flip stale plan rows to merged, with the PR's link and its docs/merged-prs.md date (the hook does this on every commit)
	$(PYTHON) scripts/checks/plan_status.py --fix

rfcs-check: ## Fail if docs/rfcs/INDEX.md is stale, front-matter is invalid, or an RFC's **Status** header line disagrees with it (CI)
	$(PYTHON) scripts/rfcs.py --check

roadmap-status-check: ## Fail if a ROADMAP Component Status row says less than the RFC it names (CI)
	$(PYTHON) scripts/checks/roadmap_status.py

# ─── Version ────────────────────────────────────────────
release-sweep: ## Print the pre-tag gate sweep (dry run); RUN=1 executes, REPORT=path writes the table, ONLY=/SKIP= filter, OPTIONAL=1 adds the Docker smoke, TIMEOUT=secs
	$(PYTHON) scripts/release/sweep.py $(if $(RUN),--execute,) $(if $(REPORT),--report $(REPORT),) $(if $(ONLY),--only "$(ONLY)",) $(if $(SKIP),--skip "$(SKIP)",) $(if $(OPTIONAL),--include-optional,) $(if $(TIMEOUT),--timeout $(TIMEOUT),)

release-doc: ## Open a version-cycle doc from its template (KIND=plan|execution-report VERSION=X.Y.Z CODENAME="…" [PREVIOUS=X.Y.Z] [FORCE=1])
	@test -n "$(KIND)" -a -n "$(VERSION)" -a -n "$(CODENAME)" || (echo "error: KIND, VERSION and CODENAME are required" && exit 1)
	$(PYTHON) scripts/release/open_doc.py --kind $(KIND) --version $(VERSION) --codename "$(CODENAME)" $(if $(PREVIOUS),--previous $(PREVIOUS),) $(if $(FORCE),--force,)

conformance-check: ## Fail if the checkout lacks an artifact the methodology manifest names (docs/methodology/conformance.json)
	$(PYTHON) scripts/checks/methodology_conformance.py

branch-protection-show: ## Diff docs/methodology/branch-protection.json against main's live required checks (gh api)
	$(PYTHON) scripts/release/branch_protection.py --show

branch-protection-apply: ## Apply the versioned required-check set to main (repo admin; owner runs it)
	$(PYTHON) scripts/release/branch_protection.py --apply

bump-version: ## Bump version across all components (VERSION=X.Y.Z [DRY_RUN=--dry-run])
	@test -n "$(VERSION)" || (echo "error: VERSION is required (e.g. make bump-version VERSION=0.3.0)" && exit 1)
	$(PYTHON) scripts/bump_version.py $(VERSION) $(DRY_RUN)
