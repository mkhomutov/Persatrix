"""EXP-002 arms — who works in each arm, and the settings both run with.

Materials PR 3 adds the agents, their duties and each arm's settings to
``team.yaml``. The tests read the file itself, and show that:

- arm O's one agent has the duties of arm S's four in the same words, and
  every agent in both arms gets the same standing instructions and the same
  tools (the pre-registration's condition 10);
- each setting is what the pre-registration states, and the strict reader
  refuses one that is missing, unknown or different;
- the settings are ones the product knows: its own schemas accept them, and
  what is left as shipped is still what ships.

The last group holds until the scored run has ended. A change to the product
that fails one of them has moved something the experiment fixed.
"""

from __future__ import annotations

import copy
import re
from collections.abc import Iterator
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
import yaml

from agents.persona_runtime import _LLMPersonaAgent, action_loop, memory_budget
from agents.persona_runtime.audience import resolve_memory_audience
from agents.persona_runtime.cross_room import (
    resolve_episodic_cross_room,
    resolve_facts_cross_room,
)
from agents.persona_runtime.prompt_assembly import render_persona_sections
from agents.persona_types import PersonaState
from agents.tools.permissions import GRANTABLE_PERMISSIONS, PermissionGate
from agents.tools.sandbox import PathValidator
from agents.validate import validate_config_dir
from evaluators.exp001.panel import load_panel
from evaluators.exp002.messages import WORKSPACE
from evaluators.exp002.project import MATERIALS
from evaluators.exp002.team import Agent, Team, TeamError, load_team, read_team
from scripts.persona_nickname_generator import ADJECTIVES, NOUNS

REPO = Path(__file__).resolve().parents[3]
TEXT = (MATERIALS / "team.yaml").read_text(encoding="utf-8")
DATA: dict[str, Any] = yaml.safe_load(TEXT)
TEAM = read_team(TEXT)
DUTIES = ("Lead", "Planner", "Treasurer", "Checker")
O_AGENT = TEAM.arms["O"].agents[0]
S_AGENTS = TEAM.arms["S"].agents
AGENTS = (O_AGENT, *S_AGENTS)

Path_ = tuple[str | int, ...]


def _read(data: dict[str, Any]) -> Team:
    return read_team(yaml.safe_dump(data, sort_keys=False, allow_unicode=True))


def _at(data: Any, path: Path_) -> Any:
    for step in path:
        data = data[step]
    return data


def _with(path: Path_, value: Any) -> dict[str, Any]:
    """The team file's data with one value replaced."""
    data = copy.deepcopy(DATA)
    _at(data, path[:-1])[path[-1]] = value
    return data


def _without(path: Path_) -> dict[str, Any]:
    """The team file's data with one value taken out."""
    data = copy.deepcopy(DATA)
    del _at(data, path[:-1])[path[-1]]
    return data


def _sections(agent: Agent, *only: str) -> list[str]:
    """The agent's prompt, or the sections named, as the runtime writes them."""
    return render_persona_sections(
        TEAM.persona(agent), PersonaState(), agent.name, agent.role, only=only or None
    )


# ── Who works in each arm ──────────────────────────────────────────────


def test_arm_s_has_one_agent_for_each_duty() -> None:
    assert [agent.role for agent in S_AGENTS] == list(DUTIES)


def test_arm_o_has_one_agent_with_all_four_duties() -> None:
    assert [agent.role for agent in TEAM.arms["O"].agents] == [
        "Lead, Planner, Treasurer and Checker"
    ]


@pytest.mark.parametrize("agent", AGENTS, ids=lambda agent: agent.id)
def test_an_agent_has_a_nickname_the_repositorys_generator_could_give(agent: Agent) -> None:
    adjective, noun = agent.id.split("-")
    assert adjective in ADJECTIVES
    assert noun in NOUNS
    assert agent.name == f"{adjective.title()} {noun.title()}"


