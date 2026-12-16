"""The settings the two arms run with, as the pre-registration fixes them.

The pre-registration's section 2 states each arm's settings, and they may
change only through a strategy review. ``team.yaml`` writes them out for the
harness to read. This module holds the same values a second time, so that a
slip in the file is refused when it is read, not found after a scored run:
:func:`require` refuses a setting that is missing, unknown or different.

Each setting has the name and the shape the product's own config gives it,
where it has one. ``docs/experiments/EXP-002-team.md`` says where the
pre-registration states each, and why each it leaves open is what it is.
"""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal
from typing import Any

from evaluators.exp002.messages import WORKSPACE

# The human member who posts every message, as in EXP-001.
OPERATOR = "operator"

_MODEL = {"provider": "anthropic", "model": "claude-sonnet-5-5"}
# How Claude Sonnet 5.5 is told not to think: it refuses the older "disabled".
_THINKING_OFF = {"thinking": "between_tools"}
# "**" is everything under the folder.
_WORKSPACE_FILES = [f"{WORKSPACE}/**"]

# What both arms share.
SETTINGS: dict[str, Any] = {
    "models": {
        "quality": {**_MODEL, "provider_config": {"effort": "low", "prompt_cache": True}},
        "fast": {**_MODEL, "provider_config": _THINKING_OFF},
        "summarizer": {**_MODEL, "provider_config": _THINKING_OFF},
    },
    "agent": {
        "type": "persona",
        "model": "quality",
        "tools": ["file_read", "file_write"],
        "permissions": {
            "filesystem": {"read": _WORKSPACE_FILES, "write": _WORKSPACE_FILES},
            "memory": {"read": True, "write": True},
        },
        "conversation_window": {"enabled": True, "max_turns": 200, "max_tokens": 32_000},
        "autonomy": {"level": "reactive", "timers": []},
        "memory": {
            "notes": {
                "enabled": True,
                "max_notes": 500,
                "auto_reflect_after": 5,
                "inject_recent_notes": 3,
            },
            "episodic": {"cross_room": "live"},
            "facts": {"cross_room": "live"},
            "egress": {"audience": "live"},
        },
    },
    "memory_budget": {"tokens": 1500},
    "spending_limits": {
        "global": {"max_daily_usd": 0},
        "per_workflow": {"default_max_usd": 0},
        "per_agent": {"default_max_usd": 0},
    },
    "rate_limiter": "off",
    "as_shipped": {
        "model_calls_a_turn": 10,
        "tokens_a_reply": 4096,
        "seconds_a_turn": 300,
        "seconds_for_the_closing_summary": 120,
        "idle_close_after_seconds": 600,
    },
    "clock": {"starts_at": "10:00", "timezone": "UTC"},
    "between_sessions": {
        "restart": ["orchestrator", "agents"],
        "reset": ["mood", "stress_level", "energy", "goal_progress"],
    },
    "session": {
        "budget_usd": Decimal("2.00"),
        "ends_instead_of_please_continue": 30,
        "ends_after_seconds": 7200,
        "settled_after_quiet_seconds": 150,
        "waits_to_settle_at_most_seconds": 600,
    },
}


class SettingError(ValueError):
    """A setting is missing, unknown, or not what the pre-registration fixes."""


def channel_of_o(agent: str) -> dict[str, Any]:
    """Arm O's channel: not autonomous, and its one agent answers without a bid."""
    return {
        "classification": "internal",
        "reasoning": {"mode": "off"},
        "autonomous": {"enabled": False},
        "members": [_member(OPERATOR, "observer"), _member(agent, "always")],
    }


def channel_of_s(agents: Sequence[str]) -> dict[str, Any]:
    """Arm S's channel: governed as EXP-001's arm C was, the first agent its chair.

    The product asks an autonomous channel for a convener, another member
    than the chair. It only ever acts on Convene or on an agenda, and the
    experiment uses neither. As in EXP-001, it is the last agent.
    """
    chair, *others = agents
    return {
        "classification": "internal",
        "reasoning": {"mode": "bid"},
        "autonomous": {
            "enabled": True,
            "agenda": [],
            "goal": "Answer the operator's latest message.",
            "convener": agents[-1],
            "max_rounds": 8,
        },
        "escalation_chair_id": chair,
        "end_vote_threshold": 4,
        "end_vote_window": 8,
        "max_cascade_depth": 5,
        "interaction_budget_tokens": 2_000_000,
        "floor_turn_timeout_seconds": 120,
        "members": [
            _member(OPERATOR, "observer"),
            _member(chair, "chair"),
            *(_member(agent, "participant") for agent in others),
        ],
    }


def _member(name: str, respond: str) -> dict[str, str]:
    return {"id": name, "respond": respond}


def require(stated: object, fixed: object, where: str) -> None:
    """Refuse what is stated unless it is exactly what is fixed.

    ``where`` names the place in the file, for the error's text. A value of
    another kind is refused even if it compares as equal, as 1 does to true.
    Raises :class:`SettingError`.
    """
    if type(stated) is not type(fixed):
        raise SettingError(f"{where}: must be {fixed!r}, not {stated!r}")
    if isinstance(fixed, dict) and isinstance(stated, dict):
        for key in stated:
            if key not in fixed:
                raise SettingError(f"{where}: does not know {key!r}")
        for key, value in fixed.items():
            if key not in stated:
                raise SettingError(f"{where}: needs {key!r}")
            require(stated[key], value, f"{where}.{key}")
    elif isinstance(fixed, list) and isinstance(stated, list):
        if len(stated) != len(fixed):
            raise SettingError(f"{where}: must be {fixed!r}, not {stated!r}")
        for place, (one, value) in enumerate(zip(stated, fixed, strict=True), start=1):
            require(one, value, f"{where}[{place}]")
    elif stated != fixed:
        raise SettingError(f"{where}: must be {fixed!r}, not {stated!r}")
