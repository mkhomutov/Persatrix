"""ISSUE-0081 PR 3 — cross-principal (tenant) isolation across tiers.

The tenant analogue of the session-scope suites.  Each test drives the
active principal with :func:`agents.principal_id.principal_scope` on a
**single shared tier instance** — the real ISSUE-0081 scenario where one
persona process fields two tenants' conversations through the same
long-lived tier object.

Every read uses ``sessions="*"`` to neutralise the *session* axis so the
*principal* axis is the only discriminator under test — proving the two
scopes are independent and that principal isolation holds even on an
all-sessions read, like the live facts recall's.

The load-bearing property (vs. the session axis): **strict equality, no
carve-out**.  A row owned by one principal is invisible to every other,
including across the default-principal ``local`` boundary — there is no
``legacy``-style always-visible tenant.
"""

from __future__ import annotations

import os
import tempfile

import pytest

from agents.memory import relationship_mutations
from agents.memory.episodic import EpisodicMemory
from agents.memory.facts import FactStore
from agents.memory.relationship import RelationshipMemory
from agents.principal_id import DEFAULT_PRINCIPAL_ID, principal_scope

# ─── Episodic ───────────────────────────────────────────────


class TestEpisodicPrincipalIsolation:
    @pytest.fixture
    async def mem(self):
        mem = EpisodicMemory(agent_id="a", db_path=":memory:")
        await mem.initialize()
        yield mem
        await mem.close()

    async def test_write_a_invisible_to_b(self, mem: EpisodicMemory) -> None:
        with principal_scope("tenant-a"):
            await mem.store_episode("alpha secret", {}, session_id="legacy")
        with principal_scope("tenant-b"):
            got = await mem.recall("", sessions="*")
        assert got == []

    async def test_write_a_visible_to_a(self, mem: EpisodicMemory) -> None:
        with principal_scope("tenant-a"):
            await mem.store_episode("alpha secret", {}, session_id="legacy")
            got = await mem.recall("", sessions="*")
        assert len(got) == 1

    async def test_default_principal_not_bridged_to_named(
        self, mem: EpisodicMemory,
    ) -> None:
        """No carve-out: a ``local`` (default) row is NOT visible to a
        named tenant, and a named row is not visible to ``local``.
        """
        # Written with no scope active → DEFAULT_PRINCIPAL_ID ('local').
        await mem.store_episode("local row", {}, session_id="legacy")
        with principal_scope("tenant-a"):
            assert await mem.recall("", sessions="*") == []
        # And the named-tenant row is invisible to the default principal.
        with principal_scope("tenant-a"):
            await mem.store_episode("tenant row", {}, session_id="legacy")
        got = await mem.recall("", sessions="*")  # local principal
        assert len(got) == 1
        assert got[0].summary == "local row"


# ─── Notes ──────────────────────────────────────────────────


class TestNotesPrincipalIsolation:
    @pytest.fixture
    async def mem(self):
        mem = EpisodicMemory(agent_id="a", db_path=":memory:")
        await mem.initialize()
        yield mem
        await mem.close()

    async def test_recall_isolated(self, mem: EpisodicMemory) -> None:
        store = mem._ensure_note_store()
        with principal_scope("tenant-a"):
            await store.store_note("t", "alpha note", session_id="legacy")
        with principal_scope("tenant-b"):
            assert await store.recall_notes("", sessions="*") == []
        with principal_scope("tenant-a"):
            assert len(await store.recall_notes("", sessions="*")) == 1

    async def test_mutation_cross_principal_denied(
        self, mem: EpisodicMemory,
    ) -> None:
        store = mem._ensure_note_store()
        with principal_scope("tenant-a"):
            note_id = await store.store_note(
                "t", "alpha note", session_id="legacy",
            )
        with principal_scope("tenant-b"):
            assert await store.update_note(note_id, "tampered") is False
            assert await store.delete_note(note_id) is False
            assert await store.count_notes() == 0
        # The row survives untouched for tenant-a.
        with principal_scope("tenant-a"):
            assert await store.count_notes() == 1
            assert await store.update_note(note_id, "edited") is True


# ─── Facts ──────────────────────────────────────────────────


