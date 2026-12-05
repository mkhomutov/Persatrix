"""
Write/mutation helpers for RelationshipMemory.

Contains interaction recording and the identity write.
All functions accept an open ``aiosqlite.Connection`` and an ``agent_id``
string; they carry no object state and are safe to call from any async context.
"""

from __future__ import annotations

import json
import logging
import math
import uuid
from typing import Any

import aiosqlite
from opentelemetry import trace

from ..clock import agent_now
from ..epoch_id import DEFAULT_EPOCH_ID
from ..observability.spans import RELATIONSHIP_UPDATE_SPAN
from ..principal_id import DEFAULT_PRINCIPAL_ID
from ..session_id import normalize_session_id
from ._salience import emit_session_write
from ._write_boundary import ends_transaction
from .relationship_queries import (
    get_identity,
    truncate_field,
    validate_other_id,
    validate_participant_types,
)
from .relationship_types import merge_identity

logger = logging.getLogger(__name__)
_tracer = trace.get_tracer(__name__)

__all__ = [
    "record_interaction",
    "upsert_identity",
]


@ends_transaction
async def upsert_identity(
    db: aiosqlite.Connection,
    agent_id: str,
    other_id: str,
    fields: dict[str, Any],
    *,
    participant_type: str = "agent",
    other_participant_type: str = "agent",
    principal_id: str = DEFAULT_PRINCIPAL_ID,
    epoch_id: str = DEFAULT_EPOCH_ID,
) -> dict[str, Any]:
    """Merge person-identity ``fields`` onto the relationship record.

    RFC 0031 amendment (F-7 Option D, ISSUE-0093) decision D-1/D-2 — the
    write path for person identity (name / role / stable preferences).
    Identity lives on the **relationship** row, whose primary key omits
    ``session_id``, so it is cross-room by construction (the F-7 seam
    cannot recur — there is no second, narrower read path).

    Non-destructive: the incoming ``fields`` are
    :func:`~agents.memory.relationship_types.merge_identity`-merged into the
    existing identity (scalar last-writer-wins; ``prefs`` order-preserving
    union), so partial updates across turns accumulate.  The row is created
    if it does not yet exist.  Identity has its own ``identity`` column
    (migration v13), and this write touches no other.

    ``principal_id`` / ``epoch_id`` are part of the relationship primary key,
    so cross-room is automatically never cross-tenant or cross-epoch — the
    read-back below and the upsert conflict target both bind them.

    Empty / all-``None`` ``fields`` that merge to nothing are a no-op (no
    phantom row, no NULL self-overwrite).  The read-merge-write is **not**
    atomic — the JSON union cannot be one ``ON CONFLICT`` statement — so
    the facade :meth:`RelationshipMemory.upsert_identity` serialises it
    under a lock to prevent lost updates.  Returns the persisted identity
    (``{}`` on no-op).
    """
    validate_other_id(other_id)
    validate_participant_types(participant_type, other_participant_type)

    attrs = {"agent.id": agent_id, "participant.id": other_id}
    with _tracer.start_as_current_span(RELATIONSHIP_UPDATE_SPAN, attributes=attrs):
        # Read-merge-write — NOT atomic; the facade serialises it under a lock
        # (see docstring + ``RelationshipMemory.upsert_identity``).
        existing = await get_identity(
            db, agent_id, other_id,
            participant_type=participant_type,
            other_participant_type=other_participant_type,
            principal_id=principal_id,
            epoch_id=epoch_id,
        ) or {}
        merged = merge_identity(existing, fields)
        if not merged:
            # Empty / all-``None`` merge: persist nothing (no phantom row, no
            # NULL self-overwrite) — see docstring.
            return merged
        identity_json = json.dumps(merged)

        # Upsert writing ONLY the identity column: the INSERT branch creates
        # the row so identity can be the first thing learned about a peer;
        # the conflict branch updates identity alone — the counts are
        # untouched.  ``session_id`` falls to the column default ('legacy')
        # — identity recall is cross-room, so the first-seen session tag is
        # immaterial.
        await db.execute(
            """
            INSERT INTO relationships
                (participant_id, participant_type,
                 other_participant_id, other_participant_type,
                 interaction_count,
                 last_interaction_at, identity, principal_id, epoch_id)
            VALUES (?, ?, ?, ?, 0, NULL, ?, ?, ?)
            ON CONFLICT(participant_id, participant_type,
                        other_participant_id, other_participant_type,
                        principal_id, epoch_id) DO UPDATE SET
                identity = ?
            """,
            (
                agent_id, participant_type, other_id, other_participant_type,
                identity_json, principal_id, epoch_id,
                identity_json,
            ),
        )
        await db.commit()
        return merged


