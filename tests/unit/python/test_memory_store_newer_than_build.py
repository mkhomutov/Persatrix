"""A memory store newer than its build is refused when it is opened (ISSUE-0292).

An agent's memory is one SQLite file, its memory store.  When the store
is opened it is brought up to date: each change to its tables that the
file has not had yet (a *migration*) is applied, and the file records
the number of the last one.

Nothing used to check the opposite case.  A store that a later build had
already migrated was opened as if it were current.  An older build then
worked on tables it did not know, and failed later with an error that
named a column and not the cause, or did not fail at all.

The open now stops, before anything is applied, with an error that names
the store's version and the build's.  These tests pin that for the
runner, for each tier that opens a store, and for the two things that
open one through the episodic tier: a shared pool and a task agent's
memory store.  They also pin that the store is left as it was, down to
the bytes of the file, and that a store at the build's last version, or
behind it, still opens.

What the agent process does with the refusal is in
``test_newer_memory_store_at_agent_start.py``.
"""

from __future__ import annotations

import logging
import pickle
from collections.abc import Callable
from pathlib import Path
from typing import Any

import aiosqlite
import pytest

from agents.memory.commitments import CommitmentStore
from agents.memory.episodic import EpisodicMemory
from agents.memory.facts import FactStore
from agents.memory.migrations import _apply_migrations
from agents.memory.relationship import RelationshipMemory
from agents.memory.shared_pool import SharedMemoryPool, SharedPoolConfig, SharedPoolRegistry
from agents.memory.store import MemoryStore
from agents.server_pools import start_shared_pools

from ._migration_test_helpers import registry_capped_at
from ._newer_memory_store_helpers import AGENT as _AGENT
from ._newer_memory_store_helpers import LATEST as _LATEST
from ._newer_memory_store_helpers import (
    a_store_in_use,
    database_threads,
    everything_in,
    mark_ahead,
    names_both_versions,
    refusal,
)


async def _version(db: aiosqlite.Connection) -> int:
    cursor = await db.execute("SELECT MAX(version) FROM schema_version")
    row = await cursor.fetchone()
    assert row is not None
    return int(row[0])


class TestTheThreadCheck:
    async def test_it_sees_a_connection_that_is_open(self, tmp_path: Path) -> None:
        """The control for every "its connection is closed" below."""
        before = database_threads()

        async with aiosqlite.connect(tmp_path / "memory.db"):
            assert len(database_threads() - before) == 1

        assert database_threads() <= before


# ─── The migration runner ────────────────────────────────────


