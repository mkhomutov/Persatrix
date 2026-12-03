"""ISSUE-0165 — a persona reads its relationship with a peer the same way
in every session.

A persona keeps one relationship row per peer, which holds the peer's
identity.  The row's primary key has no session in it, because a
relationship follows the peer across channels (Decision 3 in
``docs/memory-scope-axes.md``).  The row still records the session it was
first written in, and until this fix every read but identity's filtered
on that tag.  So a peer whose row was first written in one session read
as a stranger in every other one, together with that session's own
conversations with the peer.

The fix drops the session filter from the row read only.  The history
drawn from the ``interactions`` table (count, recent interactions, first
and last seen) stays per-session, as ISSUE-0080 set it.  The epoch and
principal filters stay strict.

The reported case was a trust score seeded from the ``relationships:``
config under the boot session.  The score and its seed were retired
(ISSUE-0291), so a row first written under the boot session stands in
for it here.
"""

from __future__ import annotations

import copy
import time

import pytest

from agents.epoch_id import epoch_scope
from agents.memory.interactions import Interaction, Turn
from agents.memory.relationship import RelationshipMemory
from agents.persona import create_persona_agent
from agents.persona_runtime.record_close import record_closed_interaction
from agents.persona_types import AgentEvent, EventType
from agents.principal_id import principal_scope
from agents.session_id import SESSION_ID_ENV_VAR, session_scope

from ._persona_test_helpers import _PERSONA_CONFIG, _make_client

#: Channel sessions, shaped like the UUIDv7 ids the orchestrator mints
#: per (agent, channel).
CHANNEL_SESSION = "0199a000-0000-7000-8000-000000000001"
OTHER_SESSION = "0199a000-0000-7000-8000-000000000002"

#: The session the persona boots under when ``PERSATRIX_SESSION_ID`` is set.
BOOT_SESSION = "run-boot"


@pytest.fixture
async def met_at_boot(monkeypatch: pytest.MonkeyPatch):
    """ember-owl's relationship tier, booted with ``PERSATRIX_SESSION_ID``
    set, with one row first written under that boot session."""
    monkeypatch.setenv(SESSION_ID_ENV_VAR, BOOT_SESSION)
    mem = RelationshipMemory(agent_id="ember-owl", db_path=":memory:")
    await mem.initialize()
    await mem.record_interaction(
        "iron-fox", "conversation", outcome="met at boot", session_id=BOOT_SESSION,
    )
    await mem.upsert_identity("iron-fox", {"name": "Iron Fox"})
    yield mem
    await mem.close()


@pytest.fixture
async def rel():
    mem = RelationshipMemory(agent_id="ember-owl", db_path=":memory:")
    await mem.initialize()
    yield mem
    await mem.close()


class TestPeerMetAtBootInEveryChannel:
    """A row tagged with the boot session, read inside a channel."""

    async def test_the_row_reads_the_same_inside_a_channel(
        self, met_at_boot: RelationshipMemory,
    ) -> None:
        assert await met_at_boot.get_identity("iron-fox") == {"name": "Iron Fox"}
        with session_scope(CHANNEL_SESSION):
            assert await met_at_boot.get_identity("iron-fox") == {"name": "Iron Fox"}

    async def test_the_channels_own_interactions_are_counted(
        self, met_at_boot: RelationshipMemory,
    ) -> None:
        await met_at_boot.record_interaction(
            "iron-fox", "conversation", outcome="planned the release",
            session_id=CHANNEL_SESSION,
        )
        with session_scope(CHANNEL_SESSION):
            summary = await met_at_boot.get_relationship_summary("iron-fox")
        assert summary.interaction_count == 1
        assert [i.outcome for i in summary.recent_interactions] == [
            "planned the release",
        ]
        assert summary.last_interaction_at is not None

    async def test_the_list_read_shows_the_row_inside_a_channel(
        self, met_at_boot: RelationshipMemory,
    ) -> None:
        with session_scope(CHANNEL_SESSION):
            rels = await met_at_boot.get_all_relationships()
        assert [r.other_participant_id for r in rels] == ["iron-fox"]
        assert rels[0].interaction_count == 0


class TestPeerFirstMetInAnotherSession:
    """The wider case: the row was first written in another session."""

    async def test_a_later_session_sees_its_own_history_only(
        self, rel: RelationshipMemory,
    ) -> None:
        for session, outcome in (
            (CHANNEL_SESSION, "met at the lake"),
            (OTHER_SESSION, "talked about the ferry"),
            (OTHER_SESSION, "talked about the pier"),
        ):
            await rel.record_interaction(
                "user-alice", "conversation", outcome=outcome,
                other_participant_type="user", session_id=session,
            )
        with session_scope(OTHER_SESSION):
            later = await rel.get_relationship_summary(
                "user-alice", other_participant_type="user",
            )
        with session_scope(CHANNEL_SESSION):
            first = await rel.get_relationship_summary(
                "user-alice", other_participant_type="user",
            )
        assert later.interaction_count == 2
        assert {i.outcome for i in later.recent_interactions} == {
            "talked about the ferry", "talked about the pier",
        }
        assert first.interaction_count == 1
        assert [i.outcome for i in first.recent_interactions] == ["met at the lake"]

    async def test_identity_is_one_value_for_the_pair(
        self, rel: RelationshipMemory,
    ) -> None:
        await rel.record_interaction("peer-b", "conversation", session_id=CHANNEL_SESSION)
        await rel.upsert_identity("peer-b", {"name": "Bea"})
        for session in (CHANNEL_SESSION, OTHER_SESSION, "legacy"):
            with session_scope(session):
                assert await rel.get_identity("peer-b") == {"name": "Bea"}