def test_no_agent_shares_its_id_with_a_shipped_agent_or_an_adviser_of_exp001() -> None:
    shipped = yaml.safe_load((REPO / "config" / "agents.yaml").read_text(encoding="utf-8"))
    panel = load_panel(MATERIALS.parent / "EXP-001" / "panel.yaml")
    taken = {agent["id"] for agent in shipped["agents"]} | {a.id for a in panel.advisers}
    assert taken.isdisjoint(agent.id for agent in AGENTS)


def _renamed(old: str, new: str) -> str:
    """The team file with one agent's id and name changed wherever they stand."""
    old_name, new_name = (word.replace("-", " ").title() for word in (old, new))
    return TEXT.replace(old, new).replace(old_name, new_name)


def test_arm_s_agents_whose_ids_are_not_in_the_order_of_their_duties_are_refused() -> None:
    """The members of a new channel all join at one moment, and the product then
    offers them the floor by id: so a nickname decides who speaks first."""
    assert read_team(_renamed(S_AGENTS[0].id, "amber-seal"))
    with pytest.raises(TeamError, match="order"):
        read_team(_renamed(S_AGENTS[0].id, "zz-seal"))


@pytest.mark.parametrize("agent", [O_AGENT, S_AGENTS[1]], ids=lambda agent: agent.id)
def test_an_agent_with_the_operators_id_is_refused(agent: Agent) -> None:
    with pytest.raises(TeamError, match="the operator's"):
        read_team(_renamed(agent.id, "operator"))


# ── Condition 10: the same duties, the same instructions, the same tools ─


# The duties' words and the instructions, taken from the file itself and not
# from the code under test.
WORDS = {agent.id: DATA["duties"][agent.role.lower()]["words"] for agent in S_AGENTS}
WORDS[O_AGENT.id] = "\n\n".join(WORDS[agent.id] for agent in S_AGENTS)
INSTRUCTIONS = DATA["standing_instructions"]


def test_the_file_has_four_duties_that_differ() -> None:
    assert len({WORDS[agent.id] for agent in S_AGENTS}) == 4


@pytest.mark.parametrize("agent", AGENTS, ids=lambda agent: agent.id)
def test_an_agent_is_its_duties_word_for_word_then_the_instructions(agent: Agent) -> None:
    """Arm O's agent has arm S's four duties in the same words and the same order."""
    assert TEAM.persona(agent) == {
        "title": agent.role,
        "background": f"{WORDS[agent.id]}\n\n{INSTRUCTIONS}",
        "behavior": {},
    }


@pytest.mark.parametrize("agent", AGENTS, ids=lambda agent: agent.id)
def test_the_runtime_puts_those_words_in_the_agents_prompt(agent: Agent) -> None:
    (background,) = _sections(agent, "background")
    assert background.strip() == f"Background:\n{WORDS[agent.id]}\n\n{INSTRUCTIONS}".strip()


@pytest.mark.parametrize("agent", S_AGENTS, ids=lambda agent: agent.id)
def test_the_rest_of_who_an_agent_is_differs_only_in_its_name_and_role(agent: Agent) -> None:
    def rest(one: Agent) -> list[str]:
        sections = [s for s in _sections(one) if s not in _sections(one, "background")]
        return [s.replace(one.name, "NAME").replace(one.role, "ROLE") for s in sections]

    assert rest(agent) == rest(O_AGENT)
    assert len(rest(agent)) == len(_sections(agent)) - 1


def test_each_agents_entry_is_a_copy_of_its_own() -> None:
    """The harness adds each agent's own memory store to its entry."""
    entries = [TEAM.entry(agent) for agent in AGENTS]
    for entry in entries:
        entry["memory"]["db_path"] = entry["id"]
    assert [entry["memory"]["db_path"] for entry in entries] == [agent.id for agent in AGENTS]
    assert "db_path" not in TEAM.settings["agent"]["memory"]


