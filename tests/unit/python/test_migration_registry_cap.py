"""The capped migration registry that tests of the memory store's
migrations build their stores with (``registry_capped_at``).

A test that asks for a version the registry does not have must be told
so: left alone, the cap would do nothing and the test would run on a
store at the latest version without saying it.
"""

from __future__ import annotations

import pytest

from agents.memory.migrations import MIGRATIONS

from ._migration_test_helpers import registry_capped_at


class TestRegistryCappedAt:
    def test_the_registry_ends_at_that_version_inside_the_block(self) -> None:
        whole = list(MIGRATIONS)
        with registry_capped_at(19):
            assert MIGRATIONS == whole[:19]
            assert MIGRATIONS[-1][0] == 19
        assert whole == MIGRATIONS

    @pytest.mark.parametrize("version", [0, 999])
    def test_a_version_the_registry_does_not_have_is_refused(
        self,
        version: int,
    ) -> None:
        whole = list(MIGRATIONS)
        with (
            pytest.raises(AssertionError, match=f"no migration {version}"),
            registry_capped_at(version),
        ):
            pytest.fail("the block ran with the registry uncapped")
        assert whole == MIGRATIONS

    def test_the_registry_is_put_back_when_the_block_fails(self) -> None:
        whole = list(MIGRATIONS)
        with pytest.raises(LookupError), registry_capped_at(10):
            raise LookupError
        assert whole == MIGRATIONS
