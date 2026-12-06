"""What a start leaves in a persona's memory store when a migration fails.

Two failures, both met since migration 21 dropped the retired trust
score's two columns from ``relationships`` (ISSUE-0291):

* A store at the latest version whose version list has lost every record
  from migration 17 up, or from an earlier one up.  The runner starts
  again from the highest version on record, and migrations 14 and 17 name
  the dropped columns, so the start fails, loudly and at every attempt,
  until the version list is put right.  What it changes first depends on
  where it starts.  From 15, 16 or 17 it changes no data.  From 14 or
  earlier it runs migration 14's backfill again, which commits: a contact
  note is merged onto its person's relationship row once more, and the
  versions up to 15 are recorded again, before migration 17 fails.  Only
  an edit of ``schema_version`` loses those records on a store that
  reached 21; a crash cannot.
* A SQLite too old for migration 21 on a store that was behind version
  20, as a v0.3.16 store is.  Migration 20 has made its table by the time
  21 refuses, so "nothing changed" is true of the two columns and not of
  the store.

Every case pins the exact version the failed start leaves on record: a
runner that committed where it rolls back would leave one more.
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


async def _full_store(path: Path, *, sam_has_a_row: bool) -> None:
    """A store at the latest version, as an agent that has been in use
    leaves it: a relationship with a peer, and a ``contact:sam`` note from
    before identities moved onto the relationship row.

    With *sam_has_a_row* sam has a relationship row too, the usual case.
    Without it the note stands alone, and migration 14 would write a row
    for it.
    """
    episodic = EpisodicMemory(agent_id=_AGENT, db_path=str(path))
    await episodic.initialize()
    db = episodic._ensure_db()
    await db.execute(
        "INSERT INTO relationships "
        "(participant_id, other_participant_id, interaction_count) "
        "VALUES (?, 'iron-fox', 3)",
        (_AGENT,),
    )
    if sam_has_a_row:
        await db.execute(
            "INSERT INTO relationships "
            "(participant_id, other_participant_id, other_participant_type, "
            "interaction_count) VALUES (?, 'sam', 'user', 1)",
            (_AGENT,),
        )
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


async def _sams_identity(db: aiosqlite.Connection) -> list[object]:
    cursor = await db.execute(
        "SELECT identity FROM relationships WHERE other_participant_id = 'sam'",
    )
    return [row[0] for row in await cursor.fetchall()]


async def _fails_at_migration_17(db: aiosqlite.Connection) -> None:
    with pytest.raises(
        sqlite3.OperationalError,
        match=r"no such column: u\.trust_score",
    ):
        await _apply_migrations(db)
    assert not db.in_transaction


class TestAStoreThatLostItsVersionRecords:
    @pytest.mark.parametrize(("first_lost", "ends_at"), [(17, 16), (16, 15), (15, 15)])
    async def test_from_15_16_or_17_it_fails_and_changes_no_data(
        self,
        tmp_path: Path,
        first_lost: int,
        ends_at: int,
    ) -> None:
        """Migrations 15 and 16 do nothing on a full store, and the record
        the runner wrote last is rolled back with the failure."""
        path = tmp_path / "memory.db"
        await _full_store(path, sam_has_a_row=True)
        async with aiosqlite.connect(path) as db:
            await _lose_version_records(db, first_lost)
            before = await _contents(db)
            assert any("Sam drinks tea" in line for line in before)

            for _start in range(2):
                await _fails_at_migration_17(db)
                assert await _contents(db) == before
                assert await _version(db) == ends_at

    @pytest.mark.parametrize("first_lost", [14, 4])
    async def test_from_14_or_earlier_it_runs_the_backfill_again_before_it_fails(
        self,
        tmp_path: Path,
        first_lost: int,
    ) -> None:
        """Migration 14 merges each contact note onto its person's
        relationship row and commits.  The row changes, nothing else does,
        and versions up to 15 are on record when migration 17 fails."""
        path = tmp_path / "memory.db"
        await _full_store(path, sam_has_a_row=True)
        async with aiosqlite.connect(path) as db:
            await _lose_version_records(db, first_lost)
            before = await _contents(db)
            assert await _sams_identity(db) == [None]

            await _fails_at_migration_17(db)

            assert await _sams_identity(db) == ['{"raw": "Sam drinks tea"}']
            after = await _contents(db)
            gone = [line for line in before if line not in after]
            new = [line for line in after if line not in before]
            assert len(gone) == len(new) == 1, "one row changed, and only that"
            assert "'sam'" in gone[0] and "'sam'" in new[0]
            assert await _version(db) == 15

            # The next start begins at 16: it changes nothing more.
            await _fails_at_migration_17(db)
            assert await _contents(db) == after
            assert await _version(db) == 15

    @pytest.mark.parametrize(("first_lost", "ends_at"), [(14, 13), (4, 12)])
    async def test_a_contact_note_with_no_relationship_row_fails_it_at_migration_14(
        self,
        tmp_path: Path,
        first_lost: int,
        ends_at: int,
    ) -> None:
        """Migration 14 writes a relationship row for such a note, and the
        row it writes names a dropped column.  Nothing is written."""
        path = tmp_path / "memory.db"
        await _full_store(path, sam_has_a_row=False)
        async with aiosqlite.connect(path) as db:
            await _lose_version_records(db, first_lost)
            before = await _contents(db)

            for _start in range(2):
                with pytest.raises(
                    sqlite3.OperationalError,
                    match="table relationships has no column named trust_score",
                ):
                    await _apply_migrations(db)
                assert not db.in_transaction
                assert await _contents(db) == before
                assert await _version(db) == ends_at

    @pytest.mark.parametrize("first_lost", [18, _LATEST])
    async def test_a_replay_from_a_later_migration_still_works(
        self,
        tmp_path: Path,
        first_lost: int,
    ) -> None:
        path = tmp_path / "memory.db"
        await _full_store(path, sam_has_a_row=False)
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
