"""ISSUE-0291 — migration v21 drops the retired trust score's two columns.

A persona's relationship memory kept a trust score for each peer and a
note on the last change of it.  Nothing has read or written either since
the score left the runtime, and this migration drops their columns,
``relationships.trust_score`` and ``relationships.notes``, from each
persona's memory store.  It is the one store migration that ruling (af)
of the sequencing Amendment 2026-12-04 names, and it moves no other data.

Held here:

* a store at version 20 with rows comes out with every other column's
  value, storage type and row id as it went in, and with its indexes, its
  other tables and its search triggers untouched;
* a fresh store ends without the two columns;
* a second run changes nothing, and a drop that stopped half-way is
  finished;
* a second start that waited for the write lock while the first dropped
  the columns drops nothing;
* a store with no row, or with no ``relationships`` table, is fine;
* every relationship call works on the migrated store;
* a SQLite too old to drop a column safely is refused before anything
  changes, and a column that cannot be dropped leaves the store as it was.
"""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import aiosqlite
import pytest

from agents.memory.episodic import EpisodicMemory
from agents.memory.migrations import (
    _MIGRATION_HANDLERS,
    MIGRATIONS,
    _apply_migration_21,
    _apply_migrations,
)
from agents.memory.relationship import RelationshipMemory

from ._migration_test_helpers import registry_capped_at

_AGENT = "ember-owl"

#: The columns the migration drops, and the ones it leaves, in the order
#: the table lists them.
_DROPPED = ("trust_score", "notes")
_KEPT = (
    "participant_id",
    "participant_type",
    "other_participant_id",
    "other_participant_type",
    "interaction_count",
    "last_interaction_at",
    "session_id",
    "principal_id",
    "epoch_id",
    "identity",
)

#: ``(peer, peer's type, trust, count, last seen, note, session, principal,
#: epoch, identity)``.  Between them: two whole-number timestamps, which
#: SQLite stores as integers inside a REAL column; a peer never spoken
#: with; an identity; a note that is missing and one that is empty; a
#: second principal and a second epoch; one id under both peer types.
_ROWS: tuple[tuple[object, ...], ...] = (
    ("iron-fox", "agent", 0.9, 3, 1764892800.0, "shipped the fix", "legacy", "local", "live", None),
    (
        "sam",
        "user",
        0.5,
        0,
        None,
        None,
        "room-1",
        "local",
        "live",
        '{"name": "Sam", "prefs": ["tea"]}',
    ),
    (
        "sam",
        "user",
        0.31,
        7,
        1764892801.25,
        "missed a deadline",
        "room-2",
        "tenant-b",
        "live",
        '{"name": "Samira"}',
    ),
    ("iron-fox", "agent", 0.72, 1, 1764800000.5, None, "room-3", "local", "run-7", None),
    ("sam", "agent", 0.5, 2, 1700000000.0, "", "legacy", "local", "live", None),
)


