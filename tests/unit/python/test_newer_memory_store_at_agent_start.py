"""What an agent process does with a memory store newer than its build (ISSUE-0292).

The store's open is refused, with an error that names the store's
version and the build's (``test_memory_store_newer_than_build.py``).
What follows was ruled on 2026-12-07, by the kind of agent:

* A persona cannot serve without its memory, so its process ends, with
  exit status 1, as for any other store that does not open (ISSUE-0205).
* A task agent, and a shared pool, log the refusal and run on without
  the store, as they do for any other store that does not open.

Either way the log names both versions, so an operator who went back to
an older build reads the cause and not a missing column, and the store
is left as it was.
"""

from __future__ import annotations

import contextlib
import json
import logging
import subprocess
import sys
from collections.abc import AsyncIterator, Callable
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
import yaml

from agents.dispatch import EventDispatcher
from agents.llm_client import LLMClient, LLMResponse
from agents.persona import PersonaMemoryError, create_persona_agent
from agents.persona_runtime import _LLMPersonaAgent
from agents.server import AgentServer
from agents.server_cli import start_or_exit
from agents.server_persona import initialize_persona_agents
from agents.tools.registry import clear_registry

from ._newer_memory_store_helpers import (
    AGENT,
    LATEST,
    a_store_in_use,
    database_threads,
    database_threads_left,
    everything_in,
    mark_ahead,
    names_both_versions,
)
from ._receive_channel_message_helpers import StubAgent

REPO_ROOT = Path(__file__).resolve().parents[3]
# The refusal as one start of this build prints it, for a store marked one ahead.
REFUSAL = (
    f"memory store is at schema version {LATEST + 1}, newer than this "
    f"build supports ({LATEST}); downgrade unsupported"
)


@pytest.fixture(autouse=True)
def _clean_registry():
    clear_registry()
    yield
    clear_registry()


def _client() -> LLMClient:
    provider = AsyncMock()
    provider.create_message = AsyncMock(return_value=LLMResponse(text="ok"))
    provider.format_tool_definitions = MagicMock(return_value=[])
    return LLMClient(provider)


def _persona(db_path: Path) -> _LLMPersonaAgent:
    config: dict[str, Any] = {
        "id": AGENT,
        "type": "persona",
        "name": "Ember Owl",
        "role": "test persona",
        "model": "test-model",
        "max_llm_calls": 3,
        "max_tokens": 4096,
        "tools": [],
        "persona": {"name": "Ember Owl", "background": "ISSUE-0292 test persona."},
        "autonomy": {"level": "reactive", "timers": []},
        "memory": {"db_path": str(db_path), "working": {"max_tokens": 50000}},
    }
    return create_persona_agent(agent_id=AGENT, config=config, llm_client=_client())


def _task_agent(db_path: Path) -> StubAgent:
    """A task agent that asked for a memory store: off unless its config
    says so, and no agent in the shipped config does."""
    return StubAgent(
        agent_id="planner",
        config={"model": "test", "memory": {"enabled": True, "db_path": str(db_path)}},
    )


@pytest.fixture
async def new_server() -> AsyncIterator[Callable[[], AgentServer]]:
    """Build servers that are stopped when the test ends, pass or fail: a
    server left running holds database threads, and the test process
    would then never exit."""
    servers: list[AgentServer] = []

    def build() -> AgentServer:
        server = AgentServer(port=0, orchestrator_url="http://127.0.0.1:1", shutdown_grace=1)
        # The end of a start talks to an orchestrator; none is here.
        server._self_register = AsyncMock(return_value=False)  # type: ignore[method-assign]
        servers.append(server)
        return server

    yield build
    for server in servers:
        with contextlib.suppress(Exception):
            await server.stop()


@pytest.fixture
async def newer_store(tmp_path: Path) -> Path:
    """A store in use, marked one version ahead of this build."""
    path = tmp_path / "memory.db"
    await a_store_in_use(path)
    mark_ahead(path, LATEST + 1)
    return path


# ─── A persona ───────────────────────────────────────────────


