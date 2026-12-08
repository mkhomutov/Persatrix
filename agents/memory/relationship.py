"""
Relationship memory — whom an agent has dealt with, when and how often,
and who each person is.

Shares the SQLite database and migration infrastructure with episodic memory.
It kept a trust score for each pair until that was retired (ISSUE-0291).

SQL query helpers live in :mod:`.relationship_queries`;
write/mutation helpers live in :mod:`.relationship_mutations`.
"""

from __future__ import annotations

import asyncio
import logging

import aiosqlite

from ..epoch_id import resolve_epoch_id_silent
from ..principal_id import resolve_principal_id_silent
from ..session_id import resolve_session_id_silent
from ._boundary import warn_external_construction
from ._epoch_filter import resolve_active_epoch
from ._principal_filter import resolve_active_principal
from ._salience import RELATIONSHIP_APPEND_SALIENCE, emit_for_tier
from ._session_filter import _resolve_session_list
from .migrations import _apply_migrations
from .relationship_mutations import (
    record_interaction as _record_interaction,
)
from .relationship_mutations import (
    upsert_identity as _upsert_identity,
)
from .relationship_queries import (
    get_all_relationships as _get_all_relationships,
)
from .relationship_queries import (
    get_identity as _get_identity,
)
from .relationship_queries import (
    get_relationship_summary as _get_relationship_summary,
)
from .relationship_types import (
    _MAX_RECENT_INTERACTIONS,
    Interaction,
    RelationshipSummary,
)

logger = logging.getLogger(__name__)

__all__ = [
    "RelationshipMemory",
    "Interaction",
    "RelationshipSummary",
    "_MAX_RECENT_INTERACTIONS",
]