async def _store_at_version_20(
    path: Path,
    rows: tuple[tuple[object, ...], ...] = _ROWS,
) -> None:
    """Write a persona's store as the build before this migration left it.

    The episodic tier opens it, so the notes table and the search
    triggers on it are there when the migration runs: a store in use has
    them, and one of the dropped columns shares the table's name.
    """
    with registry_capped_at(20):
        episodic = EpisodicMemory(agent_id=_AGENT, db_path=str(path))
        await episodic.initialize()
        db = episodic._ensure_db()
        await db.executemany(
            """
            INSERT INTO relationships
                (participant_id, participant_type,
                 other_participant_id, other_participant_type,
                 trust_score, interaction_count, last_interaction_at, notes,
                 session_id, principal_id, epoch_id, identity)
            VALUES (?, 'agent', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [(_AGENT, *row) for row in rows],
        )
        await db.executemany(
            """
            INSERT INTO interactions
                (id, participant_id, participant_type,
                 other_participant_id, other_participant_type,
                 interaction_type, outcome, sentiment, created_at)
            VALUES (?, ?, 'agent', 'iron-fox', 'agent', 'conversation', ?, 0.0, ?)
            """,
            [(f"i-{n}", _AGENT, f"talk {n}", 1764892700.0 + n) for n in range(3)],
        )
        await db.execute(
            "INSERT INTO notes (id, agent_id, topic, content, created_at, updated_at) "
            "VALUES ('n-1', ?, 'contact:sam', 'Sam drinks tea', 1.0, 1.0)",
            (_AGENT,),
        )
        await db.execute(
            "INSERT INTO episodes (id, agent_id, summary, created_at) "
            "VALUES ('ep-1', ?, 'a talk about tea', 1.0)",
            (_AGENT,),
        )
        await db.commit()
        await episodic.close()


async def _columns(db: aiosqlite.Connection) -> dict[str, tuple[object, ...]]:
    """Each column of ``relationships``: its type, whether it may be empty,
    its default and its place in the key."""
    cursor = await db.execute("PRAGMA table_info(relationships)")
    return {row[1]: tuple(row[2:]) for row in await cursor.fetchall()}


async def _kept_rows(db: aiosqlite.Connection) -> list[tuple[object, ...]]:
    """Every row's id, and each surviving column's value and storage type."""
    select = ", ".join(f"{name}, typeof({name})" for name in _KEPT)
    cursor = await db.execute(
        f"SELECT rowid, {select} FROM relationships ORDER BY rowid",  # noqa: S608
    )
    return [tuple(row) for row in await cursor.fetchall()]


async def _everything_else(
    db: aiosqlite.Connection,
) -> tuple[list[tuple[object, ...]], dict[str, list[str]]]:
    """The store apart from the ``relationships`` table's own definition
    and rows, and the list of versions: every other table, index and
    trigger as defined, and every other table's rows."""
    cursor = await db.execute(
        "SELECT type, name, tbl_name, sql FROM sqlite_master "
        "WHERE NOT (type = 'table' AND name = 'relationships') "
        "ORDER BY type, name",
    )
    schema = [tuple(row) for row in await cursor.fetchall()]
    rows: dict[str, list[str]] = {}
    for kind, name, _table, _sql in schema:
        if kind != "table" or name == "schema_version":
            continue
        cursor = await db.execute(f'SELECT * FROM "{name}"')  # noqa: S608
        rows[str(name)] = sorted(repr(row) for row in await cursor.fetchall())
    return schema, rows


async def _version(db: aiosqlite.Connection) -> int:
    cursor = await db.execute("SELECT MAX(version) FROM schema_version")
    row = await cursor.fetchone()
    assert row is not None
    return int(row[0])


@pytest.fixture
async def store(tmp_path: Path):
    """A connection to a version-20 store with rows, not yet migrated."""
    path = tmp_path / "memory.db"
    await _store_at_version_20(path)
    db = await aiosqlite.connect(path)
    yield db
    await db.close()


class TestTheRegistry:
    def test_migration_21_has_a_handler(self) -> None:
        entry = next(entry for entry in MIGRATIONS if entry[0] == 21)
        assert entry[2] == "", "a column drop is not SQL the runner may replay"
        assert _MIGRATION_HANDLERS[21] is _apply_migration_21


class TestAFreshStore:
    async def test_ends_without_the_two_columns(self) -> None:
        memory = RelationshipMemory(agent_id=_AGENT, db_path=":memory:")
        await memory.initialize()
        try:
            db = memory._ensure_db()
            assert tuple(await _columns(db)) == _KEPT
            assert await _version(db) >= 21
        finally:
            await memory.close()

    async def test_keeps_its_key_and_its_indexes(self) -> None:
        memory = RelationshipMemory(agent_id=_AGENT, db_path=":memory:")
        await memory.initialize()
        try:
            db = memory._ensure_db()
            columns = await _columns(db)
            in_key = sorted((place, name) for name, (*_, place) in columns.items() if place)
            assert [name for _, name in in_key] == [
                "participant_id",
                "participant_type",
                "other_participant_id",
                "other_participant_type",
                "principal_id",
                "epoch_id",
            ]
            cursor = await db.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type = 'index' AND tbl_name = 'relationships' "
                "AND sql IS NOT NULL ORDER BY name",
            )
            assert [row[0] for row in await cursor.fetchall()] == [
                "idx_rel_epoch",
                "idx_rel_principal",
                "idx_rel_session",
                "idx_relationships_participant",
            ]
        finally:
            await memory.close()