@pytest.mark.parametrize("key", ["tools", "settings", "standing_instructions", "duties"])
@pytest.mark.parametrize("arm", ["O", "S"])
def test_an_arm_cannot_be_given_tools_settings_or_instructions_of_its_own(
    arm: str, key: str
) -> None:
    with pytest.raises(TeamError, match=f"arms.{arm}: does not know '{key}'"):
        _read(_with(("arms", arm, key), ["shell_exec"]))


@pytest.mark.parametrize(
    "key", ["tools", "permissions", "standing_instructions", "persona", "goals"]
)
@pytest.mark.parametrize("arm", ["O", "S"])
def test_an_agent_cannot_be_given_anything_of_its_own(arm: str, key: str) -> None:
    with pytest.raises(TeamError, match=f"does not know '{key}'"):
        _read(_with(("arms", arm, "agents", 0, key), ["shell_exec"]))


def test_the_page_quotes_each_duty_word_for_word() -> None:
    page = (REPO / "docs" / "experiments" / "EXP-002-team.md").read_text(encoding="utf-8")
    for duty in TEAM.duties:
        assert f"| {duty.role} | {duty.words} |" in page


def test_the_duties_speak_of_nothing_only_one_arm_has() -> None:
    only_in_s = re.compile(
        r"\b(team\w*|discuss\w*|chairs?|colleagues?|members?|agents?|channels?|votes?)\b", re.I
    )
    for duty in TEAM.duties:
        assert only_in_s.findall(duty.words) == []


# ── The settings, as the pre-registration states them ──────────────────

