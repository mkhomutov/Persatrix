"""
Tests for RelationshipMemory — per-agent-pair interaction tracking.

All tests use in-memory SQLite (:memory:) for isolation and speed.
"""

import pytest

from agents.memory.relationship import (
    Interaction,
    RelationshipMemory,
    RelationshipSummary,
)

# ─── Fixtures ───────────────────────────────────────────────


@pytest.fixture
async def memory():
    """Create an initialized RelationshipMemory instance with in-memory DB."""
    mem = RelationshipMemory(agent_id="test-agent", db_path=":memory:")
    await mem.initialize()
    yield mem
    await mem.close()


@pytest.fixture
async def memory_pair():
    """Two RelationshipMemory instances with different agent IDs on the same DB."""
    import os
    import tempfile

    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    try:
        mem_a = RelationshipMemory(agent_id="agent-a", db_path=path)
        mem_b = RelationshipMemory(agent_id="agent-b", db_path=path)
        await mem_a.initialize()
        await mem_b.initialize()
        yield mem_a, mem_b
        await mem_a.close()
        await mem_b.close()
    finally:
        os.unlink(path)


# ─── Dataclass tests ────────────────────────────────────────


class TestDataclasses:
    def test_interaction_fields(self):
        i = Interaction(
            id="i1",
            participant_id="a",
            participant_type="agent",
            other_participant_id="b",
            other_participant_type="agent",
            interaction_type="task_delegation",
            outcome="success",
            sentiment=0.8,
            created_at=1000.0,
        )
        assert i.interaction_type == "task_delegation"
        assert i.sentiment == 0.8

    def test_relationship_summary_defaults(self):
        s = RelationshipSummary(
            other_participant_id="b",
            other_participant_type="agent",
            interaction_count=0,
            last_interaction_at=None,
        )
        assert s.recent_interactions == []


# ─── Initialization ─────────────────────────────────────────


class TestInitialization:
    async def test_initialize_creates_tables(self, memory):
        """Migration v3 creates relationships and interactions tables."""
        db = memory._ensure_db()
        # Check relationships table exists
        async with db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='relationships'"
        ) as cursor:
            row = await cursor.fetchone()
        assert row is not None

        # Check interactions table exists
        async with db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='interactions'"
        ) as cursor:
            row = await cursor.fetchone()
        assert row is not None

    async def test_migration_v3_recorded(self, memory):
        db = memory._ensure_db()
        async with db.execute(
            "SELECT version FROM schema_version WHERE version = 3"
        ) as cursor:
            row = await cursor.fetchone()
        assert row is not None

    async def test_not_initialized_raises(self):
        mem = RelationshipMemory(agent_id="test", db_path=":memory:")
        with pytest.raises(RuntimeError, match="not initialized"):
            await mem.get_relationship_summary("other")

    async def test_close_idempotent(self, memory):
        await memory.close()
        await memory.close()  # Should not raise

    async def test_double_initialize_no_leak(self):
        """Calling initialize() twice closes the previous connection."""
        mem = RelationshipMemory(agent_id="test", db_path=":memory:")
        await mem.initialize()
        # Record a relationship on first connection.
        await mem.record_interaction("bob", "chat")
        # Re-initialize — old connection should be closed, new one opened.
        # In-memory DB is lost, so bob should not exist.
        await mem.initialize()
        assert await mem.get_all_relationships() == []
        await mem.close()


# ─── Empty other_id validation (R-1 / F-4-1) ───────────────


class TestEmptyOtherAgentId:
    """record_interaction() rejects empty other_id."""

    async def test_record_interaction_rejects_empty(self, memory):
        with pytest.raises(ValueError, match="other_id must not be empty"):
            await memory.record_interaction("", "chat")

    async def test_record_interaction_rejects_whitespace(self, memory):
        with pytest.raises(ValueError, match="other_id must not be empty"):
            await memory.record_interaction("   ", "chat")


# ─── String truncation (R-2 / F-4-3, F-4-4) ────────────────


class TestStringTruncation:
    """outcome is capped at 1024 chars to bound storage and LLM context."""

    async def test_outcome_truncated_at_1024(self, memory):
        long_outcome = "y" * 2000
        await memory.record_interaction("bob", "chat", outcome=long_outcome)
        summary = await memory.get_relationship_summary("bob")
        assert len(summary.recent_interactions[0].outcome) == 1024
        assert summary.recent_interactions[0].outcome.endswith("..."), (
            "truncated outcome should end with '...' indicator"
        )

    async def test_none_outcome_unchanged(self, memory):
        await memory.record_interaction("bob", "chat", outcome=None)
        summary = await memory.get_relationship_summary("bob")
        assert summary.recent_interactions[0].outcome is None


class TestSentimentBoundaryValues:
    """Exact boundary values ±1.0 should pass through unclamped (R-08)."""

    async def test_sentiment_exact_positive_boundary(self, memory):
        await memory.record_interaction("bob", "chat", sentiment=1.0)
        summary = await memory.get_relationship_summary("bob")
        assert summary.recent_interactions[0].sentiment == 1.0

    async def test_sentiment_exact_negative_boundary(self, memory):
        await memory.record_interaction("bob", "chat", sentiment=-1.0)
        summary = await memory.get_relationship_summary("bob")
        assert summary.recent_interactions[0].sentiment == -1.0
