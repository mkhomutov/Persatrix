"""Reads ``team.yaml``: who works in each arm, and what every agent is given.

Arm S has four agents: a lead, a planner, a treasurer and a checker. Arm O
has one, with all four duties. The file writes each duty once, and an agent
only names the duties it has, so O's are S's four in the same words. Every
agent gets the same standing instructions after its duties: where the
workspace is, the rules of the file formats, to keep each message under
4 000 characters, and when the lead writes the closing line.

The reader is strict, as the project reader is. It refuses instructions that
leave out the workspace's path, the closing line or the limit on a message,
which the pre-registration says they hold; an arm whose agents or duties are
not the pre-registration's, or whose ids would have its agents speak in
another order than their duties'; and any setting that is missing, unknown
or different from what :mod:`evaluators.exp002.settings` holds.
"""

from __future__ import annotations

import copy
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from evaluators.exp002.messages import WORKSPACE
from evaluators.exp002.rules import load_yaml
from evaluators.exp002.settings import (
    OPERATOR,
    SETTINGS,
    channel_of_o,
    channel_of_s,
    require,
)

# The line the lead writes, on a line of its own, when the week's work is finished.
CLOSING_LINE = "DONE FOR TODAY"
# How the instructions write the limit on a message.
MESSAGE_LIMIT = "4 000"
# The four duties, in the order both arms have them.
DUTIES = ("lead", "planner", "treasurer", "checker")
# The duties of each agent, arm by arm: O's one agent has all four.
ARMS: dict[str, tuple[tuple[str, ...], ...]] = {
    "O": (DUTIES,),
    "S": tuple((duty,) for duty in DUTIES),
}

_KEYS = ("workspace", "standing_instructions", "duties", "arms", "settings")
# The repository's rule for an agent's id.
_AGENT_ID = re.compile(r"[a-z0-9][a-z0-9-]*[a-z0-9]")


class TeamError(ValueError):
    """``team.yaml`` breaks a rule of what it must hold."""


@dataclass(frozen=True)
class Duty:
    """One of the four duties: the role's name, and the words an agent is given."""

    role: str
    words: str


@dataclass(frozen=True)
class Agent:
    """One agent: its id, its nickname and the duties it has."""

    id: str
    name: str
    duties: tuple[Duty, ...]

    @property
    def role(self) -> str:
        """Its duties' names, as the other members see them: ``Lead``, or all four."""
        *first, last = (duty.role for duty in self.duties)
        return f"{', '.join(first)} and {last}" if first else last


@dataclass(frozen=True)
class Arm:
    """Who works in an arm, and its channel as ``channels.yaml`` writes one, but for a name."""

    agents: tuple[Agent, ...]
    channel: Mapping[str, Any]


@dataclass(frozen=True)
class Team:
    """Everything ``team.yaml`` holds. ``settings`` are the ones both arms share."""

    workspace: str
    standing_instructions: str
    duties: tuple[Duty, ...]
    arms: Mapping[str, Arm]
    settings: Mapping[str, Any]

    def persona(self, agent: Agent) -> dict[str, Any]:
        """Who the agent is, as the ``persona`` part of its ``agents.yaml`` entry.

        Its background is its duties' words, then the standing instructions.
        Its behaviour is left at the product's defaults, the same for every
        agent, and it has no goal, quirk or knowledge another would lack.
        """
        words = [duty.words for duty in agent.duties]
        return {
            "title": agent.role,
            "background": "\n\n".join([*words, self.standing_instructions]),
            "behavior": {},
        }

    def entry(self, agent: Agent) -> dict[str, Any]:
        """The agent's entry in ``agents.yaml``, but for where its memory is kept.

        Each entry is a copy of its own, so that what the harness adds to one
        agent's, such as its memory store, does not reach another's.
        """
        return {
            "id": agent.id,
            "name": agent.name,
            "role": agent.role,
            "persona": self.persona(agent),
            **copy.deepcopy(self.settings["agent"]),
        }


def load_team(path: Path) -> Team:
    """Read ``team.yaml`` from disk. Raises :class:`TeamError`."""
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise TeamError(f"team.yaml: is not UTF-8 text: {error}") from None
    return read_team(text)