# Every setting, by its place in ``team.yaml``, with the value the
# pre-registration's section 2 states. Where the pre-registration leaves a
# value open, docs/experiments/EXP-002-team.md says so and why.
_SONNET = {"provider": "anthropic", "model": "claude-sonnet-5-5"}
_FILES = [f"{WORKSPACE}/**"]
SETTINGS: dict[str, Any] = {
    "models": {
        "quality": {**_SONNET, "provider_config": {"effort": "low", "prompt_cache": True}},
        "fast": {**_SONNET, "provider_config": {"thinking": "between_tools"}},
        "summarizer": {**_SONNET, "provider_config": {"thinking": "between_tools"}},
    },
    "agent": {
        "type": "persona",
        "model": "quality",
        "tools": ["file_read", "file_write"],
        "permissions": {
            "filesystem": {"read": _FILES, "write": _FILES},
            "memory": {"read": True, "write": True},
        },
        "conversation_window": {"enabled": True, "max_turns": 200, "max_tokens": 32000},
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
LEAD, PLANNER, TREASURER, CHECKER = (agent.id for agent in S_AGENTS)
CHANNELS: dict[str, Any] = {
    "O": {
        "classification": "internal",
        "reasoning": {"mode": "off"},
        "autonomous": {"enabled": False},
        "members": [
            {"id": "operator", "respond": "observer"},
            {"id": O_AGENT.id, "respond": "always"},
        ],
    },
    "S": {
        "classification": "internal",
        "reasoning": {"mode": "bid"},
        "autonomous": {
            "enabled": True,
            "agenda": [],
            "goal": "Answer the operator's latest message.",
            "convener": CHECKER,
            "max_rounds": 8,
        },
        "escalation_chair_id": LEAD,
        "end_vote_threshold": 4,
        "end_vote_window": 8,
        "max_cascade_depth": 5,
        "interaction_budget_tokens": 2_000_000,
        "floor_turn_timeout_seconds": 120,
        "members": [
            {"id": "operator", "respond": "observer"},
            {"id": LEAD, "respond": "chair"},
            {"id": PLANNER, "respond": "participant"},
            {"id": TREASURER, "respond": "participant"},
            {"id": CHECKER, "respond": "participant"},
        ],
    },
}


@pytest.mark.parametrize("block", SETTINGS)
def test_a_block_of_settings_is_as_the_pre_registration_states_it(block: str) -> None:
    assert TEAM.settings[block] == SETTINGS[block]


def test_there_is_no_other_block_of_settings() -> None:
    assert list(TEAM.settings) == list(SETTINGS)


@pytest.mark.parametrize("arm", ["O", "S"])
def test_an_arms_channel_is_as_the_pre_registration_states_it(arm: str) -> None:
    assert TEAM.arms[arm].channel == CHANNELS[arm]


# ── The reader refuses a setting that is missing, unknown or different ─


def _paths(node: Any, path: Path_) -> Iterator[tuple[Path_, Any]]:
    """Every place below *path*, with what stands there: mappings, lists and values."""
    items = node.items() if isinstance(node, dict) else enumerate(node)
    for key, value in items:
        yield (*path, key), value
        if isinstance(value, dict | list):
            yield from _paths(value, (*path, key))


ROOTS: tuple[Path_, ...] = (("settings",), ("arms", "O", "channel"), ("arms", "S", "channel"))
PLACES = [place for root in ROOTS for place in _paths(_at(DATA, root), root)]
MAPPINGS = [(root, {}) for root in ROOTS] + [p for p in PLACES if isinstance(p[1], dict)]


def _name(value: Any) -> str | None:
    return ".".join(map(str, value)) if isinstance(value, tuple) else None


def _other(value: Any) -> Any:
    """A value of the same kind that is not this one."""
    if isinstance(value, bool):
        return not value
    if isinstance(value, dict):
        return {}
    if isinstance(value, list):
        return [*value, "another"]
    return value + (" x" if isinstance(value, str) else 1)


def _said(path: Path_) -> str:
    """The start of the reader's error about a place: an item of a list counts from 1."""
    steps = [f"[{step + 1}]" if isinstance(step, int) else f".{step}" for step in path]
    return re.escape(f"team.yaml: {''.join(steps).removeprefix('.')}: ")


@pytest.mark.parametrize("path", [path for path, _ in PLACES], ids=_name)
def test_a_missing_setting_is_refused(path: Path_) -> None:
    with pytest.raises(TeamError, match=_said(path[:-1])):
        _read(_without(path))


@pytest.mark.parametrize(("path", "value"), PLACES, ids=_name)
def test_a_different_setting_is_refused(path: Path_, value: Any) -> None:
    with pytest.raises(TeamError, match=_said(path)):
        _read(_with(path, _other(value)))


@pytest.mark.parametrize("path", [path for path, _ in MAPPINGS], ids=_name)
def test_an_unknown_setting_is_refused(path: Path_) -> None:
    with pytest.raises(TeamError, match=f"{_said(path)}does not know 'surprise'"):
        _read(_with((*path, "surprise"), 1))


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("arms", "S", "channel", "autonomous", "enabled"), 1),
        (("settings", "spending_limits", "global", "max_daily_usd"), False),
        (("settings", "session", "ends_after_seconds"), 7200.0),
        (("settings", "memory_budget", "tokens"), "1500"),
        (("settings", "agent", "autonomy", "timers"), None),
    ],
    ids=_name,
)
def test_a_value_of_another_kind_is_refused_though_it_looks_the_same(
    path: Path_, value: Any
) -> None:
    with pytest.raises(TeamError, match=f"{_said(path)}must be"):
        _read(_with(path, value))


# ── The reader refuses an arm with other agents or duties ──────────────


@pytest.mark.parametrize("path", [("arms",), ("duties",), ("settings",)], ids=_name)
def test_a_part_of_the_file_that_is_missing_is_refused(path: Path_) -> None:
    with pytest.raises(TeamError, match=str(path[0])):
        _read(_without(path))


@pytest.mark.parametrize("wrong", [["a", "b"], "a", None, 7])
@pytest.mark.parametrize(
    "path",
    [("arms",), ("arms", "S"), ("arms", "S", "agents", 1), ("duties",), ("duties", "lead")],
    ids=_name,
)
def test_a_part_of_the_file_that_is_not_a_mapping_is_refused(path: Path_, wrong: Any) -> None:
    with pytest.raises(TeamError, match=f"{_said(path)}must be a mapping"):
        _read(_with(path, wrong))


