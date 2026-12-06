"""Two agent processes that open one memory store in the same moment, at
migration 21 (ISSUE-0291).

The shipped configuration lets several personas name one store file
outside Docker Compose, so two processes can both find the retired trust
score's two columns still there.  The handler takes the write lock before
it drops them, and reads which are left again once it holds the lock, so
the one that waited drops nothing.

Two tests of that, and what each can show:

* The first puts the whole of one start where the other asks for the
  lock.  Nothing waits in it.  It shows that the second read comes after
  the request for the lock, and that it is the one the handler uses.
* The second makes a start really wait: another connection holds the
  write lock, drops the columns and commits while the start is blocked.
  A handler that opened its transaction without taking the lock would
  fail here on its first drop.  Every wait is bounded, so a broken
  handler fails the test and cannot hang it.

Neither covers the runner's own record of the version.  Of two runs of
the migrations at once, one still fails there, as it does for any
migration: the connection that holds the lock below never writes that
record.
"""

from __future__ import annotations

import asyncio
import sqlite3
from pathlib import Path
from typing import Any

import aiosqlite
import pytest

from agents.memory.episodic import EpisodicMemory
from agents.memory.migrations import _apply_migration_21, _apply_migrations

from ._migration_test_helpers import registry_capped_at

_AGENT = "ember-owl"
_DROPPED = ("trust_score", "notes")

#: The longest any single wait below may last, in seconds.
_BOUND = 5.0


async def _store_at_version_20(path: Path) -> None:
    """A persona's store as the build before migration 21 left it, with a
    score and a note in it."""
    with registry_capped_at(20):
        episodic = EpisodicMemory(agent_id=_AGENT, db_path=str(path))
        await episodic.initialize()
        db = episodic._ensure_db()
        await db.execute(
            "INSERT INTO relationships "
            "(participant_id, other_participant_id, trust_score, notes) "
            "VALUES (?, 'iron-fox', 0.9, 'kept a promise')",
            (_AGENT,),
        )
        await db.commit()
        await episodic.close()


async def _still_there(db: aiosqlite.Connection) -> set[str]:
    cursor = await db.execute("PRAGMA table_info(relationships)")
    return {row[1] for row in await cursor.fetchall()} & set(_DROPPED)


async def _version(db: aiosqlite.Connection) -> int:
    cursor = await db.execute("SELECT MAX(version) FROM schema_version")
    row = await cursor.fetchone()
    assert row is not None
    return int(row[0])


class TestTwoStartsAtOnce:
    async def test_the_list_read_before_the_lock_is_not_the_one_used(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """The second start saw both columns.  The first dropped them
        before the second had the lock.  The second drops what is left
        once it has the lock, which is nothing."""
        path = tmp_path / "memory.db"
        await _store_at_version_20(path)
        asked: list[str] = []
        async with aiosqlite.connect(path) as first, aiosqlite.connect(path) as late:
            real_execute = late.execute

            async def execute(sql: str, *args: object) -> aiosqlite.Cursor:
                if sql.startswith("BEGIN"):
                    asked.append(sql)
                    await _apply_migration_21(first)
                return await real_execute(sql, *args)

            monkeypatch.setattr(late, "execute", execute)
            await _apply_migration_21(late)

            assert not late.in_transaction
            assert asked == ["BEGIN IMMEDIATE"], "the second start asked for the lock"
            assert await _still_there(late) == set()

    async def test_a_start_that_waits_for_the_write_lock_drops_nothing(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Another connection holds the write lock when the start asks for
        it, and drops both columns before it lets go.  The start waits,
        finds nothing left to drop, and records the version."""
        path = tmp_path / "memory.db"
        await _store_at_version_20(path)
        holder = sqlite3.connect(path, isolation_level=None, timeout=_BOUND)
        asked = asyncio.Event()
        try:
            holder.execute("BEGIN IMMEDIATE")
            async with aiosqlite.connect(path, timeout=_BOUND) as late:
                real_execute = late.execute

                def execute(sql: str, *args: Any) -> Any:
                    # Not a coroutine: the runner also uses what this
                    # returns as a context manager.
                    if sql.startswith("BEGIN"):
                        asked.set()
                    return real_execute(sql, *args)

                monkeypatch.setattr(late, "execute", execute)
                start = asyncio.create_task(_apply_migrations(late))
                try:
                    await asyncio.wait_for(asked.wait(), timeout=_BOUND)
                    await asyncio.sleep(0.2)
                    assert not start.done(), "the start is waiting for the lock"

                    for column in _DROPPED:
                        holder.execute(f"ALTER TABLE relationships DROP COLUMN {column}")
                    holder.execute("COMMIT")

                    await asyncio.wait_for(start, timeout=_BOUND)
                finally:
                    # On a failure above: let go of the lock, so that
                    # nothing is left waiting for it, and end the start.
                    if holder.in_transaction:
                        holder.execute("ROLLBACK")
                    start.cancel()
                    await asyncio.gather(start, return_exceptions=True)

                assert not late.in_transaction
                assert await _still_there(late) == set()
                assert await _version(late) == 21
        finally:
            holder.close()