class TestFactsPrincipalIsolation:
    @pytest.fixture
    async def store(self):
        store = FactStore(agent_id="a", db_path=":memory:")
        await store.initialize()
        yield store
        await store.close()

    async def test_recall_isolated(self, store: FactStore) -> None:
        with principal_scope("tenant-a"):
            await store.store(
                subject="bob", predicate="lives_in", object="NYC",
                source_interaction_id="ix", asserted_at=1000.0,
                session_id="legacy",
            )
        with principal_scope("tenant-b"):
            assert await store.recall(subject="bob", sessions="*") == []
        with principal_scope("tenant-a"):
            got = await store.recall(subject="bob", sessions="*")
        assert [f.object for f in got] == ["NYC"]

    async def test_cross_principal_supersede_does_not_retract(
        self, store: FactStore,
    ) -> None:
        """A newer write by tenant-b on the same (subject, predicate)
        must NOT supersede tenant-a's live fact — the supersession chain
        is principal-scoped.
        """
        with principal_scope("tenant-a"):
            await store.store(
                subject="bob", predicate="lives_in", object="NYC",
                source_interaction_id="ix-a", asserted_at=1000.0,
                session_id="legacy",
            )
        with principal_scope("tenant-b"):
            await store.store(
                subject="bob", predicate="lives_in", object="LA",
                source_interaction_id="ix-b", asserted_at=2000.0,
                session_id="legacy",
            )
        # tenant-a's fact is still live (not marked superseded_by).
        with principal_scope("tenant-a"):
            got = await store.recall(subject="bob", sessions="*")
        assert [f.object for f in got] == ["NYC"]
        # tenant-b sees only its own.
        with principal_scope("tenant-b"):
            got_b = await store.recall(subject="bob", sessions="*")
        assert [f.object for f in got_b] == ["LA"]

    async def test_manual_supersede_cross_principal_denied(
        self, store: FactStore,
    ) -> None:
        """``FactStore.supersede`` is principal-scoped, symmetric with the
        automatic supersession chain: a tenant-b caller cannot retract a
        tenant-a fact by id, even though both rows share the agent
        (ISSUE-0081 PR 3 review follow-up).
        """
        with principal_scope("tenant-a"):
            fact_a = await store.store(
                subject="bob", predicate="lives_in", object="NYC",
                source_interaction_id="ix-a", asserted_at=1000.0,
                session_id="legacy",
            )
        with principal_scope("tenant-b"):
            fact_b = await store.store(
                subject="carol", predicate="lives_in", object="LA",
                source_interaction_id="ix-b", asserted_at=2000.0,
                session_id="legacy",
            )
            # tenant-b attempts to retract tenant-a's fact by id → no-op.
            retracted = await store.supersede(fact_a, fact_b)
        assert retracted is False
        # tenant-a's fact is still live (untouched by the foreign retract).
        with principal_scope("tenant-a"):
            got = await store.recall(subject="bob", sessions="*")
        assert [f.object for f in got] == ["NYC"]


# ─── Relationship ───────────────────────────────────────────