@pytest.mark.parametrize("text", ["", "a", "- a", "7"])
def test_a_file_that_is_not_a_mapping_is_refused(text: str) -> None:
    with pytest.raises(TeamError, match="the file: must be a mapping"):
        read_team(text)


@pytest.mark.parametrize("value", ["[" * 3000 + "]" * 3000, "9" * 5000], ids=["nested", "long"])
def test_a_file_python_cannot_take_in_is_refused(value: str) -> None:
    with pytest.raises(TeamError, match="team.yaml: "):
        read_team(f"workspace: {value}\n")


def test_a_file_that_is_not_utf_8_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "team.yaml"
    path.write_bytes(b"workspace: caf\xe9\n")
    with pytest.raises(TeamError, match="team.yaml: "):
        load_team(path)


@pytest.mark.parametrize("arm", ["O", "S"])
def test_a_missing_arm_is_refused(arm: str) -> None:
    with pytest.raises(TeamError, match=f"arms: needs '{arm}'"):
        _read(_without(("arms", arm)))


def test_an_unknown_arm_is_refused() -> None:
    with pytest.raises(TeamError, match="'D'"):
        _read(_with(("arms", "D"), DATA["arms"]["S"]))


@pytest.mark.parametrize("key", ["agents", "channel"])
def test_an_arm_without_its_agents_or_its_channel_is_refused(key: str) -> None:
    with pytest.raises(TeamError, match=key):
        _read(_without(("arms", "S", key)))


@pytest.mark.parametrize("key", ["id", "name", "duties"])
def test_an_agent_without_an_id_a_name_or_duties_is_refused(key: str) -> None:
    with pytest.raises(TeamError, match=key):
        _read(_without(("arms", "S", "agents", 1, key)))


@pytest.mark.parametrize("wrong", ["Flux-Seal", "flux_seal", "-seal", "f", "flux-seal\n", 7])
def test_an_id_that_breaks_the_repositorys_rule_is_refused(wrong: Any) -> None:
    with pytest.raises(TeamError, match="'id' must be lower-case words"):
        _read(_with(("arms", "S", "agents", 2, "id"), wrong))


def test_a_name_that_is_not_the_ids_words_is_refused() -> None:
    with pytest.raises(TeamError, match="'name' must be the id's words"):
        _read(_with(("arms", "S", "agents", 2, "name"), "Ines Okafor"))


def test_two_agents_with_one_id_are_refused_even_in_different_arms() -> None:
    data = copy.deepcopy(DATA)
    taken = S_AGENTS[2]
    data["arms"]["O"]["agents"][0].update(id=taken.id, name=taken.name)
    data["arms"]["O"]["channel"]["members"][1]["id"] = taken.id
    with pytest.raises(TeamError, match="twice"):
        _read(data)


@pytest.mark.parametrize(
    ("arm", "duties"),
    [
        ("O", [["lead", "planner", "treasurer"]]),
        ("O", [["planner", "lead", "treasurer", "checker"]]),
        ("O", [["lead", "planner", "treasurer", "checker", "checker"]]),
        ("S", [["lead"], ["planner"], ["treasurer"], ["treasurer"]]),
        ("S", [["lead"], ["planner"], ["treasurer"], ["treasurer", "checker"]]),
        ("S", [["planner"], ["lead"], ["treasurer"], ["checker"]]),
        ("S", [["lead"], ["planner"], ["treasurer"], ["cook"]]),
        ("S", [["lead"], ["planner"], ["treasurer"], "checker"]),
    ],
)
def test_an_arm_whose_agents_share_the_duties_another_way_is_refused(
    arm: str, duties: list[Any]
) -> None:
    data = copy.deepcopy(DATA)
    for agent, given in zip(data["arms"][arm]["agents"], duties, strict=True):
        agent["duties"] = given
    with pytest.raises(TeamError, match="duties"):
        _read(data)


