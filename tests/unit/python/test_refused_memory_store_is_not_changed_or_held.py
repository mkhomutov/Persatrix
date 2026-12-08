"""A memory store that is refused is not changed, and not held open (ISSUE-0292).

An agent refuses a memory store that a later build has migrated
(``test_memory_store_newer_than_build.py``).  A review of that fix found
three things its tests could not see.  They are pinned here.

* **A store the open never made.**  The other tests make their store
  with the code under test, so it already holds every table and index an
  open creates when one is missing.  An open that created one before it
  refused would change nothing there, and every test would pass.  Here
  the store is a file this code never opened, holding the version list
  alone, and it must come back holding the version list alone.

* **What "left as it was" covers.**  No table, row or version record
  changes, whatever state the file was in.  The file is the same byte
  for byte only when it was closed cleanly and is in the mode an agent
  keeps it in: each tier turns that mode on before it reads the version,
  and closing a connection folds writes that were still waiting into
  the main file.  Both are what any open does.

* **A tier that was refused holds no connection.**  It used to keep the
  one it had made, open, and a write through it went into the store that
  had just been refused.
"""

from __future__ import annotations

import asyncio
import sqlite3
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

from ._newer_memory_store_helpers import (
    AGENT,
    LATEST,
    TIER_NAMES,
    TIERS,
    a_copy_not_in_wal_mode,
    a_copy_with_writes_still_waiting,
    a_store_in_use,
    a_store_nothing_here_made,
    database_threads,
    database_threads_left,
    everything_in,
    mark_ahead,
    refusal,
    what_it_holds,
)


def _objects(path: Path) -> list[tuple[str, str]]:
    """Every table, index, trigger and view in the store."""
    connection = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        return connection.execute(
            "SELECT type, name FROM sqlite_master ORDER BY name",
        ).fetchall()
    finally:
        connection.close()


# ─── A store the open never made ─────────────────────────────


class TestAStoreTheOpenNeverMade:
    async def test_the_runner_adds_nothing_before_it_refuses(self, tmp_path: Path) -> None:
        path = tmp_path / "memory.db"
        a_store_nothing_here_made(path, LATEST + 1)
        before = everything_in(path)
        assert _objects(path) == [("table", "schema_version")]

        async with aiosqlite.connect(path) as db:
            with pytest.raises(RuntimeError, match=refusal(LATEST + 1, LATEST)):
                await _apply_migrations(db)

        assert _objects(path) == [("table", "schema_version")]
        assert everything_in(path) == before

    @pytest.mark.parametrize("new_tier", TIERS, ids=TIER_NAMES)
    async def test_a_tier_adds_nothing_before_it_refuses(
        self,
        tmp_path: Path,
        new_tier: Callable[[str], Any],
    ) -> None:
        path = tmp_path / "memory.db"
        a_store_nothing_here_made(path, LATEST + 1)
        before = everything_in(path)

        tier = new_tier(str(path))
        try:
            with pytest.raises(RuntimeError, match=refusal(LATEST + 1, LATEST)):
                await tier.initialize()
        finally:
            await tier.close()

        assert _objects(path) == [("table", "schema_version")]
        assert everything_in(path) == before

    async def test_the_same_file_with_no_version_recorded_is_migrated(
        self,
        tmp_path: Path,
    ) -> None:
        """The control: the file above is left alone for its version.
        Without one, an open fills it."""
        path = tmp_path / "memory.db"
        a_store_nothing_here_made(path, LATEST + 1)
        connection = sqlite3.connect(path)
        connection.execute("DELETE FROM schema_version")
        connection.commit()
        connection.close()

        async with aiosqlite.connect(path) as db:
            await _apply_migrations(db)

        assert len(_objects(path)) > 1


# ─── A store whose file an open does change ──────────────────


@pytest.mark.parametrize("new_tier", TIERS, ids=TIER_NAMES)
class TestAStoreWhoseFileAnOpenChanges:
    """The file's bytes are not promised for these two.  What the store
    holds is."""

    async def test_a_copy_not_in_wal_mode_keeps_all_it_holds(
        self,
        tmp_path: Path,
        new_tier: Callable[[str], Any],
    ) -> None:
        original = tmp_path / "original.db"
        await a_store_in_use(original)
        path = tmp_path / "memory.db"
        a_copy_not_in_wal_mode(original, path)
        mark_ahead(path, LATEST + 1)
        before = what_it_holds(path)

        tier = new_tier(str(path))
        try:
            with pytest.raises(RuntimeError, match=refusal(LATEST + 1, LATEST)):
                await tier.initialize()
        finally:
            await tier.close()

        assert what_it_holds(path) == before

    async def test_a_copy_with_writes_still_waiting_keeps_all_it_holds(
        self,
        tmp_path: Path,
        new_tier: Callable[[str], Any],
    ) -> None:
        original = tmp_path / "original.db"
        await a_store_in_use(original)
        path = tmp_path / "memory.db"
        a_copy_with_writes_still_waiting(original, path, LATEST + 1)
        before = what_it_holds(path)
        assert before["versions"][-1][0] == LATEST + 1

        tier = new_tier(str(path))
        try:
            with pytest.raises(RuntimeError, match=refusal(LATEST + 1, LATEST)):
                await tier.initialize()
        finally:
            await tier.close()

        assert what_it_holds(path) == before