class RelationshipMemory:
    """Per-participant-pair interaction and identity tracking.

    Stores interaction history and person identity in SQLite, sharing the
    database file with ``EpisodicMemory``. A relationship is scoped to a
    ``(participant_id, participant_type, other_participant_id,
    other_participant_type)`` tuple.

    All methods accept optional ``participant_type`` and
    ``other_participant_type`` keyword arguments (default ``"agent"``).
    Existing callers are unaffected.
    """

    def __init__(self, agent_id: str, db_path: str = "data/memory.db") -> None:
        warn_external_construction("RelationshipMemory")  # RFC 0029 — facade-only tier
        self._agent_id = agent_id
        self._db_path = db_path
        self._db: aiosqlite.Connection | None = None
        # RFC 0031 Phase 2 PR 3 — tier-owned active session (mirrors
        # EpisodicMemory).  The persona-direct read path bypasses the
        # MemoryStore facade, so the tier must resolve its own active
        # session for ``sessions=None`` recall to be correct there too.
        self._active_session_id = resolve_session_id_silent()
        # ISSUE-0081 PR 3 — tenant snapshot; call-time ``principal_scope``
        # wins via ``resolve_active_principal`` on recall + write paths.
        self._active_principal_id = resolve_principal_id_silent()
        # ISSUE-0085 PR 3 — epoch snapshot; call-time ``epoch_scope`` wins
        # via ``resolve_active_epoch`` on recall + write paths.
        self._active_epoch_id = resolve_epoch_id_silent()
        # RFC 0031 amendment (F-7 Option D) — serialises ``upsert_identity``'s
        # read-merge-write critical section.  Single-op writers
        # need no lock — aiosqlite's queue serialises each statement
        # (see ``MemoryStore``) — but identity's JSON union is a genuine
        # multi-statement read-modify-write that the queue does NOT make
        # atomic, so concurrent upserts would otherwise lose updates.
        #
        # Scope: this is a per-instance ``asyncio.Lock``, so it serialises the
        # async tasks of *one* ``RelationshipMemory`` (which share one
        # ``aiosqlite`` connection).  That is the only concurrency the runtime
        # produces today — one instance per agent.  It does NOT serialise two
        # *separate* instances / processes writing the same relationship row
        # (WAL permits concurrent connections and there is no SQLite-level
        # optimistic-retry here); a future multi-instance deployment of the
        # same agent would reopen the lost-update window and need a DB-level
        # guard (e.g. ``json_patch`` in one statement, or a versioned CAS).
        self._identity_write_lock = asyncio.Lock()

    @property
    def agent_id(self) -> str:
        return self._agent_id

    async def initialize(self) -> None:
        """Open the database and run the migrations.

        Nothing is seeded.  The ``relationships`` block of an agent's
        configuration seeded a trust score here until the score was retired
        (ISSUE-0291); a row now appears with the first interaction or the
        first identity write.
        """
        # Guard against double-initialize: close any existing connection
        # to prevent file descriptor and SQLite connection leaks.
        if self._db is not None:
            await self._db.close()

        self._db = await aiosqlite.connect(self._db_path)
        await self._db.execute("PRAGMA journal_mode=WAL")
        try:
            await _apply_migrations(self._db)
        except BaseException:
            # A store whose migrations did not finish is not kept open.
            # The connection would still write, into a store that had
            # just been refused as newer than this build (ISSUE-0292).
            await self.close()
            raise

    async def close(self) -> None:
        """Close the database connection."""
        if self._db is not None:
            await self._db.close()
            self._db = None

    def _ensure_db(self) -> aiosqlite.Connection:
        if self._db is None:
            raise RuntimeError(
                "RelationshipMemory not initialized — call initialize() first"
            )
        return self._db

    # ─── Person identity (cross-room) ───────────────────────

    async def upsert_identity(
        self,
        other_id: str,
        fields: dict[str, object],
        *,
        participant_type: str = "agent",
        other_participant_type: str = "agent",
    ) -> dict[str, object]:
        """Merge person-identity ``fields`` onto the relationship record.

        RFC 0031 amendment (F-7 Option D, ISSUE-0093) — the cross-room
        write for person identity (name / role / stable preferences).
        Non-destructive merge (scalar last-writer-wins; ``prefs`` union);
        creates the row if absent and writes no other column.  Identity
        lives on the relationship row (PK omits ``session_id``), so it is
        cross-room by construction.  Returns the merged identity that was
        persisted.

        The read-merge-write is serialised under ``_identity_write_lock`` so
        concurrent identity writes on the shared connection cannot lose
        updates (the JSON union can't be a single atomic statement).
        """
        async with self._identity_write_lock:
            return await _upsert_identity(
                self._ensure_db(), self._agent_id, other_id, fields,
                participant_type=participant_type,
                other_participant_type=other_participant_type,
                principal_id=resolve_active_principal(self._active_principal_id),
                epoch_id=resolve_active_epoch(self._active_epoch_id),
            )

    async def get_identity(
        self,
        other_id: str,
        *,
        participant_type: str = "agent",
        other_participant_type: str = "agent",
    ) -> dict[str, object] | None:
        """Read the structured person identity off the relationship record.

        RFC 0031 amendment (F-7 Option D, ISSUE-0093) — the cross-room
        read.  Applies principal/epoch strict equality but **no session
        filter** (see :func:`agents.memory.relationship_queries.get_identity`)
        so identity stated in one room surfaces in every room for the same
        ``(principal, epoch)``.  Returns ``None`` when no identity is
        recorded for the pair.
        """
        return await _get_identity(
            self._ensure_db(), self._agent_id, other_id,
            participant_type=participant_type,
            other_participant_type=other_participant_type,
            principal_id=resolve_active_principal(self._active_principal_id),
            epoch_id=resolve_active_epoch(self._active_epoch_id),
        )

    # ─── Interaction recording ──────────────────────────────

    async def record_interaction(
        self,
        other_id: str,
        interaction_type: str,
        outcome: str | None = None,
        sentiment: float = 0.0,
        *,
        participant_type: str = "agent",
        other_participant_type: str = "agent",
        session_id: str = "legacy",
    ) -> str:
        """Record an interaction with another participant.

        Inserts into the ``interactions`` table and increments the
        ``interaction_count`` on the relationship. Creates the
        relationship row if it doesn't exist.

        ``session_id`` (RFC 0031 Phase 1; default ``"legacy"``) tags the
        relationship row on first-seen INSERT.  See
        :func:`agents.memory.relationship_mutations.record_interaction`
        for the per-row tagging contract.

        Returns the generated interaction ID.
        """
        interaction_id = await _record_interaction(
            self._ensure_db(), self._agent_id, other_id, interaction_type,
            outcome, sentiment,
            participant_type=participant_type,
            other_participant_type=other_participant_type,
            session_id=session_id,
            principal_id=resolve_active_principal(self._active_principal_id),
            epoch_id=resolve_active_epoch(self._active_epoch_id),
        )
        emit_for_tier(
            agent_id=self._agent_id,
            tier="relationship",
            salience=RELATIONSHIP_APPEND_SALIENCE,
        )
        return interaction_id

    # ─── Queries ────────────────────────────────────────────

    async def get_relationship_summary(
        self,
        other_id: str,
        *,
        participant_type: str = "agent",
        other_participant_type: str = "agent",
        sessions: list[str] | str | None = None,
    ) -> RelationshipSummary:
        """Get full relationship context for injection into LLM prompt.

        ``sessions`` (RFC 0031 Phase 2) scopes the interaction history,
        which is all the summary holds — the count, recent interactions
        and first / last seen — with the four-mode contract
        of :func:`agents.memory._session_filter._resolve_session_list`.
        Default ``None`` resolves to the active session (a bound
        ``session_scope`` first, else the construction snapshot) plus the
        always-visible ``legacy`` carve-out.
        """
        session_list = _resolve_session_list(
            sessions, self._active_session_id,
        )
        return await _get_relationship_summary(
            self._ensure_db(), self._agent_id, other_id,
            participant_type=participant_type,
            other_participant_type=other_participant_type,
            sessions=session_list,
            principal_id=resolve_active_principal(self._active_principal_id),
            epoch_id=resolve_active_epoch(self._active_epoch_id),
        )

    async def get_all_relationships(
        self,
        *,
        participant_type: str = "agent",
        sessions: list[str] | str | None = None,
    ) -> list[RelationshipSummary]:
        """Get summaries for all known relationships of this agent.

        .. note::

           ``recent_interactions`` is not populated in returned summaries
           (defaults to ``[]``) to avoid N+1 queries. Use
           ``get_relationship_summary()`` for individual relationships
           with full interaction history.

        Lists every relationship row of the agent (ISSUE-0165);
        ``sessions`` scopes each row's interaction count and last seen —
        see :meth:`get_relationship_summary`.
        """
        session_list = _resolve_session_list(
            sessions, self._active_session_id,
        )
        return await _get_all_relationships(
            self._ensure_db(), self._agent_id,
            participant_type=participant_type,
            sessions=session_list,
            principal_id=resolve_active_principal(self._active_principal_id),
            epoch_id=resolve_active_epoch(self._active_epoch_id),
        )
