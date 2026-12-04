"""Persona state persistence + memory-tier lifecycle for ``_LLMPersonaAgent``.

Handles serialising/deserialising the persona state row plus the
initialise/close lifecycle for the three memory tiers (episodic,
relationship, working).  RFC 0020 episode routing + close-path
orchestration was extracted to
:mod:`agents.persona_runtime.episode_routing` so this module stays
under the 500-line file-size cap.
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from ..memory.episodic import EpisodicMemory
from ..memory.facts import FactStore
from ..memory.relationship import RelationshipMemory
from ..memory.working import WorkingMemory
from ..persona_types import PersonaState

logger = logging.getLogger(__name__)

__all__ = ["_StatePersistenceMixin"]


class _StatePersistenceMixin:
    """Mixin providing state persistence and memory lifecycle for ``_LLMPersonaAgent``.

    Expects the following attributes on ``self`` (provided by the
    concrete ``_LLMPersonaAgent`` class and ``PersonaAgent`` base):

    - ``agent_id: str``
    - ``config: dict[str, Any]``
    - ``_state: PersonaState``
    - ``_episodic_memory: EpisodicMemory``
    - ``_relationship_memory: RelationshipMemory``
    - ``_working_memory: WorkingMemory``
    - ``_lock: asyncio.Lock``

    Cooperates with
    :class:`~agents.persona_runtime.episode_routing._EpisodeRoutingMixin`
    via :meth:`drain_pending_summaries` (provided by that mixin) which
    :meth:`close_memory` calls under ``self._lock`` before tearing the
    DB handles down.
    """

    # Attribute declarations for type checkers — set by __init__.
    agent_id: str
    config: dict[str, Any]
    _state: PersonaState
    _episodic_memory: EpisodicMemory
    _relationship_memory: RelationshipMemory
    _working_memory: WorkingMemory
    # RFC 0026 PR 2 — declarative-fact tier; optional so legacy fixtures
    # that build a persona agent without facts still work.
    _fact_store: FactStore | None
    _lock: asyncio.Lock
    # RFC 0031 Phase 1: resolved from PERSATRIX_SESSION_ID in
    # PersonaAgent.__init__ (see agents/persona.py).
    _session_id: str
    # True once ``initialize_memory`` has read the saved state.  Until then
    # ``_state`` holds the defaults a new persona begins with, and closing
    # the memory must not write them over what an earlier run saved
    # (ISSUE-0205: a start that fails part-way is closed too).
    _state_loaded: bool = False

    # ─── State persistence ─────────────────────────────

    async def _persist_persona_state(self) -> None:
        """Serialize persona state to the agent_state table.

        Uses EpisodicMemory's public ``persist_agent_state()`` API rather
        than reaching into its private DB handle (review finding #3).
        """
        try:
            state_json = json.dumps(self._state.to_dict())
            await self._episodic_memory.persist_agent_state(
                self.agent_id, state_json,
            )
        except Exception:
            logger.warning(
                "Failed to persist persona state for agent %s",
                self.agent_id,
                exc_info=True,
            )

    async def _load_persona_state(self) -> PersonaState:
        """Load persona state from the agent_state table, or return defaults.

        Uses EpisodicMemory's public ``load_agent_state()`` API.
        """
        try:
            state_json = await self._episodic_memory.load_agent_state(
                self.agent_id,
            )
            if state_json:
                return PersonaState.from_dict(json.loads(state_json))
        except Exception:
            logger.warning(
                "Failed to load persona state for agent %s, using defaults",
                self.agent_id,
                exc_info=True,
            )
        return PersonaState()

    # ─── Memory lifecycle ──────────────────────────────

    async def initialize_memory(self, *, shared_pools=None) -> None:  # type: ignore[no-untyped-def]
        """Initialize all memory tiers and load persisted state.

        ``shared_pools`` is accepted for signature parity with
        :meth:`BaseAgent.initialize_memory` (RFC 0008 PR plan PR 4) but
        is currently ignored by the persona runtime — persona agents do
        not yet route through the shared-pool API.  Wiring lands in a
        follow-on PR; the kwarg is accepted now so callers can pass it
        unconditionally.

        The ``relationships`` block of the agent's configuration is not
        read: it seeded a trust score for each peer until the score was
        retired (ISSUE-0291).  The agent schema still accepts the block
        until the retirement's configuration change removes it, so a
        configuration that sets one is told here that it does nothing.
        """
        if self.config.get("relationships"):
            logger.warning(
                "Agent %s: the `relationships` block of its configuration is "
                "not read and changes nothing. It seeded a trust score, "
                "which was retired (ISSUE-0291); the block can be removed.",
                self.agent_id,
            )
        await self._episodic_memory.initialize()
        await self._relationship_memory.initialize()
        await self._working_memory.initialize()
        # RFC 0026 PR 2 — open the facts tier last so the umbrella
        # migration runner has already created the prerequisite tables
        # on the episodic / relationship connections.  The facts table
        # itself comes from the migration handler the FactStore
        # invokes here; opening order does not affect correctness, only
        # the close-path teardown sequence below.
        if self._fact_store is not None:
            await self._fact_store.initialize()
        # ISSUE-0198: mark the rows the last process left at
        # ``[summary pending]`` before anything reads the store.  The boot
        # catch-up runs after this and asks whether a replayed span was
        # already derived; a pending row answers yes, a marked one no.
        # ``sweep_stuck_closes`` is provided by ``_CloseLifecycleMixin``.
        await self.sweep_stuck_closes()  # type: ignore[attr-defined]
        self._state = await self._load_persona_state()
        self._state_loaded = True

    async def close_memory(self, *, write_open: bool = False) -> None:
        """Close all memory tiers, awaiting in-flight operations.

        Each tier closes in its own try/except so a failure in one
        does not prevent the rest from releasing resources (PR #54).
        RFC 0020 PR 4: drains pending background summary tasks first
        so they don't outlive the EpisodicMemory DB handle.
        ``write_open=True`` is what a stopping agent passes
        (``AgentServer.stop``, ISSUE-0172): before the drain, every live
        record still open closes and is written, so its summary is among
        the tasks drained. The default only releases the stores, as a test
        or the golden-trace driver wants: that run ends at its snapshot, and
        no recording holds the model call a summary makes.
        ``close_open_interactions`` and ``drain_pending_summaries`` are
        provided by
        :class:`~agents.persona_runtime.episode_routing._EpisodeRoutingMixin`.
        """
        async with self._lock:
            if self._state_loaded:
                await self._persist_persona_state()
            errors: list[Exception] = []
            if write_open:
                try:
                    await self.close_open_interactions()  # type: ignore[attr-defined]
                except Exception as exc:
                    errors.append(exc)
                    logger.warning(
                        "Failed to close open interactions on close: %s", exc,
                    )
            try:
                await self.drain_pending_summaries()  # type: ignore[attr-defined]
            except Exception as exc:
                errors.append(exc)
                logger.warning(
                    "Failed to drain pending summaries on close: %s", exc,
                )
            # working (flush compression) → facts (DB) → episodic (DB) → relationship (DB)
            tiers: list[Any] = [self._working_memory]
            if self._fact_store is not None:
                tiers.append(self._fact_store)
            tiers.extend([self._episodic_memory, self._relationship_memory])
            for tier in tiers:
                try:
                    await tier.close()
                except Exception as exc:
                    errors.append(exc)
                    logger.warning("Failed to close memory tier: %s", exc)
            if errors:
                logger.error(
                    "Memory close for agent %s completed with %d error(s)",
                    self.agent_id,
                    len(errors),
                )