def test_an_arm_with_an_agent_too_many_is_refused() -> None:
    data = copy.deepcopy(DATA)
    data["arms"]["O"]["agents"].append(
        {"id": "jade-otter", "name": "Jade Otter", "duties": ["lead"]}
    )
    with pytest.raises(TeamError, match="agents"):
        _read(data)


def test_an_arm_with_an_agent_too_few_is_refused() -> None:
    with pytest.raises(TeamError, match="agents"):
        _read(_without(("arms", "S", "agents", 3)))


@pytest.mark.parametrize("duty", ["lead", "planner", "treasurer", "checker"])
def test_a_missing_duty_is_refused(duty: str) -> None:
    with pytest.raises(TeamError, match=duty):
        _read(_without(("duties", duty)))


def test_an_unknown_duty_is_refused() -> None:
    with pytest.raises(TeamError, match="cook"):
        _read(_with(("duties", "cook"), DATA["duties"]["lead"]))


@pytest.mark.parametrize("key", ["role", "words"])
@pytest.mark.parametrize("wrong", ["", "  ", 7, None])
def test_a_duty_without_words_is_refused(key: str, wrong: Any) -> None:
    with pytest.raises(TeamError, match=f"planner.*{key}"):
        _read(_with(("duties", "planner", key), wrong))


def test_a_role_that_is_not_the_dutys_name_is_refused() -> None:
    with pytest.raises(TeamError, match="Planner"):
        _read(_with(("duties", "planner", "role"), "Cook"))


# ── The product knows these settings ───────────────────────────────────


def _shipped(name: str) -> dict[str, Any]:
    loaded: dict[str, Any] = yaml.safe_load((REPO / "config" / name).read_text(encoding="utf-8"))
    return loaded


def test_the_products_schemas_accept_the_agents_channels_models_and_limits(tmp_path: Path) -> None:
    """The check ``make validate`` makes. The other settings have no schema."""
    optimization = _shipped("optimization.yaml")
    prices = {"input_per_1m_tokens": 2.0, "output_per_1m_tokens": 10.0}
    optimization["models"]["aliases"] = {
        alias: {**entry, **prices} for alias, entry in TEAM.settings["models"].items()
    }
    optimization["cost"]["budgets"] = copy.deepcopy(TEAM.settings["spending_limits"])
    optimization["memory_budget"] = TEAM.settings["memory_budget"]
    written = {
        "agents.yaml": {
            "schema_version": _shipped("agents.yaml")["schema_version"],
            "agents": [TEAM.entry(agent) for agent in AGENTS],
        },
        "channels.yaml": {
            "channels": [
                {"name": f"week-1-{key.lower()}", **arm.channel} for key, arm in TEAM.arms.items()
            ]
        },
        "optimization.yaml": optimization,
    }
    config = tmp_path / "config"
    config.mkdir()
    for name, data in written.items():
        (config / name).write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    ok, errors, checked = validate_config_dir(
        str(config), str(REPO / "schemas"), workflow_dir=str(tmp_path)
    )
    assert (ok, errors, checked) == (True, [], 3)


@pytest.mark.parametrize("mode", ["read", "write"])
@pytest.mark.parametrize(
    ("path", "allowed"),
    [
        (f"{WORKSPACE}/plan.md", True),
        (f"{WORKSPACE}/notes/week-1.md", True),
        (f"{WORKSPACE}/../plan.md", False),
        (f"{WORKSPACE}-2/plan.md", False),
        ("/Users/Shared/plan.md", False),
        ("/etc/hosts", False),
    ],
)
def test_the_file_permissions_allow_the_workspace_and_nothing_else(
    path: str, allowed: bool, mode: str
) -> None:
    files = TEAM.settings["agent"]["permissions"]["filesystem"]
    sandbox = PathValidator(files["read"], files["write"])
    if allowed:
        assert sandbox.validate(path, mode)
    else:
        with pytest.raises(PermissionError):
            sandbox.validate(path, mode)