class TestAStoreAtVersion20:
    async def test_the_store_built_here_is_one(
        self,
        store: aiosqlite.Connection,
    ) -> None:
        """What every test below starts from: version 20, both columns, and
        the scores and notes an older build wrote."""
        assert await _version(store) == 20
        assert set(_DROPPED) <= set(await _columns(store))
        cursor = await store.execute(
            "SELECT trust_score, notes FROM relationships ORDER BY rowid",
        )
        assert [tuple(row) for row in await cursor.fetchall()] == [
            (row[2], row[5]) for row in _ROWS
        ]

    async def test_every_other_column_comes_through(
        self,
        store: aiosqlite.Connection,
    ) -> None:
        before = await _kept_rows(store)
        assert len(before) == len(_ROWS)

        await _apply_migrations(store)

        assert await _kept_rows(store) == before
        # A whole-number timestamp is still a REAL, not the integer SQLite
        # keeps it as on disk.
        last_seen = _KEPT.index("last_interaction_at")
        assert {row[1 + 2 * last_seen]: row[2 + 2 * last_seen] for row in before} == {
            1764892800.0: "real",
            None: "null",
            1764892801.25: "real",
            1764800000.5: "real",
            1700000000.0: "real",
        }

    async def test_the_handler_commits_what_it_did(
        self,
        store: aiosqlite.Connection,
        tmp_path: Path,
    ) -> None:
        """Run by itself it leaves no transaction open: an open one would
        hold the store's write lock, and another connection would still
        see the two columns."""
        await _apply_migration_21(store)

        assert not store.in_transaction
        async with aiosqlite.connect(tmp_path / "memory.db") as other:
            assert tuple(await _columns(other)) == _KEPT

    async def test_the_two_columns_go_and_the_rest_are_defined_as_before(
        self,
        store: aiosqlite.Connection,
    ) -> None:
        before = await _columns(store)

        await _apply_migrations(store)

        after = await _columns(store)
        assert tuple(after) == _KEPT
        assert after == {name: before[name] for name in _KEPT}
        assert await _version(store) == 21

    async def test_nothing_else_in_the_store_changes(
        self,
        store: aiosqlite.Connection,
    ) -> None:
        """The indexes on the table, the notes table that shares a dropped
        column's name, the search triggers on it, the interactions and
        every earlier version's record."""
        before = await _everything_else(store)
        cursor = await store.execute("SELECT * FROM schema_version ORDER BY version")
        versions = [tuple(row) for row in await cursor.fetchall()]
        assert {"notes", "interactions", "episodes"} <= set(before[1])
        assert before[1]["notes"] and before[1]["interactions"]

        await _apply_migrations(store)

        assert await _everything_else(store) == before
        cursor = await store.execute("SELECT * FROM schema_version ORDER BY version")
        after = [tuple(row) for row in await cursor.fetchall()]
        assert after[:-1] == versions
        assert after[-1][0] == 21

    async def test_the_key_still_holds_one_row_for_a_pair(
        self,
        store: aiosqlite.Connection,
    ) -> None:
        await _apply_migrations(store)
        with pytest.raises(sqlite3.IntegrityError):
            await store.execute(
                "INSERT INTO relationships "
                "(participant_id, other_participant_id) VALUES (?, 'iron-fox')",
                (_AGENT,),
            )

    async def test_a_new_row_takes_the_defaults_it_took_before(
        self,
        store: aiosqlite.Connection,
    ) -> None:
        await _apply_migrations(store)
        await store.execute(
            "INSERT INTO relationships "
            "(participant_id, other_participant_id) VALUES (?, 'nova-sparrow')",
            (_AGENT,),
        )
        cursor = await store.execute(
            "SELECT participant_type, other_participant_type, interaction_count, "
            "last_interaction_at, session_id, principal_id, epoch_id, identity "
            "FROM relationships WHERE other_participant_id = 'nova-sparrow'",
        )
        assert tuple(await cursor.fetchone() or ()) == (
            "agent",
            "agent",
            0,
            None,
            "legacy",
            "local",
            "live",
            None,
        )

    async def test_a_note_can_still_be_written(
        self,
        store: aiosqlite.Connection,
    ) -> None:
        """The notes table has triggers that keep its search index, and the
        drop makes SQLite read every trigger again."""
        await _apply_migrations(store)
        await store.execute(
            "INSERT INTO notes (id, agent_id, topic, content, created_at, updated_at) "
            "VALUES ('n-2', ?, 'contact:amy', 'Amy rows', 2.0, 2.0)",
            (_AGENT,),
        )
        cursor = await store.execute("SELECT id FROM notes ORDER BY id")
        assert [row[0] for row in await cursor.fetchall()] == ["n-1", "n-2"]


