"""What a start leaves in a persona's memory store when a migration fails.

Two failures, both met since migration 21 dropped the retired trust
score's two columns from ``relationships`` (ISSUE-0291):

* A store at the latest version whose version list has lost every record
  from migration 17 down, or from an earlier one.  The runner starts
  again from the highest version on record, and migrations 14 and 17 name
  the dropped columns, so the start fails.  It fails loudly and changes no
  data, at every start, until the version list is put right.  Only an
  edit of ``schema_version`` loses those records on a store that reached
  21; a crash cannot.
* A SQLite too old for migration 21 on a store that was behind version
  20, as a v0.3.16 store is.  Migration 20 has made its table by the time
  21 refuses, so "nothing changed" is true of the two columns and not of
  the store.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import aiosqlite
import pytest

from agents.memory.episodic import EpisodicMemory
from agents.memory.migrations import MIGRATIONS, _apply_migrations

from ._migration_test_helpers import registry_capped_at

_AGENT = "ember-owl"
_LATEST = MIGRATIONS[-1][0]


async def _full_store(path: Path, *, contact_note_without_a_row: bool = False) -> None:
    """A store at the latest version with a relationship in it."""
    episodic = EpisodicMemory(agent_id=_AGENT, db_path=str(path))
    await episodic.initialize()
    db = episodic._ensure_db()
    await db.execute(
        "INSERT INTO relationships "
        "(participant_id, other_participant_id, interaction_count) "
        "VALUES (?, 'iron-fox', 3)",
        (_AGENT,),
    )
    if contact_note_without_a_row:
        await db.execute(
            "INSERT INTO notes (id, agent_id, topic, content, created_at, updated_at) "
            "VALUES ('n-1', ?, 'contact:sam', 'Sam drinks tea', 1.0, 1.0)",
            (_AGENT,),
        )
    await db.commit()
    await episodic.close()


async def _lose_version_records(db: aiosqlite.Connection, first_lost: int) -> None:
    await db.execute("DELETE FROM schema_version WHERE version >= ?", (first_lost,))
    await db.commit()


async def _contents(db: aiosqlite.Connection) -> list[str]:
    """The store's schema and every row as SQL, apart from the version list."""
    return [line async for line in db.iterdump() if "schema_version" not in line]


async def _version(db: aiosqlite.Connection) -> int:
    cursor = await db.execute("SELECT MAX(version) FROM schema_version")
    row = await cursor.fetchone()
    assert row is not None
    return int(row[0])


async def _relationship_columns(db: aiosqlite.Connection) -> set[str]:
    cursor = await db.execute("PRAGMA table_info(relationships)")
    return {row[1] for row in await cursor.fetchall()}


class TestAStoreThatLostItsVersionRecords:
    @pytest.mark.parametrize("first_lost", [17, 14, 4])
    async def test_a_replay_that_reaches_migration_17_fails_and_changes_no_data(
        self,
        tmp_path: Path,
        first_lost: int,
    ) -> None:
        path = tmp_path / "memory.db"
        await _full_store(path)
        async with aiosqlite.connect(path) as db:
            await _lose_version_records(db, first_lost)
            before = await _contents(db)
            assert before, "the store has something to lose"

            for _start in range(2):
                with pytest.raises(
                    sqlite3.OperationalError,
                    match=r"no such column: u\.trust_score",
                ):
                    await _apply_migrations(db)
                assert not db.in_transaction
                assert await _contents(db) == before
                assert await _version(db) < 17

    async def test_a_contact_note_with_no_relationship_row_fails_it_at_migration_14(
        self,
        tmp_path: Path,
    ) -> None:
        """Migration 14 writes a relationship row for such a note, and the
        row it writes names a dropped column."""
        path = tmp_path / "memory.db"
        await _full_store(path, contact_note_without_a_row=True)
        async with aiosqlite.connect(path) as db:
            await _lose_version_records(db, 14)
            before = await _contents(db)

            with pytest.raises(
                sqlite3.OperationalError,
                match="table relationships has no column named trust_score",
            ):
                await _apply_migrations(db)
            assert not db.in_transaction
            assert await _contents(db) == before
            assert await _version(db) < 14

    @pytest.mark.parametrize("first_lost", [18, _LATEST])
    async def test_a_replay_from_a_later_migration_still_works(
        self,
        tmp_path: Path,
        first_lost: int,
    ) -> None:
        path = tmp_path / "memory.db"
        await _full_store(path, contact_note_without_a_row=True)
        async with aiosqlite.connect(path) as db:
            await _lose_version_records(db, first_lost)
            before = await _contents(db)

            await _apply_migrations(db)

            assert await _contents(db) == before
            assert await _version(db) == _LATEST


class TestARefusalAfterAnEarlierMigration:
    async def test_a_store_behind_version_20_keeps_what_migration_20_made(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """The table migration 20 made stays, the two columns stay, and the
        version stays 19, so a later start on a newer SQLite finishes both
        migrations."""
        path = tmp_path / "memory.db"
        with registry_capped_at(19):
            episodic = EpisodicMemory(agent_id=_AGENT, db_path=str(path))
            await episodic.initialize()
            await episodic.close()

        async with aiosqlite.connect(path) as db:
            with monkeypatch.context() as old_sqlite:
                old_sqlite.setattr(sqlite3, "sqlite_version_info", (3, 35, 4))
                old_sqlite.setattr(sqlite3, "sqlite_version", "3.35.4")
                with pytest.raises(RuntimeError, match="No column was dropped"):
                    await _apply_migrations(db)

            assert not db.in_transaction
            assert await _version(db) == 19
            assert {"trust_score", "notes"} <= await _relationship_columns(db)
            cursor = await db.execute(
                "SELECT name FROM sqlite_master WHERE name = 'commitments'",
            )
            assert await cursor.fetchone() is not None

            await _apply_migrations(db)

            assert await _version(db) == _LATEST
            assert not {"trust_score", "notes"} & await _relationship_columns(db)