class TestTheRunner:
    @pytest.mark.parametrize("ahead_by", [1, 79], ids=["one ahead", "far ahead"])
    async def test_a_store_ahead_of_the_build_is_refused(
        self, tmp_path: Path, ahead_by: int,
    ) -> None:
        path = tmp_path / "memory.db"
        await a_store_in_use(path)
        mark_ahead(path, _LATEST + ahead_by)

        async with aiosqlite.connect(path) as db:
            with pytest.raises(RuntimeError, match=refusal(_LATEST + ahead_by, _LATEST)):
                await _apply_migrations(db)

            assert not db.in_transaction, "nothing is left waiting to be committed"

    async def test_the_refusal_carries_both_versions(self, tmp_path: Path) -> None:
        """For a caller that wants the numbers and not the sentence."""
        from agents.memory.migrations import MemoryStoreNewerThanBuildError

        path = tmp_path / "memory.db"
        await a_store_in_use(path)
        mark_ahead(path, _LATEST + 1)

        async with aiosqlite.connect(path) as db:
            with pytest.raises(MemoryStoreNewerThanBuildError) as raised:
                await _apply_migrations(db)

        assert raised.value.store_version == _LATEST + 1
        assert raised.value.build_version == _LATEST

    async def test_the_refusal_shown_as_a_log_line_shows_it_is_the_sentence(
        self, tmp_path: Path,
    ) -> None:
        """An agent's log line prints an error as Python shows an object
        (ISSUE-0279), not its text.  The sentence has to be what that
        shows, and the error still has to copy with its two numbers."""
        path = tmp_path / "memory.db"
        await a_store_in_use(path)
        mark_ahead(path, _LATEST + 1)

        async with aiosqlite.connect(path) as db:
            with pytest.raises(RuntimeError) as raised:
                await _apply_migrations(db)

        assert repr(raised.value) == (
            "MemoryStoreNewerThanBuildError('memory store is at schema version "
            f"{_LATEST + 1}, newer than this build supports ({_LATEST}); "
            "downgrade unsupported')"
        )
        again = pickle.loads(pickle.dumps(raised.value))
        assert str(again) == str(raised.value)
        assert (again.store_version, again.build_version) == (_LATEST + 1, _LATEST)

    async def test_the_builds_version_is_the_last_in_its_own_list(
        self, tmp_path: Path,
    ) -> None:
        """The case an operator meets: a store this build migrated, opened
        by the build before it.  Nothing marks the store; the older build
        is the one whose list ends a migration earlier."""
        path = tmp_path / "memory.db"
        await a_store_in_use(path)

        with registry_capped_at(_LATEST - 1):
            async with aiosqlite.connect(path) as db:
                with pytest.raises(RuntimeError, match=refusal(_LATEST, _LATEST - 1)):
                    await _apply_migrations(db)

    async def test_the_store_is_left_exactly_as_it_was(self, tmp_path: Path) -> None:
        path = tmp_path / "memory.db"
        await a_store_in_use(path)
        mark_ahead(path, _LATEST + 1)
        before = everything_in(path)
        assert before["versions"][-1][0] == _LATEST + 1

        # Each start is refused, and none of them adds up to a change.
        for _start in range(2):
            async with aiosqlite.connect(path) as db:
                with pytest.raises(RuntimeError, match="downgrade unsupported"):
                    await _apply_migrations(db)

        assert everything_in(path) == before

    async def test_a_store_at_the_builds_last_version_still_opens(
        self, tmp_path: Path,
    ) -> None:
        path = tmp_path / "memory.db"
        await a_store_in_use(path)
        before = everything_in(path)

        async with aiosqlite.connect(path) as db:
            await _apply_migrations(db)
            assert await _version(db) == _LATEST

        assert everything_in(path) == before

    async def test_a_store_behind_the_build_is_still_migrated(
        self, tmp_path: Path,
    ) -> None:
        path = tmp_path / "memory.db"
        with registry_capped_at(_LATEST - 1):
            await a_store_in_use(path)
        behind = everything_in(path)
        assert behind["versions"][-1][0] == _LATEST - 1

        async with aiosqlite.connect(path) as db:
            await _apply_migrations(db)
            assert await _version(db) == _LATEST

        after = everything_in(path)
        assert [row[0] for row in after["versions"]] == list(range(1, _LATEST + 1))
        assert after["schema"] != behind["schema"], "the last migration ran"

    async def test_a_new_store_is_still_migrated(self, tmp_path: Path) -> None:
        async with aiosqlite.connect(tmp_path / "memory.db") as db:
            await _apply_migrations(db)

            assert await _version(db) == _LATEST


# ─── Each tier that opens a store ────────────────────────────

# The four tiers that run the migrations when they open.  A persona opens
# the first three; nothing in a deployment opens the commitments tier yet.
TIERS: list[Callable[[str], Any]] = [
    lambda path: EpisodicMemory(agent_id=_AGENT, db_path=path),
    lambda path: RelationshipMemory(agent_id=_AGENT, db_path=path),
    lambda path: FactStore(_AGENT, path),
    lambda path: CommitmentStore(_AGENT, path),
]
TIER_NAMES = ["episodic", "relationship", "facts", "commitments"]