class TestRunningItAgain:
    async def test_a_second_run_of_the_handler_changes_nothing(
        self,
        store: aiosqlite.Connection,
    ) -> None:
        await _apply_migrations(store)
        rows, columns = await _kept_rows(store), await _columns(store)

        await _apply_migration_21(store)

        assert await _kept_rows(store) == rows
        assert await _columns(store) == columns

    async def test_a_second_start_records_the_version_once(
        self,
        store: aiosqlite.Connection,
    ) -> None:
        await _apply_migrations(store)
        await _apply_migrations(store)
        cursor = await store.execute(
            "SELECT COUNT(*) FROM schema_version WHERE version = 21",
        )
        assert tuple(await cursor.fetchone() or ()) == (1,)

    async def test_a_run_with_nothing_to_drop_takes_no_write_lock(
        self,
        store: aiosqlite.Connection,
        tmp_path: Path,
    ) -> None:
        """A replay has nothing to write, so it does not wait for, or fail
        on, another connection that is writing to the store."""
        await _apply_migrations(store)
        path = tmp_path / "memory.db"
        async with (
            aiosqlite.connect(path) as writer,
            aiosqlite.connect(path, timeout=0.2) as late,
        ):
            await writer.execute("BEGIN IMMEDIATE")
            await _apply_migration_21(late)
            await writer.rollback()

    @pytest.mark.parametrize("already_gone", _DROPPED)
    async def test_a_drop_that_stopped_half_way_is_finished(
        self,
        store: aiosqlite.Connection,
        already_gone: str,
    ) -> None:
        """A store that lost one column and never recorded the version."""
        before = await _kept_rows(store)
        await store.execute(
            f"ALTER TABLE relationships DROP COLUMN {already_gone}",
        )
        await store.commit()

        await _apply_migrations(store)

        assert tuple(await _columns(store)) == _KEPT
        assert await _kept_rows(store) == before
        assert await _version(store) == 21

    async def test_another_start_drops_them_while_this_one_waits_for_the_lock(
        self,
        store: aiosqlite.Connection,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Two agent processes that share a store file and start together:
        the second saw both columns, then waited for the write lock while
        the first dropped them.  It drops what is left once it has the
        lock, which is nothing."""
        waited: list[str] = []
        async with aiosqlite.connect(tmp_path / "memory.db") as late:
            real_execute = late.execute

            async def execute(sql: str, *args: object) -> aiosqlite.Cursor:
                if sql.startswith("BEGIN"):
                    waited.append(sql)
                    await _apply_migration_21(store)
                return await real_execute(sql, *args)

            monkeypatch.setattr(late, "execute", execute)
            await _apply_migration_21(late)
            assert not late.in_transaction

        assert waited == ["BEGIN IMMEDIATE"], "the second start asked for the lock"
        assert tuple(await _columns(store)) == _KEPT


class TestStoresWithLessInThem:
    async def test_a_store_that_never_had_a_row(self, tmp_path: Path) -> None:
        path = tmp_path / "empty.db"
        await _store_at_version_20(path, rows=())
        db = await aiosqlite.connect(path)
        try:
            assert set(_DROPPED) <= set(await _columns(db))
            await _apply_migrations(db)
            assert tuple(await _columns(db)) == _KEPT
            assert await _kept_rows(db) == []
        finally:
            await db.close()

    async def test_a_store_without_the_table(self) -> None:
        """A store restored in part: the version list says 20 and the
        table is not there.  Nothing is dropped and nothing is made."""
        db = await aiosqlite.connect(":memory:")
        try:
            await db.execute(
                "CREATE TABLE schema_version (version INTEGER PRIMARY KEY, "
                "applied_at REAL NOT NULL, description TEXT)",
            )
            await db.executemany(
                "INSERT INTO schema_version VALUES (?, 0.0, 'restored')",
                [(version,) for version in range(1, 21)],
            )
            await db.commit()

            await _apply_migrations(db)

            cursor = await db.execute(
                "SELECT name FROM sqlite_master WHERE name = 'relationships'",
            )
            assert await cursor.fetchone() is None
            assert await _version(db) == 21
        finally:
            await db.close()


class TestEveryRelationshipCallWorksAfterIt:
    """An agent that starts on a version-20 store: the start migrates it,
    and each call then reads and writes the rows the older build left."""

    @pytest.fixture
    async def memory(self, tmp_path: Path):
        path = tmp_path / "memory.db"
        await _store_at_version_20(path)
        memory = RelationshipMemory(agent_id=_AGENT, db_path=str(path))
        await memory.initialize()
        yield memory
        await memory.close()

    async def test_the_start_migrated_the_store(
        self,
        memory: RelationshipMemory,
    ) -> None:
        assert tuple(await _columns(memory._ensure_db())) == _KEPT

    async def test_an_interaction_is_added_to_a_row_that_was_there(
        self,
        memory: RelationshipMemory,
    ) -> None:
        assert (await memory.get_relationship_summary("iron-fox")).interaction_count == 3
        await memory.record_interaction("iron-fox", "conversation", outcome="after")
        summary = await memory.get_relationship_summary("iron-fox")
        assert summary.interaction_count == 4
        assert "after" in {i.outcome for i in summary.recent_interactions}
        cursor = await memory._ensure_db().execute(
            "SELECT interaction_count FROM relationships "
            "WHERE other_participant_id = 'iron-fox' AND epoch_id = 'live'",
        )
        assert tuple(await cursor.fetchone() or ()) == (4,)

    async def test_an_identity_is_read_and_added_to(
        self,
        memory: RelationshipMemory,
    ) -> None:
        assert await memory.get_identity("sam", other_participant_type="user") == {
            "name": "Sam",
            "prefs": ["tea"],
        }
        await memory.upsert_identity(
            "sam",
            {"role": "pilot"},
            other_participant_type="user",
        )
        assert await memory.get_identity("sam", other_participant_type="user") == {
            "name": "Sam",
            "prefs": ["tea"],
            "role": "pilot",
        }

    async def test_a_new_peer_gets_a_row(self, memory: RelationshipMemory) -> None:
        await memory.record_interaction("nova-sparrow", "conversation")
        await memory.upsert_identity(
            "amy",
            {"name": "Amy"},
            other_participant_type="user",
        )
        assert (await memory.get_relationship_summary("nova-sparrow")).interaction_count == 1
        assert await memory.get_identity("amy", other_participant_type="user") == {
            "name": "Amy",
        }

    async def test_a_stranger_reads_as_an_empty_summary(
        self,
        memory: RelationshipMemory,
    ) -> None:
        summary = await memory.get_relationship_summary("nobody")
        assert summary.interaction_count == 0
        assert summary.recent_interactions == []

    async def test_the_list_read_returns_the_rows_that_were_there(
        self,
        memory: RelationshipMemory,
    ) -> None:
        listed = await memory.get_all_relationships(sessions="*")
        assert [(r.other_participant_id, r.other_participant_type) for r in listed] == [
            ("iron-fox", "agent"),
            ("sam", "agent"),
            ("sam", "user"),
        ]


class TestWhatItRefuses:
    async def _unchanged(self, store: aiosqlite.Connection) -> None:
        """Both columns, every row and version 20, and no write left open."""
        assert set(_DROPPED) <= set(await _columns(store))
        cursor = await store.execute(
            "SELECT trust_score, notes FROM relationships ORDER BY rowid",
        )
        assert [tuple(row) for row in await cursor.fetchall()] == [
            (row[2], row[5]) for row in _ROWS
        ]
        assert await _version(store) == 20
        assert not store.in_transaction

    @pytest.mark.parametrize("version", [(3, 35, 4), (3, 35, 0), (3, 9, 0)])
    async def test_a_sqlite_too_old_to_drop_a_column_safely(
        self,
        store: aiosqlite.Connection,
        monkeypatch: pytest.MonkeyPatch,
        version: tuple[int, int, int],
    ) -> None:
        """SQLite could drop a column from 3.35.0 and could corrupt the
        file doing it until 3.35.5.  3.9.0 is older than both, and reads
        as newer to a check that compares the versions as text."""
        text = ".".join(str(part) for part in version)
        monkeypatch.setattr(sqlite3, "sqlite_version_info", version)
        monkeypatch.setattr(sqlite3, "sqlite_version", text)
        told = rf"3\.35\.5 or newer.*SQLite {re.escape(text)}\. No column was dropped"
        with pytest.raises(RuntimeError, match=told):
            await _apply_migrations(store)
        await self._unchanged(store)

    async def test_the_refusal_comes_before_any_drop(
        self,
        store: aiosqlite.Connection,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """The handler by itself, where no runner rolls a drop back: the
        columns are still there on its own connection, and it opened no
        transaction to drop them in."""
        monkeypatch.setattr(sqlite3, "sqlite_version_info", (3, 35, 4))
        monkeypatch.setattr(sqlite3, "sqlite_version", "3.35.4")
        with pytest.raises(RuntimeError):
            await _apply_migration_21(store)
        assert not store.in_transaction
        assert set(_DROPPED) <= set(await _columns(store))

    async def test_the_first_sqlite_that_is_new_enough(
        self,
        store: aiosqlite.Connection,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(sqlite3, "sqlite_version_info", (3, 35, 5))
        await _apply_migrations(store)
        assert tuple(await _columns(store)) == _KEPT

    async def test_an_old_sqlite_with_nothing_to_drop_is_not_refused(
        self,
        store: aiosqlite.Connection,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        await _apply_migrations(store)
        monkeypatch.setattr(sqlite3, "sqlite_version_info", (3, 34, 1))
        await _apply_migration_21(store)
        assert tuple(await _columns(store)) == _KEPT

    @pytest.mark.parametrize("column", _DROPPED)
    @pytest.mark.parametrize(
        ("kind", "made_by_hand"),
        [
            ("index", "CREATE INDEX made_by_hand ON relationships({column})"),
            ("view", "CREATE VIEW made_by_hand AS SELECT {column} FROM relationships"),
            (
                "trigger",
                "CREATE TRIGGER made_by_hand AFTER UPDATE ON relationships "
                "BEGIN SELECT NEW.{column}; END",
            ),
        ],
    )
    async def test_a_column_that_cannot_be_dropped_leaves_both(
        self,
        store: aiosqlite.Connection,
        column: str,
        kind: str,
        made_by_hand: str,
    ) -> None:
        """SQLite will not drop a column that an index or a view names, or
        a trigger on the table.  No shipped build made one; a store that
        has one is left whole, with neither column dropped, and the start
        fails."""
        await store.execute(made_by_hand.format(column=column))
        await store.commit()
        told = rf"error in {kind} made_by_hand after drop column: .*{column}"
        with pytest.raises(sqlite3.OperationalError, match=told):
            await _apply_migrations(store)
        await self._unchanged(store)
