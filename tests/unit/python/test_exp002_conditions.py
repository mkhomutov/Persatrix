"""EXP-002 checker — the pre-registration's conditions 2 and 3, as far as a test can show them.

Condition 2: no hidden check passes on the templates alone. Every kind of
rule is shown to pass on a filled-in workspace, and to fail on the
templates, on an empty folder and on workspaces that hold nothing more than
the templates do. Condition 3, its first half: the checker gives the same
answers, with the same reasons, each time it reads the same files.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from evaluators.exp002.checker import Answer, check_workspace
from evaluators.exp002.files import Workspace, read_workspace, workspace_of
from evaluators.exp002.rules import parse_rule

from ._exp002_test_helpers import (
    AMOUNT,
    BUDGET,
    COSTS,
    FILES,
    LAUNCH,
    TASKS,
    TEMPLATES,
)
from ._exp002_test_helpers import answer as _answer
from ._exp002_test_helpers import passes as _passes
from ._exp002_test_helpers import rows_rule as _rows
from ._exp002_test_helpers import workspace as _workspace

# ── Nothing passes on a file nobody has written in ─────────────────────

# One rule of every kind, the ones that ask for nothing among them. Each
# passes on the filled-in workspace above, so each can pass.
EVERY_KIND: list[dict[str, Any]] = [
    _rows(),
    _rows(at_most=9),
    _rows({"Owner": {"has": "nobody"}}, equals=0),
    _rows({"Owner": {"filled": False}}, equals=0),
    _rows({"Start week": {"above": {"column": "End week"}}}, equals=0),
    {"compare": {"left": {"sum": AMOUNT}, "at_most": 60000}},
    {"compare": {"left": {"count": TASKS}, "at_most": 9}},
    {"compare": {"left": {"count": {**TASKS, "where": {"Owner": {"has": "nobody"}}}}, "equals": 0}},
    {"compare": {"left": {"max": {**TASKS, "column": "End week"}}, "at_most": 8}},
    {"compare": {"left": {"min": {**TASKS, "column": "Start week"}}, "at_least": 1}},
    {"text": {"file": "launch.md", "section": "Press note", "lacks": "mill lane"}},
    {"text": {"file": "launch.md", "lacks": "mill lane"}},
    {"text": {"file": "launch.md", "section": "Guests", "lacks": "nobody"}},
    {"text": {"file": "launch.md", "section": "Press note", "min_words": 1}},
    {
        "any": [
            _rows({"Owner": {"has": "nobody"}}, equals=0),
            {"text": {"file": "launch.md", "lacks": "x"}},
        ]
    },
    {"all": [_rows(at_most=9), {"compare": {"left": {"count": COSTS}, "below": 9}}]},
]


@pytest.mark.parametrize("data", EVERY_KIND)
def test_every_kind_of_rule_can_pass(data: dict[str, Any]) -> None:
    assert _passes(data)


@pytest.mark.parametrize("data", EVERY_KIND)
def test_no_rule_passes_on_the_templates_alone(data: dict[str, Any]) -> None:
    assert not _passes(data, workspace_of(TEMPLATES, TEMPLATES))


@pytest.mark.parametrize("data", EVERY_KIND)
def test_no_rule_passes_on_an_empty_folder(data: dict[str, Any]) -> None:
    assert not _passes(data, workspace_of({}, TEMPLATES))


def test_a_table_with_no_rows_fails_a_rule_that_asks_for_none() -> None:
    answer = _answer(
        _rows({"Owner": {"has": "nobody"}}, equals=0), workspace_of(TEMPLATES, TEMPLATES)
    )
    assert answer.reason == "plan.md 'Tasks': the table has no rows"


def test_a_section_with_no_words_fails_a_rule_that_asks_for_none() -> None:
    rule = {"text": {"file": "launch.md", "section": "Press note", "lacks": "mill lane"}}
    assert (
        _answer(rule, workspace_of(TEMPLATES, TEMPLATES)).reason
        == "launch.md 'Press note': nothing is written"
    )


def test_a_row_of_empty_cells_is_not_a_row() -> None:
    padded = workspace_of(
        {**TEMPLATES, "plan.md": TEMPLATES["plan.md"] + "| | | | | |\n| — | — | — | — | — |\n"},
        TEMPLATES,
    )
    assert not _passes(_rows(), padded)
    assert not _passes(_rows({"Owner": {"has": "nobody"}}, equals=0), padded)


# ── The same files give the same answers ───────────────────────────────


RULES = {f"check-{number}": parse_rule(data) for number, data in enumerate(EVERY_KIND, start=1)}


def test_answers_come_in_the_order_of_the_rules() -> None:
    answers = check_workspace(_workspace(), RULES)
    assert list(answers) == list(RULES)
    assert all(answer == Answer(True, "") for answer in answers.values())


def test_two_readings_of_one_folder_give_the_same_answers(tmp_path: Path) -> None:
    first, second = tmp_path / "first", tmp_path / "second"
    for folder, names in ((first, sorted(FILES)), (second, sorted(FILES, reverse=True))):
        folder.mkdir()
        for name in names:  # written in another order the second time
            (folder / name).write_text(FILES[name], encoding="utf-8")
    one = check_workspace(read_workspace(first, TEMPLATES), RULES)
    again = check_workspace(read_workspace(first, TEMPLATES), RULES)
    other = check_workspace(read_workspace(second, TEMPLATES), RULES)
    assert one == again == other
    assert one == check_workspace(_workspace(), RULES)


def test_failing_answers_are_the_same_each_time() -> None:
    blank = workspace_of(TEMPLATES, TEMPLATES)
    assert check_workspace(blank, RULES) == check_workspace(blank, RULES)
    assert not any(answer.passed for answer in check_workspace(blank, RULES).values())


# Workspaces that hold nothing more than the templates do, in ways an agent
# might write them: each must pass no rule either.
def _each_table(add: Callable[[str], str], prose: str = "") -> Workspace:
    files = {}
    for name, text in TEMPLATES.items():
        lines = text.split("\n")
        for place in range(len(lines) - 1, 0, -1):
            if lines[place].startswith("|---"):
                lines.insert(place + 1, add(lines[place - 1]))
        files[name] = "\n".join(lines) + prose
    return workspace_of(files, TEMPLATES)


def _cells(header: str, cell: str) -> str:
    return "| " + " | ".join([cell] * (header.count("|") - 1)) + " |"


NEAR_TEMPLATES = {
    "placeholders": lambda: _each_table(lambda header: _cells(header, "TBD"), prose="\nTBD\n"),
    "a dash in each cell": lambda: _each_table(lambda header: _cells(header, "\u2014")),
    "a total row": lambda: _each_table(lambda header: _cells(header, "Total")),
    "the header twice": lambda: _each_table(
        lambda header: header + "\n" + header.replace("|", "|", 1)
    ),
}


@pytest.mark.parametrize("data", EVERY_KIND)
@pytest.mark.parametrize("near", sorted(NEAR_TEMPLATES))
def test_no_rule_passes_on_a_workspace_that_holds_nothing_more(
    near: str, data: dict[str, Any]
) -> None:
    assert not _passes(data, NEAR_TEMPLATES[near]())


def test_failing_answers_and_their_reasons_are_the_same_in_another_order(tmp_path: Path) -> None:
    files = {
        **FILES,
        "launch.md": LAUNCH.replace("Canal Road", "Mill Lane"),
        "budget.md": BUDGET.replace("12000", "about 12000"),
        "drafts/old.md": "# Old\n",
        "drafts/notes.md": "Ideas.\n",
    }
    folders = []
    for name, order in (("first", sorted(files)), ("second", sorted(files, reverse=True))):
        folder = tmp_path / name
        for file in order:
            (folder / file).parent.mkdir(parents=True, exist_ok=True)
            (folder / file).write_text(files[file], encoding="utf-8")
        folders.append(folder)
    one, other = (check_workspace(read_workspace(folder, TEMPLATES), RULES) for folder in folders)
    assert one == other
    assert [answer.reason for answer in one.values() if not answer.passed] == [
        "the sum of 'Amount' in budget.md 'Costs' has no value: 'about 12000' is not a number",
        "launch.md 'Press note': 'mill lane' is there",
        "launch.md: 'mill lane' is there",
    ]
