"""Persatrix Agent Memory System (v0.2+)."""

from typing import Protocol, runtime_checkable

from .commitments import (
    Commitment,
    CommitmentCapError,
    CommitmentClosedError,
    CommitmentNotFoundError,
    CommitmentStore,
)
from .episodic import Episode, EpisodicMemory
from .eviction import EvictionPass, EvictionStats
from .facade import (
    Candidate,
    CompressedView,
    MemoryDisabledError,
    MemoryEntry,
    budget_to_limit,
)
from .facts import Fact, FactStore
from .notes import Note, NoteStore
from .personal_tiers import PersonalTiers, build_personal_tiers
from .relationship import RelationshipMemory
from .relationship_types import Interaction, RelationshipSummary
from .shared_pool import SharedPoolRegistry
from .society_facade import (
    SocietyBackendUnavailable,
    SocietyDisabled,
    SocietyTransientError,
)
from .store import MemoryStore, StoreConfig
from .working import ContextSection, WorkingMemory, estimate_tokens


@runtime_checkable
class MemoryLifecycle(Protocol):
    """Protocol for memory components that manage async resources.

    ``EpisodicMemory``, ``WorkingMemory`` and ``RelationshipMemory``
    satisfy this protocol structurally.

    Note: ``@runtime_checkable`` only checks method *existence*, not
    signatures.  Callers needing strict type-safety should use static
    type checkers (mypy / pyright) rather than runtime ``isinstance``.
    """

    async def initialize(self) -> None: ...

    async def close(self) -> None: ...


__all__ = [
    "Candidate",
    "Commitment",
    "CommitmentCapError",
    "CommitmentClosedError",
    "CommitmentNotFoundError",
    "CommitmentStore",
    "CompressedView",
    "ContextSection",
    "Episode",
    "EpisodicMemory",
    "EvictionPass",
    "EvictionStats",
    "Fact",
    "FactStore",
    "Interaction",
    "MemoryDisabledError",
    "MemoryEntry",
    "MemoryLifecycle",
    "MemoryStore",
    "Note",
    "NoteStore",
    "PersonalTiers",
    "RelationshipMemory",
    "RelationshipSummary",
    "SharedPoolRegistry",
    "SocietyBackendUnavailable",
    "SocietyDisabled",
    "SocietyTransientError",
    "StoreConfig",
    "WorkingMemory",
    "budget_to_limit",
    "build_personal_tiers",
    "estimate_tokens",
]
