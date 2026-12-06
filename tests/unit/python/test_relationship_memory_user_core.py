"""
Tests for RelationshipMemory generalized to user participants (RFC 0016 PR 2).

Validates that RelationshipMemory correctly handles participant_type
columns, composite PK preventing user/agent ID collisions, and
Migration 4 idempotency.
"""

import os
import tempfile

import pytest

from agents.memory.relationship import RelationshipMemory

# ─── Fixtures ───────────────────────────────────────────────


@pytest.fixture
async def memory():
    """Create an initialized RelationshipMemory instance with in-memory DB."""
    mem = RelationshipMemory(agent_id="test-agent", db_path=":memory:")
    await mem.initialize()
    yield mem
    await mem.close()


@pytest.fixture
async def file_db_path():
    """Provide a temporary file-based DB path for migration tests."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    yield path
    os.unlink(path)


# ─── User participant interactions ──────────────────────────


class TestUserParticipantInteractions:
    async def test_record_interaction_with_user(self, memory):
        """record_interaction() with other_participant_type='user' stores correctly."""
        iid = await memory.record_interaction(
            "local-user",
            "chat",
            outcome="good conversation",
            sentiment=0.5,
            other_participant_type="user",
        )
        assert iid  # non-empty UUID

        summary = await memory.get_relationship_summary(
            "local-user", other_participant_type="user",
        )
        assert summary.other_participant_id == "local-user"
        assert summary.other_participant_type == "user"
        assert summary.interaction_count == 1

    async def test_unknown_user_reads_as_an_empty_summary(self, memory):
        """A summary for an unknown user has no interactions."""
        summary = await memory.get_relationship_summary(
            "unknown-user", other_participant_type="user",
        )
        assert summary.other_participant_type == "user"
        assert summary.interaction_count == 0


# ─── Composite PK collision tests (OQ 12) ──────────────────


class TestCompositeKeyCollision:
    async def test_user_and_agent_same_id_distinct(self, memory):
        """User 'local' and agent 'local' have distinct relationship rows.

        The composite PK (participant_id, participant_type,
        other_participant_id, other_participant_type) prevents collisions
        between user and agent participants with the same ID (OQ 12).
        """
        # Create relationship with agent named "local"
        await memory.upsert_identity(
            "local", {"name": "the agent"}, other_participant_type="agent",
        )
        # Create relationship with user named "local"
        await memory.upsert_identity(
            "local", {"name": "the person"}, other_participant_type="user",
        )

        agent_identity = await memory.get_identity(
            "local", other_participant_type="agent",
        )
        user_identity = await memory.get_identity(
            "local", other_participant_type="user",
        )

        assert agent_identity == {"name": "the agent"}
        assert user_identity == {"name": "the person"}

    async def test_user_and_agent_same_id_separate_interactions(self, memory):
        """Interactions for user and agent with same ID are tracked separately."""
        await memory.record_interaction(
            "local", "chat", other_participant_type="agent",
        )
        await memory.record_interaction(
            "local", "chat", other_participant_type="user",
        )
        await memory.record_interaction(
            "local", "review", other_participant_type="agent",
        )

        agent_summary = await memory.get_relationship_summary(
            "local", other_participant_type="agent",
        )
        user_summary = await memory.get_relationship_summary(
            "local", other_participant_type="user",
        )

        assert agent_summary.interaction_count == 2
        assert user_summary.interaction_count == 1


# ─── Participant type validation at write boundary (OQ 3) ──


class TestParticipantTypeValidation:
    async def test_upsert_identity_rejects_invalid_type(self, memory):
        """Invalid participant_type is rejected at the write boundary."""
        with pytest.raises(ValueError, match="Invalid participant_type"):
            await memory.upsert_identity(
                "bob", {"name": "Bob"}, other_participant_type="robot",
            )

    async def test_record_interaction_rejects_invalid_type(self, memory):
        """Invalid other_participant_type is rejected at the write boundary."""
        with pytest.raises(ValueError, match="Invalid participant_type"):
            await memory.record_interaction(
                "bob", "chat", other_participant_type="alien",
            )

    async def test_upsert_identity_rejects_invalid_self_type(self, memory):
        """Invalid participant_type for self is rejected."""
        with pytest.raises(ValueError, match="Invalid participant_type"):
            await memory.upsert_identity(
                "bob", {"name": "Bob"}, participant_type="invalid",
            )

    async def test_record_interaction_rejects_invalid_self_type(self, memory):
        """Invalid participant_type for self is rejected."""
        with pytest.raises(ValueError, match="Invalid participant_type"):
            await memory.record_interaction(
                "bob", "chat", participant_type="unknown",
            )


# ─── get_all_relationships with mixed participant types ─────


class TestGetAllRelationshipsMixed:
    async def test_returns_all_relationships_regardless_of_other_type(self, memory):
        """get_all_relationships() returns both agent and user relationships."""
        await memory.record_interaction("bob", "chat")
        await memory.record_interaction(
            "alice", "chat", other_participant_type="user",
        )
        rels = await memory.get_all_relationships()
        assert len(rels) == 2
        ids = {r.other_participant_id for r in rels}
        assert ids == {"bob", "alice"}
        types = {r.other_participant_type for r in rels}
        assert types == {"agent", "user"}


# ─── Migration 4 idempotency ───────────────────────────────


class TestMigration4:
    async def test_migration_idempotent(self, file_db_path):
        """Running migration 4 twice produces no error or duplicate rows."""
        mem1 = RelationshipMemory(agent_id="test", db_path=file_db_path)
        await mem1.initialize()
        await mem1.record_interaction("bob", "chat")
        await mem1.close()

        # Second initialize runs migrations again — should be no-op.
        mem2 = RelationshipMemory(agent_id="test", db_path=file_db_path)
        await mem2.initialize()

        summary = await mem2.get_relationship_summary("bob")
        assert summary.interaction_count == 1
        await mem2.close()

    async def test_migration_v4_recorded(self):
        """Migration v4 version is recorded in schema_version."""
        mem = RelationshipMemory(agent_id="test", db_path=":memory:")
        await mem.initialize()
        db = mem._ensure_db()
        async with db.execute(
            "SELECT version FROM schema_version WHERE version = 4"
        ) as cursor:
            row = await cursor.fetchone()
        assert row is not None
        await mem.close()

    async def test_new_schema_has_participant_columns(self):
        """After migration, relationships table has participant_id column."""
        mem = RelationshipMemory(agent_id="test", db_path=":memory:")
        await mem.initialize()
        db = mem._ensure_db()

        cursor = await db.execute("PRAGMA table_info(relationships)")
        columns = {row[1] for row in await cursor.fetchall()}
        assert "participant_id" in columns
        assert "participant_type" in columns
        assert "other_participant_id" in columns
        assert "other_participant_type" in columns
        # Old columns should NOT exist.
        assert "agent_id" not in columns
        assert "other_agent_id" not in columns
        await mem.close()

    async def test_backfill_preserves_data(self, file_db_path):
        """Existing agent-agent relationships are backfilled as participant_type='agent'."""
        import aiosqlite

        # Create a pre-migration DB with old schema (migration 3 only).
        db = await aiosqlite.connect(file_db_path)
        await db.execute("PRAGMA journal_mode=WAL")
        await db.execute(
            "CREATE TABLE schema_version "
            "(version INTEGER PRIMARY KEY, applied_at REAL NOT NULL, description TEXT)"
        )
        # Record migrations 1-3 as already applied.
        import time
        for v in range(1, 4):
            await db.execute(
                "INSERT INTO schema_version VALUES (?, ?, ?)",
                (v, time.time(), f"migration {v}"),
            )
        # Create old-schema tables.
        await db.execute(
            """
            CREATE TABLE relationships (
                agent_id TEXT NOT NULL,
                other_agent_id TEXT NOT NULL,
                trust_score REAL DEFAULT 0.5,
                interaction_count INTEGER DEFAULT 0,
                last_interaction_at REAL,
                notes TEXT,
                PRIMARY KEY (agent_id, other_agent_id)
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE interactions (
                id TEXT PRIMARY KEY,
                agent_id TEXT NOT NULL,
                other_agent_id TEXT NOT NULL,
                interaction_type TEXT NOT NULL,
                outcome TEXT,
                sentiment REAL DEFAULT 0.0,
                created_at REAL NOT NULL
            )
            """
        )
        # Insert test data in old schema.
        await db.execute(
            "INSERT INTO relationships VALUES (?, ?, ?, ?, ?, ?)",
            ("agent-a", "agent-b", 0.8, 3, time.time(), "trusted colleague"),
        )
        await db.execute(
            "INSERT INTO interactions VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("i1", "agent-a", "agent-b", "collaboration", "success", 0.9, time.time()),
        )
        await db.commit()
        await db.close()

        # Now open with RelationshipMemory — migration 4 should run.
        mem = RelationshipMemory(agent_id="agent-a", db_path=file_db_path)
        await mem.initialize()

        # Verify backfilled data.  ``interaction_count`` is derived
        # per-session from the filtered ``interactions`` subquery (PR 5
        # ISSUE-0080 Policy C), so it reflects the actual visible
        # interaction rows (one) rather than the legacy stored value
        # (three).  The legacy ``relationships.interaction_count``
        # column survives unchanged for the unfiltered admin / debug
        # path.
        summary = await mem.get_relationship_summary("agent-b")
        assert summary.interaction_count == 1
        assert summary.other_participant_type == "agent"
        # The old store's trust score and its note went with their columns
        # in migration 21 (ISSUE-0291).  The rest of the row came through
        # every rebuild on the way: the stored count is the old store's.
        db = mem._ensure_db()
        async with db.execute(
            "SELECT interaction_count, participant_type, "
            "other_participant_type FROM relationships "
            "WHERE other_participant_id = 'agent-b'",
        ) as cursor:
            row = await cursor.fetchone()
        assert row is not None
        assert tuple(row) == (3, "agent", "agent")
        async with db.execute("PRAGMA table_info(relationships)") as cursor:
            columns = {found[1] for found in await cursor.fetchall()}
        assert "participant_id" in columns
        assert not columns & {"trust_score", "notes"}
        assert len(summary.recent_interactions) == 1
        assert summary.recent_interactions[0].participant_type == "agent"
        assert summary.recent_interactions[0].other_participant_type == "agent"
        await mem.close()


# ─── PR 6 review follow-up tests ───────────────────────────


class TestMigrationHandlerRegistry:
    """Tests for the explicit _MIGRATION_HANDLERS registry (PR 2 finding #1)."""

    async def test_unknown_migration_version_raises(self):
        """Unregistered migration version with empty SQL raises RuntimeError.

        After switching from globals().get() to the explicit
        _MIGRATION_HANDLERS dict, a missing handler entry raises RuntimeError.
        (PR 6 review fix: PR 2 test gap #5.)
        """
        import aiosqlite

        from agents.memory.migrations import MIGRATIONS, _apply_migrations

        db = await aiosqlite.connect(":memory:")
        await db.execute("PRAGMA journal_mode=WAL")

        # Temporarily add a fake migration with no SQL and no handler.
        fake_migration = (999, "fake migration with no handler", "")
        original = MIGRATIONS.copy()
        MIGRATIONS.append(fake_migration)
        try:
            with pytest.raises(RuntimeError, match="no SQL and no callable handler"):
                await _apply_migrations(db)
        finally:
            MIGRATIONS.clear()
            MIGRATIONS.extend(original)
            await db.close()

