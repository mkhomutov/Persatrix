"""Reads ``team.yaml``: what every agent of both arms is given.

Every agent gets the same standing instructions: where the workspace is,
the rules of the file formats, to keep each message under 4 000
characters, and when the lead writes the closing line. Materials PR 2
writes them; PR 3 adds the agents, their duties and each arm's settings.

The reader is strict, as the project reader is, and refuses instructions
that leave out the workspace's path, the closing line or the limit on a
message, which the pre-registration says they hold.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from evaluators.exp002.messages import WORKSPACE
from evaluators.exp002.rules import RuleError, load_yaml

# The line the lead writes, on a line of its own, when the week's work is finished.
CLOSING_LINE = "DONE FOR TODAY"
# How the instructions write the limit on a message.
MESSAGE_LIMIT = "4 000"

_KEYS = ("workspace", "standing_instructions")


class TeamError(ValueError):
    """``team.yaml`` breaks a rule of what it must hold."""


@dataclass(frozen=True)
class Team:
    """The workspace's path and the standing instructions, word for word."""

    workspace: str
    standing_instructions: str


def load_team(path: Path) -> Team:
    """Read ``team.yaml`` from disk. Raises :class:`TeamError`."""
    return read_team(path.read_text(encoding="utf-8"))


def read_team(text: str) -> Team:
    """Read ``team.yaml``'s text. Raises :class:`TeamError`."""
    try:
        data: Any = load_yaml(text)
    except RuleError as error:
        raise TeamError(f"team.yaml: {error}") from None
    if not isinstance(data, dict):
        raise TeamError("team.yaml: must be a mapping")
    for key in data:
        if key not in _KEYS:
            raise TeamError(f"team.yaml: does not know {key!r}")
    for key in _KEYS:
        if key not in data:
            raise TeamError(f"team.yaml: needs {key!r}")
    if data["workspace"] != WORKSPACE:
        raise TeamError(f"team.yaml: 'workspace' is {WORKSPACE}, the path every message names")
    instructions = data["standing_instructions"]
    if not isinstance(instructions, str):
        raise TeamError("team.yaml: 'standing_instructions' must be text")
    for needed, what in (
        (WORKSPACE, "where the workspace is"),
        (CLOSING_LINE, "the closing line"),
        (MESSAGE_LIMIT, "the limit on a message, in characters"),
    ):
        if needed not in instructions:
            raise TeamError(f"team.yaml: the standing instructions say {what}: {needed}")
    return Team(WORKSPACE, instructions)
