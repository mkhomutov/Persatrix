"""
Tests for RelationshipMemory — per-agent-pair interaction tracking.

All tests use in-memory SQLite (:memory:) for isolation and speed.
"""

import pytest

from agents.memory.relationship import (
    _MAX_RECENT_INTERACTIONS,
    RelationshipMemory,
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


# ─── Interaction recording ──────────────────────────────────


class TestRecordInteraction:
    async def test_basic_record(self, memory):
        iid = await memory.record_interaction(
            "bob", "task_delegation", outcome="success", sentiment=0.8,
        )
        assert iid  # non-empty UUID

    async def test_increments_interaction_count(self, memory):
        await memory.record_interaction("bob", "chat")
        await memory.record_interaction("bob", "review")
        summary = await memory.get_relationship_summary("bob")
        assert summary.interaction_count == 2

    async def test_creates_relationship_if_missing(self, memory):
        """First interaction creates the relationship row."""
        await memory.record_interaction("bob", "chat")
        rels = await memory.get_all_relationships()
        assert [r.other_participant_id for r in rels] == ["bob"]

    async def test_records_with_defaults(self, memory):
        await memory.record_interaction("bob", "chat")
        summary = await memory.get_relationship_summary("bob")
        assert len(summary.recent_interactions) == 1
        assert summary.recent_interactions[0].outcome is None
        assert summary.recent_interactions[0].sentiment == 0.0

    async def test_updates_last_interaction_at(self, memory):
        await memory.record_interaction("bob", "chat")
        summary = await memory.get_relationship_summary("bob")
        assert summary.last_interaction_at is not None

    async def test_sentiment_clamped_to_bounds(self, memory):
        """Sentiment values outside [-1.0, 1.0] are clamped."""
        await memory.record_interaction("bob", "chat", sentiment=5.0)
        summary = await memory.get_relationship_summary("bob")
        assert summary.recent_interactions[0].sentiment == 1.0

        await memory.record_interaction("bob", "chat", sentiment=-9.9)
        # Newest first — index 0 is the -9.9 → -1.0 entry.
        summary = await memory.get_relationship_summary("bob")
        assert summary.recent_interactions[0].sentiment == -1.0

    async def test_sentiment_rejects_nan_inf(self, memory):
        """NaN and Inf are rejected to prevent corrupt aggregation."""
        with pytest.raises(ValueError, match="finite"):
            await memory.record_interaction("bob", "chat", sentiment=float("nan"))
        with pytest.raises(ValueError, match="finite"):
            await memory.record_interaction("bob", "chat", sentiment=float("inf"))
        with pytest.raises(ValueError, match="finite"):
            await memory.record_interaction("bob", "chat", sentiment=float("-inf"))

    async def test_empty_interaction_type_rejected(self, memory):
        """Empty or whitespace-only interaction_type is rejected (F-10)."""
        with pytest.raises(ValueError, match="interaction_type"):
            await memory.record_interaction("bob", "")
        with pytest.raises(ValueError, match="interaction_type"):
            await memory.record_interaction("bob", "   ")


# ─── Relationship summary ───────────────────────────────────


class TestGetRelationshipSummary:
    async def test_unknown_agent_returns_defaults(self, memory):
        summary = await memory.get_relationship_summary("unknown")
        assert summary.other_participant_id == "unknown"
        assert summary.other_participant_type == "agent"
        assert summary.interaction_count == 0
        assert summary.last_interaction_at is None
        assert summary.recent_interactions == []

    async def test_includes_interactions(self, memory):
        await memory.record_interaction("bob", "code_review", outcome="approved")
        summary = await memory.get_relationship_summary("bob")
        assert summary.interaction_count == 1
        assert len(summary.recent_interactions) == 1
        assert summary.recent_interactions[0].interaction_type == "code_review"

    async def test_recent_interactions_ordered_newest_first(self, memory):
        await memory.record_interaction("bob", "first")
        await memory.record_interaction("bob", "second")
        await memory.record_interaction("bob", "third")
        summary = await memory.get_relationship_summary("bob")
        types = [i.interaction_type for i in summary.recent_interactions]
        assert types == ["third", "second", "first"]

    async def test_recent_interactions_equal_created_at_deterministic(
        self, memory, monkeypatch,
    ):
        """Interactions sharing a ``created_at`` recall in a stable, defined
        order — the ``rowid`` (insertion-order) tiebreak on ``created_at DESC``
        (issue #740; follows #739).

        The eval driver's FrozenClock can stamp several interactions in one
        instant, and ``interactions.id`` is a random uuid4 — so without the
        tiebreak SQLite's order among equal ``created_at`` is implementation-
        defined. Because the recall is ``LIMIT``-ed, a tie at the cutoff would
        also change *which* interactions surface, not just their order, making a
        recorded RFC 0044 golden non-portable. The clock is frozen here so both
        rows share ``created_at``; distinct-timestamp order is covered above."""
        import agents.memory.relationship_mutations as rm
        monkeypatch.setattr(rm, "agent_now", lambda: 1000.0)

        first = await memory.record_interaction("bob", "first")
        second = await memory.record_interaction("bob", "second")  # same instant

        summary = await memory.get_relationship_summary("bob")
        ids = [i.id for i in summary.recent_interactions]
        assert ids == [second, first], (
            "equal-created_at interactions must recall most-recently-inserted "
            "first (rowid DESC tiebreak), not SQLite's implementation-defined order"
        )
        # Stable across repeated calls — the property a golden's hash needs.
        again = await memory.get_relationship_summary("bob")
        assert [i.id for i in again.recent_interactions] == ids

    async def test_limits_to_max_recent_interactions(self, memory):
        """Only the most recent _MAX_RECENT_INTERACTIONS are returned."""
        total = _MAX_RECENT_INTERACTIONS + 5
        for i in range(total):
            await memory.record_interaction("bob", f"chat-{i}")
        summary = await memory.get_relationship_summary("bob")
        assert len(summary.recent_interactions) == _MAX_RECENT_INTERACTIONS
        # Newest first: last recorded interaction is first in the list.
        assert summary.recent_interactions[0].interaction_type == f"chat-{total - 1}"
        assert (
            summary.recent_interactions[-1].interaction_type
            == f"chat-{total - _MAX_RECENT_INTERACTIONS}"
        )

    async def test_identity_only_relationship_has_null_last_interaction(self, memory):
        """upsert_identity() alone should NOT set last_interaction_at."""
        await memory.upsert_identity("bob", {"name": "Bob"})
        summary = await memory.get_relationship_summary("bob")
        assert summary.last_interaction_at is None

    async def test_identity_preserved_after_interaction(self, memory):
        """record_interaction() UPSERT preserves identity set by upsert_identity()."""
        await memory.upsert_identity("bob", {"name": "Bob"})
        await memory.record_interaction("bob", "code_review")
        summary = await memory.get_relationship_summary("bob")
        assert summary.interaction_count == 1
        assert await memory.get_identity("bob") == {"name": "Bob"}


class TestGetAllRelationships:
    async def test_empty_when_no_relationships(self, memory):
        rels = await memory.get_all_relationships()
        assert rels == []

    async def test_returns_all_relationships(self, memory):
        await memory.record_interaction("bob", "chat")
        await memory.upsert_identity("alice", {"name": "Alice"})
        rels = await memory.get_all_relationships()
        assert len(rels) == 2
        # Ordered by the peer's id
        assert rels[0].other_participant_id == "alice"
        assert rels[1].other_participant_id == "bob"

    async def test_recent_interactions_not_populated(self, memory):
        """get_all_relationships() does not populate recent_interactions."""
        await memory.record_interaction("bob", "chat")
        rels = await memory.get_all_relationships()
        assert rels[0].recent_interactions == []

    async def test_ordered_deterministically(self, memory):
        """Relationships recall in a stable, defined order —
        ``other_participant_id, other_participant_type`` (issue #740; follows
        #739).

        Contract guard, not a currently-failing discriminator: today's SQLite
        planner satisfies this query via the ``relationships`` PK index (keyed
        by the participant tuple), so rows *already* fall in
        ``other_participant_id`` order — but that is incidental to the current
        plan. A future index, a planner change, or a different engine version
        could reorder them, and a caller that lists relationships would then
        see another order on another machine. This pins the order itself; a
        test cannot tell today whether the ``ORDER BY`` or the index gives
        it. Written out of id order (``zoe`` before
        ``amy``) so the assertion tracks the value-based order, not the
        insertion sequence. ``test_trust_score_retired.py`` holds that a score
        left in the column no longer comes first."""
        await memory.record_interaction("zoe", "chat")
        await memory.record_interaction("amy", "chat")
        rels = await memory.get_all_relationships()
        assert [r.other_participant_id for r in rels] == ["amy", "zoe"], (
            "relationships must order by other_participant_id "
            "(value-based), not an engine/plan-dependent order"
        )
        # Stable across repeated calls — the property a golden's hash needs.
        again = await memory.get_all_relationships()
        assert [r.other_participant_id for r in again] == ["amy", "zoe"]


# ─── Agent isolation ─────────────────────────────────────────


class TestAgentIsolation:
    async def test_interactions_are_agent_scoped(self, memory_pair):
        mem_a, mem_b = memory_pair
        await mem_a.record_interaction("target", "chat")
        await mem_a.record_interaction("target", "review")
        await mem_b.record_interaction("target", "planning")

        summary_a = await mem_a.get_relationship_summary("target")
        summary_b = await mem_b.get_relationship_summary("target")
        assert summary_a.interaction_count == 2
        assert summary_b.interaction_count == 1

    async def test_all_relationships_agent_scoped(self, memory_pair):
        mem_a, mem_b = memory_pair
        await mem_a.record_interaction("bob", "chat")
        await mem_b.record_interaction("charlie", "chat")

        rels_a = await mem_a.get_all_relationships()
        rels_b = await mem_b.get_all_relationships()
        assert len(rels_a) == 1
        assert rels_a[0].other_participant_id == "bob"
        assert len(rels_b) == 1
        assert rels_b[0].other_participant_id == "charlie"


# ─── Concurrent record_interaction (F-4-2) ─────────────────


class TestConcurrentRecordInteraction:
    async def test_concurrent_record_interactions_both_counted(self, memory: RelationshipMemory):
        """Two concurrent record_interaction() calls should both be counted."""
        import asyncio

        await asyncio.gather(
            memory.record_interaction("bob", "chat", outcome="good"),
            memory.record_interaction("bob", "review", outcome="great"),
        )
        summary = await memory.get_relationship_summary("bob")
        assert summary.interaction_count == 2