def test_an_agent_may_use_its_files_and_its_notes_and_nothing_else() -> None:
    gate = PermissionGate(TEAM.settings["agent"]["permissions"])
    assert {name for name in GRANTABLE_PERMISSIONS if gate.check(name)} == {
        "filesystem:read",
        "filesystem:write",
        "memory:read",
        "memory:write",
    }


def test_the_permissions_left_out_are_the_three_the_pre_registration_rules_out() -> None:
    """A new permission in the product fails here, so that someone decides on it.

    The pre-registration gives both arms the commitment tools if the build has
    them: if theirs arrive before the last practice run, add them to
    ``settings.agent`` and ``settings.py``. After it the arms run without them
    and the settings stay as they are: add them to the set below, as for any other.
    """
    gate = PermissionGate(TEAM.settings["agent"]["permissions"])
    assert {name for name in GRANTABLE_PERMISSIONS if not gate.check(name)} == {
        "shell:exec",
        "network:http",
        "channels:recall",
    }


def test_the_turn_limits_left_as_shipped_are_what_ships() -> None:
    limits = TEAM.settings["as_shipped"]
    assert limits["model_calls_a_turn"] == action_loop._PERSONA_DEFAULT_MAX_LLM_CALLS
    assert limits["tokens_a_reply"] == action_loop._PERSONA_DEFAULT_MAX_TOKENS
    assert limits["seconds_a_turn"] == _LLMPersonaAgent._DEFAULT_EVENT_TIMEOUT


@pytest.mark.parametrize(
    ("setting", "file", "written"),
    [
        (
            "seconds_for_the_closing_summary",
            "synthesis_close.go",
            "const defaultSynthesisReplyTimeout = {} * time.Second\n",
        ),
        (
            "idle_close_after_seconds",
            "config.go",
            "const DefaultInteractionIdleTimeoutSeconds = {}\n",
        ),
    ],
)
def test_the_orchestrators_waits_left_as_shipped_are_what_ships(
    setting: str, file: str, written: str
) -> None:
    source = (REPO / "internal" / "channels" / file).read_text(encoding="utf-8")
    assert written.format(TEAM.settings["as_shipped"][setting]) in source


def test_no_shipped_fleet_setting_gives_arm_o_a_limit_the_channel_does_not_state() -> None:
    fleet = _shipped("channels.yaml")
    assert fleet["default_interaction_budget_tokens"] == 0
    assert fleet["default_max_replies_per_participant"] == 0
    assert "default_interaction_idle_timeout_seconds" not in fleet


def test_the_memory_settings_are_the_shipped_ones() -> None:
    memory = TEAM.settings["agent"]["memory"]
    assert TEAM.settings["memory_budget"]["tokens"] == memory_budget.MEMORY_BUDGET_TOKENS
    assert memory["episodic"]["cross_room"] == resolve_episodic_cross_room({})
    assert memory["facts"]["cross_room"] == resolve_facts_cross_room({})
    assert memory["egress"]["audience"] == resolve_memory_audience({})
    personas = [a for a in _shipped("agents.yaml")["agents"] if a.get("type") == "persona"]
    notes = [p["memory"]["notes"] for p in personas if p["autonomy"]["level"] == "reactive"]
    assert notes
    assert all(memory["notes"] == shipped for shipped in notes)


def test_the_quality_alias_is_set_as_the_products_anthropic_demo_sets_it() -> None:
    demo = REPO / "config" / "demo" / "anthropic" / "optimization.yaml"
    shipped = yaml.safe_load(demo.read_text(encoding="utf-8"))["models"]["aliases"]["quality"]
    ours = TEAM.settings["models"]["quality"]
    assert {key: shipped[key] for key in ours} == ours


def test_the_saved_state_put_back_is_what_an_agent_starts_with() -> None:
    reset = TEAM.settings["between_sessions"]["reset"]
    assert sorted(reset) == sorted(PersonaState().to_dict())
