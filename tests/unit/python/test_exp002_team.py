"""EXP-002 team file — the standing instructions every agent gets.

Materials PR 2 writes ``team.yaml`` with the workspace and the standing
instructions. The reader refuses instructions that leave out what the
pre-registration says they hold: where the workspace is, the closing line,
and the limit on a message. ``test_exp002_arms.py`` tests what PR 3 adds:
the agents, their duties and each arm's settings.
"""

from __future__ import annotations

from typing import Any

import pytest
import yaml

from evaluators.exp002.messages import WORKSPACE
from evaluators.exp002.project import MATERIALS
from evaluators.exp002.team import CLOSING_LINE, Team, TeamError, read_team

INSTRUCTIONS = (
    f"The project's files are in {WORKSPACE}.\n"
    "Keep each message you post under 4 000 characters.\n"
    f"When the week's work is finished, the lead writes {CLOSING_LINE} on a line of its own.\n"
)


def _team(**changed: Any) -> dict[str, Any]:
    """The team file's own agents and settings, with short instructions."""
    data = yaml.safe_load((MATERIALS / "team.yaml").read_text(encoding="utf-8"))
    return {**data, "standing_instructions": INSTRUCTIONS, **changed}


def _read(data: dict[str, Any]) -> Team:
    return read_team(yaml.safe_dump(data, sort_keys=False, allow_unicode=True))


def test_the_team_file_gives_the_standing_instructions_word_for_word() -> None:
    assert _read(_team()).standing_instructions == INSTRUCTIONS


def test_the_team_file_gives_the_workspace() -> None:
    assert _read(_team()).workspace == WORKSPACE


def test_the_closing_line_is_the_pre_registrations() -> None:
    assert CLOSING_LINE == "DONE FOR TODAY"


def test_an_unknown_key_is_refused() -> None:
    with pytest.raises(TeamError, match="author"):
        _read(_team(author="someone"))


@pytest.mark.parametrize("key", ["workspace", "standing_instructions"])
def test_a_missing_key_is_refused(key: str) -> None:
    data = _team()
    del data[key]
    with pytest.raises(TeamError, match=key):
        _read(data)


def test_a_key_written_twice_is_refused() -> None:
    text = yaml.safe_dump(_team(), sort_keys=False) + f"workspace: {WORKSPACE}\n"
    with pytest.raises(TeamError, match="appears twice"):
        read_team(text)


def test_a_workspace_other_than_the_messages_one_is_refused() -> None:
    with pytest.raises(TeamError, match="workspace"):
        _read(_team(workspace="/tmp/workspace"))


def test_instructions_that_do_not_name_the_workspace_are_refused() -> None:
    text = INSTRUCTIONS.replace(WORKSPACE, "the shared folder")
    with pytest.raises(TeamError, match=WORKSPACE):
        _read(_team(standing_instructions=text))


def test_instructions_without_the_closing_line_are_refused() -> None:
    text = INSTRUCTIONS.replace(CLOSING_LINE, "a closing line")
    with pytest.raises(TeamError, match=CLOSING_LINE):
        _read(_team(standing_instructions=text))


def test_instructions_without_the_message_limit_are_refused() -> None:
    text = INSTRUCTIONS.replace("4 000", "four thousand")
    with pytest.raises(TeamError, match="4 000"):
        _read(_team(standing_instructions=text))


def test_instructions_that_are_not_text_are_refused() -> None:
    with pytest.raises(TeamError, match="standing_instructions"):
        _read(_team(standing_instructions=["a", "b"]))