@ends_transaction
async def record_interaction(
    db: aiosqlite.Connection,
    agent_id: str,
    other_id: str,
    interaction_type: str,
    outcome: str | None = None,
    sentiment: float = 0.0,
    *,
    participant_type: str = "agent",
    other_participant_type: str = "agent",
    session_id: str = "legacy",
    principal_id: str = DEFAULT_PRINCIPAL_ID,
    epoch_id: str = DEFAULT_EPOCH_ID,
) -> str:
    """Record an interaction with another participant.

    Inserts into the ``interactions`` table and increments the
    ``interaction_count`` on the relationship. Creates the
    relationship row if it doesn't exist.

    RFC 0031 Phase 1: ``session_id`` (default ``"legacy"``) tags the
    relationship row on first creation.  Subsequent calls keep the
    first-seen value — the relationships row is a stable per-pair
    identity, so ``session_id`` is written on INSERT and preserved by the
    conflict path, unlike ``last_interaction_at`` (refreshed on every
    interaction).  **The one caveat about the tag** (ISSUE-0165): no query
    reads it and no plan uses ``idx_rel_session``, so a later row read
    must not take it as a filter key.

    Returns the generated interaction ID.
    """
    validate_other_id(other_id)
    validate_participant_types(participant_type, other_participant_type)
    if not interaction_type or not interaction_type.strip():
        raise ValueError("interaction_type must not be empty")
    if math.isnan(sentiment) or math.isinf(sentiment):
        raise ValueError(f"sentiment must be a finite number, got {sentiment}")
    sentiment = max(-1.0, min(1.0, sentiment))
    # Normalise session_id at the storage boundary (RFC 0031 Phase 2
    # PR 4 — PR 1 F16 carry-forward).  Symmetric with the other three
    # persona-memory tier write paths so a direct programmatic caller
    # passing ``session_id=""`` cannot persist an orphan row.
    session_id = normalize_session_id(session_id)

    if outcome:
        outcome = truncate_field(agent_id, outcome, other_id, "outcome")

    interaction_id = str(uuid.uuid4())
    now = agent_now()

    await db.execute(
        """
        INSERT INTO interactions
            (id, participant_id, participant_type,
             other_participant_id, other_participant_type,
             interaction_type, outcome, sentiment, created_at,
             session_id, principal_id, epoch_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            interaction_id,
            agent_id,
            participant_type,
            other_id,
            other_participant_type,
            interaction_type,
            outcome,
            sentiment,
            now,
            session_id,
            principal_id,
            epoch_id,
        ),
    )

    # Upsert relationship row: create if missing, increment count.
    # RFC 0031 Phase 1: ``session_id`` is written on INSERT only; the
    # ON CONFLICT branch deliberately omits it so the row tracks the
    # first-seen session and a future cross-session interaction does
    # not silently overwrite the per-row tag (recall semantics for that
    # use case live on the interactions table in Phase 2).  ISSUE-0081
    # PR 3: ``principal_id`` is part of the primary key / conflict target
    # (not a first-seen tag like ``session_id``) — a different tenant
    # therefore upserts its *own* row instead of mutating this one.
    # ISSUE-0085 PR 2: ``epoch_id`` joins the primary key / conflict target
    # for the same reason (a rerun under a fresh epoch upserts its own row),
    # so the target lists it.  PR 3 (this PR) now *tags* the INSERT with the
    # resolved active epoch (rather than relying on the ``'live'`` column
    # default), so a non-default-epoch first-touch lands on — and reads back
    # — its own row, symmetric with ``principal_id``.
    await db.execute(
        """
        INSERT INTO relationships
            (participant_id, participant_type,
             other_participant_id, other_participant_type,
             interaction_count,
             last_interaction_at, session_id, principal_id, epoch_id)
        VALUES (?, ?, ?, ?, 1, ?, ?, ?, ?)
        ON CONFLICT(participant_id, participant_type,
                    other_participant_id, other_participant_type,
                    principal_id, epoch_id) DO UPDATE SET
            interaction_count = interaction_count + 1,
            last_interaction_at = ?
        """,
        (
            agent_id,
            participant_type,
            other_id,
            other_participant_type,
            now,
            session_id,
            principal_id,
            epoch_id,
            now,
        ),
    )
    await db.commit()
    # RFC 0031 Phase 1 — increment the per-session write counter (Python
    # mirror of the orchestrator-side ``sessions.writes``) via the shared
    # shim.  Recorded on every ``record_interaction`` call, not just the
    # first-seen INSERT branch, so dashboards see one tick per persona-level
    # interaction event regardless of whether the conflict path fired.
    emit_session_write(
        agent_id=agent_id, session_id=session_id, surface="relationship",
    )
    return interaction_id

