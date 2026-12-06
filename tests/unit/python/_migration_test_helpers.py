"""A migration registry that ends at an earlier version, for the tests of
the memory store's migrations.

A test of migration N wants a store as the build that shipped N left it,
with no later migration run.  It matters since migration 21 dropped two
columns of ``relationships`` (ISSUE-0291): a store at the latest version
no longer has the shape that migrations 14 and 17 read, so a test that
runs one of them, or replays the registry from an earlier version, builds
its store with the registry capped.

A private module sibling to the test files, like
``_commitments_migration_helpers.py``.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from agents.memory.migrations import MIGRATIONS

__all__ = ["registry_capped_at"]


@contextmanager
def registry_capped_at(version: int) -> Iterator[None]:
    """Run the block with the registry as a build that ends at *version*
    has it.

    The list is changed in place, since the runner holds the same list,
    and put back when the block ends.
    """
    original = list(MIGRATIONS)
    capped = [entry for entry in original if entry[0] <= version]
    if not capped or capped[-1][0] != version:
        raise AssertionError(f"the registry has no migration {version}")
    MIGRATIONS[:] = capped
    try:
        yield
    finally:
        MIGRATIONS[:] = original