class TestRelationshipPrincipalIsolation:
    @pytest.fixture
    async def rel(self):
        rel = RelationshipMemory(agent_id="a", db_path=":memory:")
        await rel.initialize()
        yield rel
        await rel.close()

    async def test_summary_isolated(
        self, rel: RelationshipMemory,
    ) -> None:
        with principal_scope("tenant-a"):
            await rel.record_interaction(
                "peer", "chat", outcome="ok", sentiment=0.5,
                session_id="legacy",
            )

        # tenant-b sees an empty summary.
        with principal_scope("tenant-b"):
            summary_b = await rel.get_relationship_summary(
                "peer", sessions="*",
            )
            assert summary_b.interaction_count == 0
            assert summary_b.recent_interactions == []
            assert await rel.get_all_relationships(sessions="*") == []

        # tenant-a still sees its interaction history.
        with principal_scope("tenant-a"):
            summary_a = await rel.get_relationship_summary(
                "peer", sessions="*",
            )
            assert summary_a.interaction_count == 1
            assert len(summary_a.recent_interactions) == 1

    async def test_identity_first_touch_tags_active_principal(
        self, rel: RelationshipMemory,
    ) -> None:
        """``upsert_identity`` as the *first* touch (no prior
        ``record_interaction``) must tag the new ``relationships`` row with
        the active principal, not the column default ``local``.

        The regression was first seen on the trust score's writer (ISSUE-0081
        PR 3 review H1), which went with the score (ISSUE-0291): the write
        path read its value back as nothing, and the value leaked to the
        default principal.  The identity write is the first-touch writer left.
        """
        with principal_scope("tenant-a"):
            await rel.upsert_identity("peer", {"name": "Pat"})
            # tenant-a reads back the value it just wrote.
            assert await rel.get_identity("peer") == {"name": "Pat"}
        # The default ``local`` principal must NOT see tenant-a's row.
        assert await rel.get_identity("peer") is None
        assert await rel.get_all_relationships(sessions="*") == []

    async def test_record_interaction_two_writers_isolated(
        self, rel: RelationshipMemory, monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Two tenants recording interactions with the *same* participant
        tuple must not share the aggregate ``relationships`` row.

        Regression for ISSUE-0081 PR 3 review H2: the 4-tuple primary key
        let tenant-b's ``ON CONFLICT DO UPDATE`` mutate tenant-a's
        row (and tenant-b could never read its own write back).
        """
        # ``record_interaction`` stamps each row with ``agent_now()``.  A
        # fixed time for each writer makes the first and the last
        # interaction a summary reports exact: tenant-a's is at 100, tenant-b's
        # two are at 200.
        now = [100.0]
        monkeypatch.setattr(relationship_mutations, "agent_now", lambda: now[0])
        with principal_scope("tenant-a"):
            await rel.record_interaction(
                "peer", "chat", outcome="ok", sentiment=0.5, session_id="legacy",
            )
            await rel.upsert_identity("peer", {"name": "Pat"})
        now[0] = 200.0
        with principal_scope("tenant-b"):
            for _ in range(2):
                await rel.record_interaction(
                    "peer", "chat", outcome="bad", sentiment=-0.5,
                    session_id="legacy",
                )
            await rel.upsert_identity("peer", {"name": "Quinn"})
            # tenant-b sees its own (independent) row.
            (b_row,) = await rel.get_all_relationships(sessions="*")
            assert b_row.interaction_count == 2
            assert await rel.get_identity("peer") == {"name": "Quinn"}
            # Both have a row for the peer, so the summary's own three
            # history reads (recent, count, first and last seen) are what
            # keep the other's interactions out of it.
            b_summary = await rel.get_relationship_summary("peer", sessions="*")
            assert b_summary.interaction_count == 2
            assert {i.outcome for i in b_summary.recent_interactions} == {"bad"}
            # The third read, first and last seen, is held apart too: with
            # no principal clause on it, tenant-b's first would be tenant-a's 100.
            assert b_summary.first_interaction_at == 200.0
            assert b_summary.last_interaction_at == 200.0
        # tenant-a's row is untouched by tenant-b's writes.
        with principal_scope("tenant-a"):
            (a_row,) = await rel.get_all_relationships(sessions="*")
            assert a_row.interaction_count == 1
            assert await rel.get_identity("peer") == {"name": "Pat"}
            a_summary = await rel.get_relationship_summary("peer", sessions="*")
            assert a_summary.interaction_count == 1
            assert {i.outcome for i in a_summary.recent_interactions} == {"ok"}
            assert a_summary.first_interaction_at == 100.0
            assert a_summary.last_interaction_at == 100.0


# ─── Procedural (facade path) ───────────────────────────────


class TestProceduralPrincipalIsolation:
    async def test_retrieve_isolated(self) -> None:
        from agents.memory.facade import MemoryStore

        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "m.db")
            store = MemoryStore(agent_id="a", db_path=path)
            await store.initialize()
            try:
                with principal_scope("tenant-a"):
                    await store.store_procedure(
                        "do.thing", "step one", confidence=0.9,
                    )
                with principal_scope("tenant-b"):
                    assert await store.retrieve_procedures(
                        sessions="*",
                    ) == []
                with principal_scope("tenant-a"):
                    got = await store.retrieve_procedures(sessions="*")
                    assert len(got) == 1
            finally:
                await store.close()

    async def test_store_same_key_two_principals_isolated(self) -> None:
        """Two tenants storing a procedure under the *same* key must each
        own a distinct row — tenant-b's store must neither mutate tenant-a's
        procedure nor be silently dropped.

        Regression for the ISSUE-0081 PR 3 review finding: ``store_procedure``
        opens with ``refresh_confidence``, whose UPDATE matched on
        ``(agent_id, key)`` only.  A second tenant re-storing the same key
        therefore (a) reset the *first* tenant's ``confidence`` /
        ``last_validated_at`` (cross-tenant write-bleed) and (b) returned
        early via the refresh short-circuit, so its own row was never
        inserted (silent lost write — invisible afterwards because recall is
        principal-filtered).  The refresh predicate is now principal-scoped,
        symmetric with the recall path.
        """
        from agents.memory.facade import MemoryStore

        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "m.db")
            store = MemoryStore(agent_id="a", db_path=path)
            await store.initialize()
            try:
                with principal_scope("tenant-a"):
                    await store.store_procedure(
                        "do.thing", "a-step", confidence=0.9,
                    )
                with principal_scope("tenant-b"):
                    await store.store_procedure(
                        "do.thing", "b-step", confidence=0.4,
                    )
                    got_b = await store.retrieve_procedures(sessions="*")
                # tenant-b's own write persisted (not eaten by the refresh
                # short-circuit) and carries tenant-b's body.
                assert [e.content for e in got_b] == ["b-step"]
                # tenant-a still owns its untouched row.
                with principal_scope("tenant-a"):
                    got_a = await store.retrieve_procedures(sessions="*")
                assert [e.content for e in got_a] == ["a-step"]
            finally:
                await store.close()


# ─── Single-tenant: behaviour unchanged ─────────────────────


class TestSingleTenantUnchanged:
    async def test_no_scope_resolves_local_and_round_trips(self) -> None:
        """With no ``principal_scope`` and env unset, writes + reads both
        resolve to ``local`` so the row round-trips — single-tenant
        deployments are unaffected.
        """
        mem = EpisodicMemory(agent_id="a", db_path=":memory:")
        await mem.initialize()
        try:
            assert mem._active_principal_id == DEFAULT_PRINCIPAL_ID
            await mem.store_episode("plain", {}, session_id="legacy")
            got = await mem.recall("", sessions="*")
            assert len(got) == 1
        finally:
            await mem.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