class TestRowStaysInsideItsEpochAndTenant:
    """Only the session axis came off the row read.

    The row is tagged with a boot session here, not ``legacy``, so the
    reads inside ``session_scope`` really are foreign-session reads: they
    find the row (that is ISSUE-0165) while a foreign epoch or tenant
    still finds nothing.

    Each read that the prompt path uses is checked,
    ``get_relationship_summary`` and ``get_identity``: since ISSUE-0165
    the epoch and principal predicates are all that bind them.
    """

    @staticmethod
    async def _meet(mem: RelationshipMemory) -> None:
        await mem.initialize()
        await mem.record_interaction(
            "iron-fox", "conversation", session_id=BOOT_SESSION,
        )
        await mem.upsert_identity("iron-fox", {"name": "Iron Fox"})

    async def test_another_epoch_reads_a_stranger(self) -> None:
        mem = RelationshipMemory(agent_id="ember-owl", db_path=":memory:")
        try:
            with epoch_scope("run-1"):
                await self._meet(mem)
            with epoch_scope("run-2"), session_scope(CHANNEL_SESSION):
                foreign = await mem.get_relationship_summary("iron-fox", sessions="*")
                assert foreign.interaction_count == 0
                assert await mem.get_identity("iron-fox") is None
                assert (await mem.get_all_relationships()) == []
            with epoch_scope("run-1"), session_scope(CHANNEL_SESSION):
                own = await mem.get_relationship_summary("iron-fox", sessions="*")
                assert own.interaction_count == 1
                assert await mem.get_identity("iron-fox") == {"name": "Iron Fox"}
        finally:
            await mem.close()

    async def test_another_principal_reads_a_stranger(self) -> None:
        mem = RelationshipMemory(agent_id="ember-owl", db_path=":memory:")
        try:
            with principal_scope("tenant-a"):
                await self._meet(mem)
            with principal_scope("tenant-b"), session_scope(CHANNEL_SESSION):
                foreign = await mem.get_relationship_summary("iron-fox", sessions="*")
                assert foreign.interaction_count == 0
                # tenant-a's identity must not cross the tenant wall.
                assert await mem.get_identity("iron-fox") is None
                assert (await mem.get_all_relationships()) == []
            with principal_scope("tenant-a"), session_scope(CHANNEL_SESSION):
                own = await mem.get_relationship_summary("iron-fox", sessions="*")
                assert own.interaction_count == 1
                assert await mem.get_identity("iron-fox") == {"name": "Iron Fox"}
        finally:
            await mem.close()


class TestPeerReachesThePrompt:
    """End to end through the persona: boot with the variable set, meet a
    peer under the boot session, close a DM with it in its channel, then
    take the next turn.

    The row is first written under the boot session, as the seed wrote it,
    so the DM's turn has to read a row another session created (ISSUE-0165).
    The peer is also one the configuration's ``relationships`` block names
    with a ``trust_level``.  This was the one case in which a prompt showed
    a ``Trust:`` line; the block is no longer read (ISSUE-0291), so the
    section shows the DM's interaction and no score.
    """

    async def test_relationship_section_renders_in_the_dm(
        self, monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setenv(SESSION_ID_ENV_VAR, BOOT_SESSION)
        config = copy.deepcopy(_PERSONA_CONFIG)
        config["relationships"] = [
            {"agent_id": "iron-fox", "type": "reports_to_me", "trust_level": 0.9},
        ]
        agent = create_persona_agent(
            agent_id="ember-owl", config=config, llm_client=_make_client(),
        )
        await agent.initialize_memory()
        try:
            await agent._relationship_memory.record_interaction(
                "iron-fox", "conversation", session_id=BOOT_SESSION,
            )
            now = time.time()
            # What the close path hands over: the interaction keeps the
            # session it was opened under, the DM channel's.
            closed = Interaction(
                interaction_id="ix-1", scope="dm:ember-owl:iron-fox",
                started_at=now, closed_at=now, session_id=CHANNEL_SESSION,
                turns=[Turn(at=now, payload={"participant_type": "agent"})],
            )
            await record_closed_interaction(
                agent.memory, "ember-owl", closed, "planned the release",
                False, session_id=CHANNEL_SESSION,
            )
            with session_scope(CHANNEL_SESSION):
                await agent._inject_memory_context(AgentEvent(
                    event_type=EventType.CHANNEL_MESSAGE,
                    payload={"content": "morning"},
                    sender_id="iron-fox",
                    metadata={"sender_participant_type": "agent"},
                ))
            section = agent._working_memory.get_section("relationship_context")
            assert section is not None, "the peer read as a stranger"
            assert "Relationship with iron-fox" in section.content
            assert "Interactions: 1" in section.content
            assert "Trust:" not in section.content
        finally:
            await agent.close_memory()