@pytest.mark.parametrize("new_tier", TIERS, ids=TIER_NAMES)
class TestEachTier:
    async def test_it_refuses_a_store_marked_ahead_and_leaves_it_as_it_was(
        self, tmp_path: Path, new_tier: Callable[[str], Any],
    ) -> None:
        path = tmp_path / "memory.db"
        await a_store_in_use(path)
        mark_ahead(path, _LATEST + 1)
        before = everything_in(path)
        threads = database_threads()

        tier = new_tier(str(path))
        try:
            with pytest.raises(RuntimeError, match=refusal(_LATEST + 1, _LATEST)):
                await tier.initialize()
        finally:
            await tier.close()

        assert everything_in(path) == before
        assert database_threads() <= threads, "the connection it made is closed"

    async def test_it_opens_the_same_store_when_nothing_marks_it_ahead(
        self, tmp_path: Path, new_tier: Callable[[str], Any],
    ) -> None:
        """The control: the store above is refused for its version, and
        for nothing else about it."""
        path = tmp_path / "memory.db"
        await a_store_in_use(path)

        tier = new_tier(str(path))
        try:
            await tier.initialize()
        finally:
            await tier.close()


# ─── A shared pool and a task agent's memory store ───────────


def _pool(path: Path) -> SharedMemoryPool:
    return SharedMemoryPool(
        SharedPoolConfig(
            name="team-knowledge", readers=frozenset({"planner"}),
            writers=frozenset({"planner"}),
        ),
        db_path=str(path),
    )


class TestASharedPool:
    """A pool keeps its rows in the hosted agent's own store, and opens
    it through the episodic tier, with a connection of its own."""

    async def test_it_refuses_a_store_marked_ahead(self, tmp_path: Path) -> None:
        path = tmp_path / "memory.db"
        await a_store_in_use(path)
        mark_ahead(path, _LATEST + 1)
        before = everything_in(path)

        pool = _pool(path)
        try:
            with pytest.raises(RuntimeError, match=refusal(_LATEST + 1, _LATEST)):
                await pool.initialize()
        finally:
            await pool.close()

        assert everything_in(path) == before

    async def test_the_start_logs_the_refusal_and_carries_on_without_the_pool(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture,
    ) -> None:
        path = tmp_path / "memory.db"
        await a_store_in_use(path)
        mark_ahead(path, _LATEST + 1)
        before = everything_in(path)
        threads = database_threads()
        registry = SharedPoolRegistry({"team-knowledge": _pool(path)})

        with caplog.at_level(logging.ERROR):
            await start_shared_pools(registry)

        errors = [r for r in caplog.records if r.levelno == logging.ERROR]
        assert [r.getMessage().split(" — ")[0] for r in errors] == [
            "Failed to initialise shared pool team-knowledge",
        ]
        assert names_both_versions(errors[0], _LATEST + 1, _LATEST)
        assert registry.names() == (), "the pool is dropped, and the start goes on"
        assert database_threads() <= threads, "with its connection closed"
        assert everything_in(path) == before

    async def test_the_start_opens_a_pool_on_a_store_at_the_builds_version(
        self, tmp_path: Path,
    ) -> None:
        path = tmp_path / "memory.db"
        await a_store_in_use(path)
        registry = SharedPoolRegistry({"team-knowledge": _pool(path)})

        await start_shared_pools(registry)
        try:
            assert registry.names() == ("team-knowledge",)
        finally:
            await registry.close_all()


class TestATaskAgentsMemoryStore:
    async def test_it_refuses_a_store_marked_ahead(self, tmp_path: Path) -> None:
        path = tmp_path / "memory.db"
        await a_store_in_use(path)
        mark_ahead(path, _LATEST + 1)
        before = everything_in(path)

        store = MemoryStore(agent_id="planner", db_path=str(path))
        try:
            with pytest.raises(RuntimeError, match=refusal(_LATEST + 1, _LATEST)):
                await store.initialize()
        finally:
            # A store that did not open has nothing for its own ``close``
            # to do, so the test closes the connection the tier made.
            await store._episodic.close()

        assert everything_in(path) == before

    async def test_it_opens_a_store_at_the_builds_version(self, tmp_path: Path) -> None:
        path = tmp_path / "memory.db"
        await a_store_in_use(path)

        store = MemoryStore(agent_id="planner", db_path=str(path))
        await store.initialize()
        try:
            assert store._initialized
        finally:
            await store.close()
