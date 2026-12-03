"""ISSUE-0291 — the trust score is retired, and the runtime runs without it.

A persona's relationship memory kept a trust score for each peer and a
note on the last change of it.  The score was set once from the agent's
configuration and nothing in a deployment changed it afterwards, so it
was retired (ruling (af) of the sequencing Amendment 2026-12-04).

The runtime went first and the store migration that drops the two columns
goes last.  These tests hold what lets that migration land:

* nothing in the runtime reads or writes ``relationships.trust_score`` or
  ``relationships.notes``, so every relationship call works on a store
  that has neither column;
* the configuration's ``relationships`` block seeds nothing;
* the functions that moved, decayed, read and seeded the score are gone,
  with the score's field and the note's field on the summary.
"""

from __future__ import annotations

import copy
import dataclasses
import importlib.util
import inspect
from pathlib import Path

import pytest

from agents.memory import relationship_mutations, relationship_queries
from agents.memory.relationship import RelationshipMemory
from agents.memory.relationship_types import RelationshipSummary
from agents.memory.store import MemoryStore
from agents.persona import PersonaAgent, create_persona_agent

from ._persona_test_helpers import _PERSONA_CONFIG, _make_client

_REPO_ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
async def memory():
    mem = RelationshipMemory(agent_id="ember-owl", db_path=":memory:")
    await mem.initialize()
    yield mem
    await mem.close()


class TestNothingKeepsTheScore:
    """The functions and fields went with the score."""

    @pytest.mark.parametrize("name", ["get_trust", "update_trust", "apply_decay"])
    def test_relationship_memory_has_no_trust_method(self, name: str) -> None:
        assert not hasattr(RelationshipMemory, name)

    @pytest.mark.parametrize(
        ("module", "name"),
        [
            (relationship_mutations, "update_trust"),
            (relationship_mutations, "seed_trust"),
            (relationship_queries, "get_trust"),
        ],
    )
    def test_the_helper_modules_have_no_trust_function(
        self, module: object, name: str,
    ) -> None:
        assert not hasattr(module, name)
        assert name not in module.__all__  # type: ignore[attr-defined]

    def test_the_decay_module_is_gone(self) -> None:
        assert importlib.util.find_spec("agents.memory.relationship_decay") is None

    def test_the_summary_has_no_score_and_no_note(self) -> None:
        fields = {f.name for f in dataclasses.fields(RelationshipSummary)}
        assert not fields & {"trust_score", "notes"}

    def test_the_store_has_no_inbound_trust_query(self) -> None:
        # The stub stood for RFC 0029's ``bonds_inbound`` projection, which
        # was designed around the score.
        assert not hasattr(MemoryStore, "query_inbound_trust")

    def test_no_runtime_module_names_the_score_column(self) -> None:
        """The migrations describe stores of their time and keep the name;
        everything else under ``agents/`` and ``evaluators/`` has dropped it,
        which is what lets the last PR drop the column."""
        named: list[str] = []
        for tree in ("agents", "evaluators"):
            for path in sorted((_REPO_ROOT / tree).rglob("*.py")):
                rel = path.relative_to(_REPO_ROOT).as_posix()
                if rel.startswith(("agents/tests/", "agents/memory/_migration")):
                    continue
                if "trust_score" in path.read_text(encoding="utf-8"):
                    named.append(rel)
        assert named == []


class TestRunsOnAStoreWithoutTheColumns:
    """Every relationship call works once the two columns are dropped."""

    @pytest.fixture
    async def migrated(self, memory: RelationshipMemory):
        db = memory._ensure_db()
        await db.execute("ALTER TABLE relationships DROP COLUMN trust_score")
        await db.execute("ALTER TABLE relationships DROP COLUMN notes")
        await db.commit()
        return memory

    async def test_an_interaction_is_recorded_and_read_back(
        self, migrated: RelationshipMemory,
    ) -> None:
        await migrated.record_interaction("iron-fox", "conversation", outcome="first")
        await migrated.record_interaction("iron-fox", "conversation", outcome="second")
        summary = await migrated.get_relationship_summary("iron-fox")
        assert summary.interaction_count == 2
        assert {i.outcome for i in summary.recent_interactions} == {"first", "second"}
        assert summary.last_interaction_at is not None

    async def test_identity_is_written_and_read_back(
        self, migrated: RelationshipMemory,
    ) -> None:
        await migrated.upsert_identity("sam", {"name": "Sam"}, other_participant_type="user")
        await migrated.upsert_identity("sam", {"role": "pilot"}, other_participant_type="user")
        identity = await migrated.get_identity("sam", other_participant_type="user")
        assert identity == {"name": "Sam", "role": "pilot"}

    async def test_a_stranger_reads_as_an_empty_summary(
        self, migrated: RelationshipMemory,
    ) -> None:
        summary = await migrated.get_relationship_summary("nobody")
        assert summary.interaction_count == 0
        assert summary.last_interaction_at is None
        assert summary.recent_interactions == []

    async def test_the_list_read_works(self, migrated: RelationshipMemory) -> None:
        await migrated.record_interaction("iron-fox", "conversation")
        await migrated.upsert_identity("sam", {"name": "Sam"}, other_participant_type="user")
        rels = await migrated.get_all_relationships()
        assert [(r.other_participant_id, r.interaction_count) for r in rels] == [
            ("iron-fox", 1), ("sam", 0),
        ]


class TestTheListReadIsOrderedByPeer:
    """The list was ordered by the score.  It is ordered by the peer now:
    its id, then its participant type, which is unique for one agent."""

    async def test_rows_come_back_by_peer_id_then_type(
        self, memory: RelationshipMemory,
    ) -> None:
        for peer, kind in (("zed", "agent"), ("amy", "user"), ("amy", "agent")):
            await memory.record_interaction(
                peer, "conversation", other_participant_type=kind,
            )
        # A score left in an older store's column no longer moves a row up.
        # The column is still there until the last PR of the retirement
        # drops it; this line goes with it.
        db = memory._ensure_db()
        await db.execute(
            "UPDATE relationships SET trust_score = 0.9 "
            "WHERE other_participant_id = 'zed'",
        )
        await db.commit()
        rels = await memory.get_all_relationships()
        assert [(r.other_participant_id, r.other_participant_type) for r in rels] == [
            ("amy", "agent"), ("amy", "user"), ("zed", "agent"),
        ]


class TestTheConfigurationSeedsNothing:
    """The ``relationships`` block of an agent's configuration is not read."""

    def test_initialize_takes_no_seed(self) -> None:
        assert list(inspect.signature(RelationshipMemory.initialize).parameters) == ["self"]

    def test_the_persona_has_no_relationships_property(self) -> None:
        assert not hasattr(PersonaAgent, "relationships")

    async def test_a_configured_peer_gets_no_row_at_start(self) -> None:
        config = copy.deepcopy(_PERSONA_CONFIG)
        config["relationships"] = [
            {"agent_id": "iron-fox", "type": "reports_to_me", "trust_level": 0.9},
        ]
        agent = create_persona_agent(
            agent_id="ember-owl", config=config, llm_client=_make_client(),
        )
        await agent.initialize_memory()
        try:
            assert await agent.memory.relationship.get_all_relationships(sessions="*") == []
        finally:
            await agent.close_memory()