def read_team(text: str) -> Team:
    """Read ``team.yaml``'s text. Raises :class:`TeamError`."""
    try:
        data = _mapping(load_yaml(text), _KEYS, "the file")
        instructions = _instructions(data)
        duties = {
            key: _duty(key, value)
            for key, value in _mapping(data["duties"], DUTIES, "duties").items()
        }
        stated = _mapping(data["arms"], tuple(ARMS), "arms")
        arms = {key: _arm(key, stated[key], duties) for key in ARMS}
        ids = [agent.id for arm in arms.values() for agent in arm.agents]
        for name in ids:
            if ids.count(name) > 1:
                raise TeamError(f"arms: the id {name!r} is given twice")
        require(data["settings"], SETTINGS, "settings")
    except (ValueError, RecursionError) as error:
        # Each reader's own refusal is a ValueError. So is a number too long
        # for Python; text nested too deep for it is a RecursionError.
        raise TeamError(f"team.yaml: {error}") from None
    return Team(
        WORKSPACE,
        instructions,
        tuple(duties[key] for key in DUTIES),
        arms,
        data["settings"],
    )


def _mapping(data: object, keys: tuple[str, ...], where: str) -> dict[str, Any]:
    """The data, when it is a mapping with exactly these keys."""
    if not isinstance(data, dict):
        raise TeamError(f"{where}: must be a mapping")
    for key in data:
        if key not in keys:
            raise TeamError(f"{where}: does not know {key!r}")
    for key in keys:
        if key not in data:
            raise TeamError(f"{where}: needs {key!r}")
    return data


def _instructions(data: Mapping[str, Any]) -> str:
    """The standing instructions, when they hold what the pre-registration says."""
    if data["workspace"] != WORKSPACE:
        raise TeamError(f"'workspace' is {WORKSPACE}, the path every message names")
    instructions = data["standing_instructions"]
    if not isinstance(instructions, str):
        raise TeamError("'standing_instructions' must be text")
    for needed, what in (
        (WORKSPACE, "where the workspace is"),
        (CLOSING_LINE, "the closing line"),
        (MESSAGE_LIMIT, "the limit on a message, in characters"),
    ):
        if needed not in instructions:
            raise TeamError(f"the standing instructions say {what}: {needed}")
    return instructions


def _duty(key: str, data: object) -> Duty:
    where = f"duties.{key}"
    duty = _mapping(data, ("role", "words"), where)
    if duty["role"] != key.title():
        raise TeamError(f"{where}: 'role' is {key.title()}, not {duty['role']!r}")
    if not isinstance(duty["words"], str) or not duty["words"].strip():
        raise TeamError(f"{where}: 'words' must be text")
    return Duty(duty["role"], duty["words"])


def _arm(key: str, data: object, duties: Mapping[str, Duty]) -> Arm:
    where = f"arms.{key}"
    arm = _mapping(data, ("agents", "channel"), where)
    stated, expected = arm["agents"], ARMS[key]
    if not isinstance(stated, list) or len(stated) != len(expected):
        raise TeamError(f"{where}: 'agents' must be a list of {len(expected)}")
    agents = tuple(
        _agent(f"{where}.agents[{place}]", one, theirs, duties)
        for place, (one, theirs) in enumerate(zip(stated, expected, strict=True), start=1)
    )
    ids = [agent.id for agent in agents]
    if ids != sorted(ids):
        # The product offers the floor to a new channel's members by id.
        raise TeamError(f"{where}: the ids must be in the order of the alphabet, not {ids}")
    channel = channel_of_s(ids) if key == "S" else channel_of_o(*ids)
    require(arm["channel"], channel, f"{where}.channel")
    return Arm(agents, arm["channel"])


def _agent(
    where: str, data: object, expected: tuple[str, ...], duties: Mapping[str, Duty]
) -> Agent:
    agent = _mapping(data, ("id", "name", "duties"), where)
    name = agent["id"]
    if not isinstance(name, str) or not _AGENT_ID.fullmatch(name):
        raise TeamError(f"{where}: 'id' must be lower-case words joined by '-', not {name!r}")
    if name == OPERATOR:
        raise TeamError(f"{where}: 'id' must not be the operator's, {OPERATOR!r}")
    if agent["name"] != name.replace("-", " ").title():
        raise TeamError(f"{where}: 'name' must be the id's words, not {agent['name']!r}")
    if agent["duties"] != list(expected):
        raise TeamError(f"{where}: 'duties' must be {list(expected)}, not {agent['duties']!r}")
    return Agent(name, agent["name"], tuple(duties[duty] for duty in expected))