# ─── A tier that was refused holds no connection ─────────────


@pytest.mark.parametrize("new_tier", TIERS, ids=TIER_NAMES)
class TestATierThatWasRefused:
    async def test_it_holds_no_connection(
        self,
        tmp_path: Path,
        new_tier: Callable[[str], Any],
    ) -> None:
        """Nothing here closes the tier: it has to have closed itself."""
        path = tmp_path / "memory.db"
        await a_store_in_use(path)
        mark_ahead(path, LATEST + 1)
        before = everything_in(path)
        threads = database_threads()

        tier = new_tier(str(path))
        with pytest.raises(RuntimeError, match=refusal(LATEST + 1, LATEST)):
            await tier.initialize()

        assert not database_threads_left(since=threads), "the connection it made is closed"
        with pytest.raises(RuntimeError, match="not initiali[sz]ed"):
            tier._ensure_db()
        assert everything_in(path) == before

    @pytest.mark.parametrize(
        "failure",
        [sqlite3.OperationalError("disk I/O error"), asyncio.CancelledError()],
        ids=["an error of the database", "a start that is cancelled"],
    )
    async def test_it_holds_none_when_the_migrations_stop_another_way(
        self,
        tmp_path: Path,
        new_tier: Callable[[str], Any],
        monkeypatch: pytest.MonkeyPatch,
        failure: BaseException,
    ) -> None:
        """The tier closes what it opened whenever the migrations do not
        finish, not for this one error alone."""
        path = tmp_path / "memory.db"
        await a_store_in_use(path)
        threads = database_threads()
        tier = new_tier(str(path))

        async def fail(_db: aiosqlite.Connection) -> None:
            raise failure

        monkeypatch.setattr(f"{type(tier).__module__}._apply_migrations", fail)
        with pytest.raises(type(failure)):
            await tier.initialize()

        assert not database_threads_left(since=threads), "the connection it made is closed"
        with pytest.raises(RuntimeError, match="not initiali[sz]ed"):
            tier._ensure_db()


class TestAWriteAfterTheRefusal:
    """What the open connection allowed: a write into the refused store."""

    async def test_the_episodic_tier_stores_no_episode(self, tmp_path: Path) -> None:
        path = tmp_path / "memory.db"
        await a_store_in_use(path)
        mark_ahead(path, LATEST + 1)
        before = everything_in(path)

        tier = EpisodicMemory(agent_id=AGENT, db_path=str(path))
        with pytest.raises(RuntimeError, match="downgrade unsupported"):
            await tier.initialize()
        with pytest.raises(RuntimeError, match="not initialized"):
            await tier.store_episode("Wrote to a store it may not use", {})

        assert everything_in(path) == before

    async def test_the_relationship_tier_records_no_interaction(self, tmp_path: Path) -> None:
        path = tmp_path / "memory.db"
        await a_store_in_use(path)
        mark_ahead(path, LATEST + 1)
        before = everything_in(path)

        tier = RelationshipMemory(agent_id=AGENT, db_path=str(path))
        with pytest.raises(RuntimeError, match="downgrade unsupported"):
            await tier.initialize()
        with pytest.raises(RuntimeError, match="not initiali[sz]ed"):
            await tier.record_interaction("iron-fox", "chat")

        assert everything_in(path) == before


@pytest.mark.parametrize(
    "new_tier",
    [
        lambda path, db: FactStore(AGENT, path, shared_db=db),
        lambda path, db: CommitmentStore(AGENT, path, shared_db=db),
    ],
    ids=["facts", "commitments"],
)
class TestATierGivenItsConnection:
    async def test_it_leaves_a_refused_connection_to_the_one_that_opened_it(
        self,
        tmp_path: Path,
        new_tier: Callable[[str, aiosqlite.Connection], Any],
    ) -> None:
        """The facts and commitments tiers can work on a connection that
        another tier opened.  That one is not theirs to close."""
        path = tmp_path / "memory.db"
        await a_store_in_use(path)
        mark_ahead(path, LATEST + 1)

        async with aiosqlite.connect(path) as db:
            tier = new_tier(str(path), db)
            with pytest.raises(RuntimeError, match=refusal(LATEST + 1, LATEST)):
                await tier.initialize()

            cursor = await db.execute("SELECT MAX(version) FROM schema_version")
            assert await cursor.fetchone() == (LATEST + 1,), "it is still open"