class TestAPersona:
    async def test_the_start_stops_and_the_refusal_is_its_cause(
        self,
        newer_store: Path,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        from agents.memory.migrations import MemoryStoreNewerThanBuildError

        agent = _persona(newer_store)
        dispatcher = EventDispatcher()
        try:
            with caplog.at_level(logging.ERROR), pytest.raises(PersonaMemoryError) as raised:
                await initialize_persona_agents({AGENT: agent}, dispatcher, {})
        finally:
            await agent.close_memory()

        assert isinstance(raised.value.__cause__, MemoryStoreNewerThanBuildError)
        assert str(raised.value.__cause__) == REFUSAL
        assert dispatcher.get_agent(AGENT) is None, "it takes no events"
        errors = [r for r in caplog.records if r.levelno == logging.ERROR]
        assert [r.getMessage().split(" — ")[0] for r in errors] == [
            f"Failed to initialize memory for agent {AGENT}",
        ]
        assert names_both_versions(errors[0], LATEST + 1, LATEST)

    async def test_the_process_exits_and_the_store_is_left_as_it_was(
        self,
        newer_store: Path,
        new_server: Callable[[], AgentServer],
    ) -> None:
        before = everything_in(newer_store)
        threads = database_threads()
        server = new_server()
        server.register_agent(_persona(newer_store))

        with pytest.raises(SystemExit) as exit_:
            await start_or_exit(server)

        # A string exit code is printed to stderr and exits with status 1.
        assert exit_.value.code == (
            f"Agent {AGENT} cannot open its memory; the agent process is stopping"
        )
        server._self_register.assert_not_awaited()  # type: ignore[attr-defined]
        assert not database_threads_left(since=threads), "no database thread holds the exit"
        assert everything_in(newer_store) == before

    async def test_a_persona_on_a_store_at_the_builds_version_starts(
        self,
        tmp_path: Path,
        new_server: Callable[[], AgentServer],
    ) -> None:
        path = tmp_path / "memory.db"
        await a_store_in_use(path)
        agent = _persona(path)
        server = new_server()
        server.register_agent(agent)

        await start_or_exit(server)

        assert server._dispatcher.get_agent(AGENT) is agent


# ─── A task agent ────────────────────────────────────────────


class TestATaskAgent:
    async def test_the_refusal_is_logged_and_the_agent_serves_without_its_store(
        self,
        newer_store: Path,
        new_server: Callable[[], AgentServer],
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        before = everything_in(newer_store)
        agent = _task_agent(newer_store)
        server = new_server()
        server.register_agent(agent)

        with caplog.at_level(logging.ERROR):
            await start_or_exit(server)

        errors = [r for r in caplog.records if r.levelno == logging.ERROR]
        assert [r.getMessage() for r in errors] == [
            "Failed to init memory for task agent planner",
        ]
        assert names_both_versions(errors[0], LATEST + 1, LATEST)
        assert agent.memory is None, "it runs without the store"
        assert server.agents == {"planner": agent}, "and is still served"
        server._self_register.assert_awaited_once()  # type: ignore[attr-defined]

        await server.stop()
        assert everything_in(newer_store) == before

    async def test_a_task_agent_on_a_store_at_the_builds_version_has_its_memory(
        self,
        tmp_path: Path,
        new_server: Callable[[], AgentServer],
    ) -> None:
        path = tmp_path / "memory.db"
        await a_store_in_use(path)
        agent = _task_agent(path)
        server = new_server()
        server.register_agent(agent)

        await start_or_exit(server)

        assert agent.memory is not None


# ─── The real process ────────────────────────────────────────


@pytest.mark.parametrize(
    "shared_pool",
    [False, True],
    ids=["no shared pool", "the shipped shared pool"],
)
async def test_the_real_persona_process_exits_with_status_one_and_names_both_versions(
    tmp_path: Path,
    newer_store: Path,
    shared_pool: bool,
) -> None:
    """The whole path, in a real process: ``python -m agents.server``.

    Asserts the exit status a supervisor sees, that the process ends by
    itself, and that its log names both versions.  A shared pool
    keeps its rows in the persona's own file and opens it first, through
    a connection of its own (``config/agents.yaml`` ships one), so with
    it the refusal is met twice: by the pool, which is dropped, and then
    by the persona's memory, which ends the process.
    """
    before = everything_in(newer_store)
    document: dict[str, Any] = {
        "schema_version": "0.2",
        "agents": [
            {
                "id": AGENT,
                "type": "persona",
                "name": "Ember Owl",
                "role": "test persona",
                "model": "quality",
                "max_llm_calls": 3,
                "tools": [],
                "persona": {"name": "Ember Owl", "background": "ISSUE-0292 test persona."},
                "autonomy": {"level": "reactive", "timers": []},
                "memory": {"db_path": str(newer_store)},
            }
        ],
    }
    if shared_pool:
        shipped = yaml.safe_load((REPO_ROOT / "config" / "agents.yaml").read_text(encoding="utf-8"))
        document["shared_memory_pools"] = shipped["shared_memory_pools"]
        assert document["shared_memory_pools"], "the shipped config declares a shared pool"
    config = tmp_path / "agents.yaml"
    config.write_text(yaml.safe_dump(document), encoding="utf-8")

    done = subprocess.run(
        [
            sys.executable,
            "-m",
            "agents.server",
            "--agent",
            AGENT,
            "--config",
            str(config),
            "--workspace",
            str(tmp_path),
            "--port",
            "0",
            # Nothing listens here; the process must not get as far as calling it.
            "--orchestrator-url",
            "http://127.0.0.1:1",
            "--shutdown-grace",
            "1",
        ],
        # A process that does not end is killed here, and the test fails.
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
        env={
            "PATH": "/usr/bin:/bin",
            # The offline demo config: a mock provider, so no key is needed.
            "PERSATRIX_OPTIMIZATION_CONFIG": str(
                REPO_ROOT / "config" / "demo" / "offline" / "optimization.yaml"
            ),
            "OTEL_SDK_DISABLED": "true",
        },
    )

    assert done.returncode == 1, done.stderr[-2000:]
    assert done.stderr.rstrip().splitlines()[-1] == (
        f"Agent {AGENT} cannot open its memory; the agent process is stopping"
    )
    # Each log line that reports the refusal names both versions itself.
    refused = [line for line in done.stderr.splitlines() if REFUSAL in line]
    in_the_log = [json.loads(line)["message"].split(" — ")[0] for line in refused]
    assert in_the_log == (
        ["Failed to initialise shared pool team-knowledge"] if shared_pool else []
    ) + [f"Failed to initialize memory for agent {AGENT}"]
    assert "Could not reach orchestrator" not in done.stderr, "it never tried to register"
    assert everything_in(newer_store) == before
