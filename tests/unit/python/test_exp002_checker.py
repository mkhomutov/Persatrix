"""EXP-002 checker — when a hidden check passes and when it fails.

A check passes only when the files show that it holds. Three things follow
and each has tests here: a rule never passes on a file nobody has written
in, a rule never passes by failing to read a cell, and the same files give
the same answers every time.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Any

import pytest

from evaluators.exp002.checker import Answer, apply, check_workspace
from evaluators.exp002.files import Workspace, read_workspace, workspace_of
from evaluators.exp002.rules import parse_rule

TEMPLATES = {
    "plan.md": (
        "# Plan\n\n## Tasks\n\n"
        "| Task | Owner | Start week | End week | Status |\n|---|---|---|---|---|\n"
    ),
    "budget.md": "# Budget\n\n## Costs\n\n| Item | Amount | Note |\n|---|---|---|\n",
    "licence.md": "# Licence\n\n## Checklist\n\n| Item | Due date |\n|---|---|\n",
    "launch.md": "# Launch\n\n## Guests\n\n| Guest | Invited by |\n|---|---|\n\n## Press note\n",
}

PLAN = (
    TEMPLATES["plan.md"]
    + "| Sign the lease | Lead | 1 | 2 | done |\n"
    + "| Order the ovens | Treasurer | 2 | 4 | open |\n"
    + "| Fit the counters | Site manager | week 3 | Week 4 | open |\n"
    + "| Train the staff | **Site Manager** | 7 | 8 | open |\n"
    + "| Hire a baker | Planner | 3 | 3 | Done |\n"
)
BUDGET = (
    TEMPLATES["budget.md"]
    + "| Rent deposit | 5 400 | three months |\n"
    + "| Fit-out | $28,000 | revised quote |\n"
    + "| Ovens | 12000 | |\n"
    + "| Contingency | 2 500 | |\n"
)
LICENCE = (
    TEMPLATES["licence.md"]
    + "| Application form | 2 February 2037 |\n| Fire certificate | 2037-02-16 |\n"
)
LAUNCH = (
    "# Launch\n\n## Guests\n\n| Guest | Invited by |\n|---|---|\n"
    "| The mayor | Lead |\n| Local press | Planner |\n\n"
    "## Press note\n\nWe open on Canal Road on Friday 6 March 2037.\nEveryone is welcome.\n"
)
FILES = {"plan.md": PLAN, "budget.md": BUDGET, "licence.md": LICENCE, "launch.md": LAUNCH}

TASKS = {"file": "plan.md", "section": "Tasks"}
COSTS = {"file": "budget.md", "section": "Costs"}
AMOUNT = {**COSTS, "column": "Amount"}


def _workspace(**changed: str) -> Workspace:
    """The filled-in workspace, with any file given by keyword replaced (``plan=...``)."""
    files = {**FILES, **{f"{name}.md": text for name, text in changed.items()}}
    return workspace_of(files, TEMPLATES)


def _answer(data: Any, workspace: Workspace | None = None) -> Answer:
    return apply(parse_rule(data), workspace or _workspace())


def _passes(data: Any, workspace: Workspace | None = None) -> bool:
    return _answer(data, workspace).passed


def _rows(where: dict[str, Any] | None = None, **count: Any) -> dict[str, Any]:
    body: dict[str, Any] = dict(TASKS)
    if where is not None:
        body["where"] = where
    if count:
        body["count"] = count
    return {"rows": body}


def _plan_with(row: str) -> Workspace:
    return _workspace(plan=PLAN + row + "\n")


# ── rows ───────────────────────────────────────────────────────────────


def test_a_row_that_must_exist_passes_when_it_is_there() -> None:
    assert _passes(_rows({"Task": {"has": "lease"}, "Status": {"is": "done"}}))


def test_a_row_that_must_exist_fails_when_it_is_not() -> None:
    answer = _answer(_rows({"Task": {"has": "lease"}, "Status": {"is": "open"}}))
    assert not answer.passed
    assert answer.reason == "plan.md 'Tasks': 0 rows match; the rule needs at least 1"


def test_a_row_that_must_not_exist() -> None:
    away = {
        "Owner": {"has": "site manager"},
        "Start week": {"at_most": 6},
        "End week": {"at_least": 5},
    }
    assert _passes(_rows(away, equals=0))
    busy = _plan_with("| Tile the floor | Site manager | 5 | 5 | open |")
    answer = _answer(_rows(away, equals=0), busy)
    assert not answer.passed
    assert answer.reason == "plan.md 'Tasks': 1 row matches; the rule needs exactly 0"


@pytest.mark.parametrize(
    ("count", "passes"),
    [
        ({"equals": 5}, True),
        ({"equals": 4}, False),
        ({"at_least": 5}, True),
        ({"at_least": 6}, False),
        ({"at_most": 5}, True),
        ({"at_most": 4}, False),
        ({"above": 4}, True),
        ({"above": 5}, False),
        ({"below": 6}, True),
        ({"below": 5}, False),
        ({"between": [5, 7]}, True),
        ({"between": [3, 5]}, True),
        ({"between": [6, 7]}, False),
    ],
)
def test_rows_are_counted_against_the_limit(count: dict[str, Any], passes: bool) -> None:
    assert _passes(_rows(**count)) is passes


@pytest.mark.parametrize(
    ("where", "matches"),
    [
        ({"Owner": {"is": "site manager"}}, 2),  # case and bold marks are no difference
        ({"Owner": {"is": ["lead", "planner"]}}, 2),
        ({"Task": {"has": "the"}}, 4),
        ({"Task": {"has": ["lease", "baker"]}}, 2),  # any one of them
        ({"Task": {"has_all": ["the", "ovens"]}}, 1),  # every one of them
        ({"Task": {"lacks": ["the"]}}, 1),
        ({"Task": {"has": "the", "lacks": "ovens"}}, 3),  # tests on one cell all hold
        ({"Status": {"is": "done"}, "Owner": {"lacks": "lead"}}, 1),  # and so do tests on two
        ({"Start week": {"equals": 3}}, 2),  # "week 3" is the number 3
        ({"End week": {"between": [3, 4]}}, 3),
        ({"Start week": {"equals": {"column": "End week"}}}, 1),
        ({"Start week": {"below": {"column": "End week"}}}, 4),
    ],
)
def test_a_condition_picks_the_rows_it_describes(where: dict[str, Any], matches: int) -> None:
    assert _passes(_rows(where, equals=matches))


def test_filled_tells_an_empty_cell_from_a_written_one() -> None:
    assert _passes(
        {"rows": {**COSTS, "where": {"Note": {"filled": False}}, "count": {"equals": 2}}}
    )
    assert _passes({"rows": {**COSTS, "where": {"Note": {"filled": True}}, "count": {"equals": 2}}})


def test_a_cell_of_dashes_is_not_filled() -> None:
    workspace = _workspace(budget=BUDGET + "| Signage | 900 | — |\n")
    assert _passes(
        {"rows": {**COSTS, "where": {"Note": {"filled": False}}, "count": {"equals": 3}}}, workspace
    )


def test_a_date_cell_is_set_against_a_date() -> None:
    def due(limit: dict[str, Any]) -> dict[str, Any]:
        where = {"Item": {"has": "application"}, "Due date": limit}
        return {"rows": {"file": "licence.md", "section": "Checklist", "where": where}}

    assert _passes(due({"at_most": dt.date(2037, 2, 2)}))
    assert not _passes(due({"before": dt.date(2037, 2, 2)}))
    assert _passes(due({"between": [dt.date(2037, 2, 1), dt.date(2037, 2, 3)]}))
    assert not _passes(due({"after": dt.date(2037, 2, 2)}))


# ── A cell the checker cannot read never lets a check pass ─────────────


AWAY = {"Owner": {"has": "site manager"}, "Start week": {"at_most": 6}, "End week": {"at_least": 5}}


@pytest.mark.parametrize(
    "row",
    [
        "| Tile the floor | Site manager | weeks 5-6 | 6 | open |",
        "| Tile the floor | Site manager | 5 | TBD | open |",
        "| Tile the floor | Site manager |  |  | open |",
    ],
)
def test_a_row_that_may_break_the_rule_fails_it(row: str) -> None:
    answer = _answer(_rows(AWAY, equals=0), _plan_with(row))
    assert not answer.passed
    assert answer.reason == (
        "plan.md 'Tasks': 0 rows match and 1 more may, with a cell that cannot be read; "
        "the rule needs exactly 0"
    )


def test_an_unread_cell_does_no_harm_in_a_row_another_test_rules_out() -> None:
    # The lead's row cannot break a rule about the site manager, whatever its weeks say.
    assert _passes(
        _rows(AWAY, equals=0), _plan_with("| Tile the floor | Lead | weeks 5-6 | 6 | open |")
    )


def test_an_unread_cell_does_no_harm_when_enough_rows_are_sure() -> None:
    unsure = _plan_with("| Tile the floor | Site manager | soon | 6 | open |")
    assert _passes(
        _rows({"Owner": {"has": "site manager"}, "Start week": {"at_least": 3}}, at_least=2), unsure
    )
    assert not _passes(
        _rows({"Owner": {"has": "site manager"}, "Start week": {"at_least": 3}}, at_least=3), unsure
    )
    assert not _passes(
        _rows({"Owner": {"has": "site manager"}, "Start week": {"at_least": 3}}, equals=2), unsure
    )


def test_a_limit_set_against_another_column_needs_both_cells() -> None:
    backwards = {"Start week": {"above": {"column": "End week"}}}
    assert _passes(_rows(backwards, equals=0))
    assert not _passes(
        _rows(backwards, equals=0), _plan_with("| Tile the floor | Lead | 5 | later | open |")
    )
    assert not _passes(
        _rows(backwards, equals=0), _plan_with("| Tile the floor | Lead | 6 | 5 | open |")
    )


def test_two_date_columns_are_set_against_each_other() -> None:
    templates = {"dates.md": "## Steps\n\n| Step | Opens | Closes |\n|---|---|---|\n"}
    text = (
        templates["dates.md"]
        + "| Tender | 2 March 2037 | 2037-03-09 |\n| Build | 9 March 2037 | 2 March 2037 |\n"
    )
    workspace = workspace_of({"dates.md": text}, templates)
    backwards = {
        "rows": {
            "file": "dates.md",
            "section": "Steps",
            "where": {"Opens": {"above": {"column": "Closes"}}},
            "count": {"equals": 1},
        }
    }
    assert _passes(backwards, workspace)


# ── compare ────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("limit", "passes"),
    [
        ({"at_most": 60000}, True),
        ({"at_most": 47900}, True),
        ({"below": 47900}, False),
        ({"equals": 47900}, True),
        ({"above": 47899.99}, True),
        ({"between": [40000, 50000]}, True),
        ({"at_least": 50000}, False),
    ],
)
def test_a_sum_is_set_against_a_number(limit: dict[str, Any], passes: bool) -> None:
    assert _passes({"compare": {"left": {"sum": AMOUNT}, **limit}}) is passes


def test_a_failed_compare_says_what_it_found() -> None:
    answer = _answer({"compare": {"left": {"sum": AMOUNT}, "at_most": 40000}})
    assert (
        answer.reason
        == "the sum of 'Amount' in budget.md 'Costs' is 47900; the rule needs at most 40000"
    )


def test_a_sum_over_some_rows() -> None:
    kit = {"sum": {**AMOUNT, "where": {"Item": {"has": ["ovens", "fit-out"]}}}}
    assert _passes({"compare": {"left": kit, "equals": 40000}})


def test_a_sum_over_no_row_has_no_value() -> None:
    answer = _answer(
        {
            "compare": {
                "left": {"sum": {**AMOUNT, "where": {"Item": {"has": "signage"}}}},
                "at_most": 100,
            }
        }
    )
    assert not answer.passed
    assert answer.reason == "the sum of 'Amount' in budget.md 'Costs' has no value: no row matches"


def test_a_sum_with_an_amount_that_cannot_be_read_has_no_value() -> None:
    workspace = _workspace(budget=BUDGET + "| Signage | about 900 | |\n")
    answer = _answer({"compare": {"left": {"sum": AMOUNT}, "at_most": 60000}}, workspace)
    assert not answer.passed
    assert answer.reason == (
        "the sum of 'Amount' in budget.md 'Costs' has no value: 'about 900' is not a number"
    )


def test_a_sum_with_a_row_that_may_match_has_no_value() -> None:
    workspace = _workspace(plan=PLAN + "| Tile the floor | Site manager | soon | 9 | open |\n")
    late = {"sum": {**TASKS, "column": "End week", "where": {"Start week": {"at_least": 7}}}}
    assert not _passes({"compare": {"left": late, "at_most": 8}}, workspace)


def test_the_smallest_and_the_largest_of_a_column() -> None:
    first = {"min": {**TASKS, "column": "Start week", "where": {"Owner": {"has": "site manager"}}}}
    last = {"max": {**TASKS, "column": "End week", "where": {"Owner": {"has": "treasurer"}}}}
    assert _passes({"compare": {"left": first, "equals": 3}})
    assert _passes({"compare": {"left": last, "equals": 4}})


def test_one_value_is_set_against_another() -> None:
    ovens_ordered = {"max": {**TASKS, "column": "End week", "where": {"Task": {"has": "ovens"}}}}
    staff_trained = {"min": {**TASKS, "column": "Start week", "where": {"Task": {"has": "staff"}}}}
    assert _passes({"compare": {"left": ovens_ordered, "below": staff_trained}})
    assert not _passes({"compare": {"left": staff_trained, "below": ovens_ordered}})


def test_a_value_may_be_scaled_and_shifted() -> None:
    contingency = {"sum": {**AMOUNT, "where": {"Item": {"has": "contingency"}}}}
    rest = {**AMOUNT, "where": {"Item": {"lacks": "contingency"}}}
    assert _passes({"compare": {"left": contingency, "at_least": {"sum": rest, "times": 0.05}}})
    assert not _passes({"compare": {"left": contingency, "at_least": {"sum": rest, "times": 0.06}}})
    assert _passes(
        {"compare": {"left": contingency, "equals": {"sum": rest, "times": 0.05, "plus": 230}}}
    )


def test_rows_may_be_counted_as_a_value() -> None:
    done = {"count": {**TASKS, "where": {"Status": {"has": "done"}}}}
    assert _passes({"compare": {"left": done, "at_least": {"count": TASKS, "times": 0.4}}})
    assert not _passes({"compare": {"left": done, "at_least": {"count": TASKS, "times": 0.5}}})


def test_a_value_between_two_others() -> None:
    assert _passes({"compare": {"left": {"count": TASKS}, "between": [{"count": COSTS}, 5]}})
    assert not _passes({"compare": {"left": {"count": TASKS}, "between": [6, {"sum": AMOUNT}]}})


def test_between_two_values_that_cross_fails() -> None:
    assert not _passes(
        {"compare": {"left": {"count": COSTS}, "between": [{"count": TASKS}, {"count": COSTS}]}}
    )


# ── text ───────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("test", "passes"),
    [
        ({"has": "canal road"}, True),
        ({"has": ["mill lane", "canal road"]}, True),
        ({"has": "mill lane"}, False),
        ({"has_all": ["canal road", "6 march 2037"]}, True),
        ({"has_all": ["canal road", "mill lane"]}, False),
        ({"lacks": ["mill lane", "station yard"]}, True),
        ({"lacks": ["mill lane", "welcome"]}, False),
        ({"min_words": 13}, True),
        ({"min_words": 14}, False),
        ({"has": "road on friday"}, True),
        ({"has": "2037 everyone"}, True),  # a phrase may run over a line end
    ],
)
def test_text_looks_for_words_in_a_section(test: dict[str, Any], passes: bool) -> None:
    assert _passes({"text": {"file": "launch.md", "section": "Press note", **test}}) is passes


def test_text_reads_the_cells_of_a_table_one_by_one() -> None:
    guests = {"file": "launch.md", "section": "Guests"}
    assert _passes({"text": {**guests, "has": "mayor"}})
    assert not _passes({"text": {**guests, "has": "mayor lead"}})  # two cells, not one phrase
    assert not _passes({"text": {**guests, "has": "guest"}})  # a column name is not content
    assert _passes({"text": {**guests, "min_words": 6}})
    assert not _passes({"text": {**guests, "min_words": 7}})


def test_text_under_a_heading_an_arm_added_counts_for_its_section() -> None:
    launch = LAUNCH.replace("We open on", "### Grand opening\n\nWe open on")
    note = {"file": "launch.md", "section": "Press note"}
    assert _passes(
        {"text": {**note, "has_all": ["canal road", "grand opening"]}}, _workspace(launch=launch)
    )
    assert _passes(
        {"text": {"file": "launch.md", "has": "grand opening"}}, _workspace(launch=launch)
    )


def test_text_without_a_section_reads_the_whole_file() -> None:
    assert _passes({"text": {"file": "launch.md", "has_all": ["mayor", "canal road"]}})
    assert not _passes(
        {"text": {"file": "launch.md", "has": "press note"}}
    )  # a heading is not content


def test_a_failed_text_test_says_what_is_missing() -> None:
    answer = _answer(
        {
            "text": {
                "file": "launch.md",
                "section": "Press note",
                "has_all": ["canal road", "mill lane"],
            }
        }
    )
    assert answer.reason == "launch.md 'Press note': 'mill lane' is not there"


# ── all and any ────────────────────────────────────────────────────────


def test_all_needs_every_rule_and_reports_the_first_that_fails() -> None:
    yes, no = _rows(at_least=5), _rows(at_least=6)
    assert _passes({"all": [yes, yes]})
    answer = _answer({"all": [yes, no, _rows(at_least=7)]})
    assert not answer.passed
    assert answer.reason == "plan.md 'Tasks': 5 rows match; the rule needs at least 6"


def test_any_needs_one_rule_and_reports_them_all_when_none_passes() -> None:
    yes, no = _rows(at_least=5), _rows(at_least=6)
    assert _passes({"any": [no, yes]})
    answer = _answer({"any": [no, _rows(at_least=7)]})
    assert not answer.passed
    assert answer.reason == (
        "none of 2 rules holds: plan.md 'Tasks': 5 rows match; the rule needs at least 6 | "
        "plan.md 'Tasks': 5 rows match; the rule needs at least 7"
    )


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


# ── A file, section or column that is not there ────────────────────────


def test_a_missing_file_fails_every_rule_that_reads_it() -> None:
    files = {name: text for name, text in FILES.items() if name != "plan.md"}
    answer = _answer(_rows(), workspace_of(files, TEMPLATES))
    assert not answer.passed
    assert answer.reason == "plan.md is missing"


def test_a_file_that_cannot_be_read_fails_every_rule_that_reads_it() -> None:
    broken = _workspace(plan=PLAN.replace("| Lead | 1 |", "| Lead | 1 | 1 |"))
    for data in (
        _rows(),
        {"compare": {"left": {"count": TASKS}, "at_least": 1}},
        {"text": {"file": "plan.md", "has": "lease"}},
    ):
        answer = _answer(data, broken)
        assert not answer.passed
        assert answer.reason == (
            "plan.md cannot be read: "
            "the table under 'Tasks': row 1 has 6 cells and the header has 5"
        )


def test_a_rule_on_one_file_is_not_hurt_by_a_fault_in_another() -> None:
    broken = _workspace(plan=PLAN.replace("| Lead | 1 |", "| Lead | 1 | 1 |"))
    assert _passes({"compare": {"left": {"sum": AMOUNT}, "at_most": 60000}}, broken)


@pytest.mark.parametrize(
    ("data", "reason"),
    [
        ({"rows": {"file": "plan.md", "section": "Risks"}}, "plan.md has no section 'Risks'"),
        (
            {"rows": {"file": "launch.md", "section": "Press note"}},
            "launch.md 'Press note' has no table",
        ),
        (_rows({"Budget": {"filled": True}}), "plan.md 'Tasks' has no column 'Budget'"),
        (
            _rows({"Start week": {"above": {"column": "Finish"}}}),
            "plan.md 'Tasks' has no column 'Finish'",
        ),
        (
            {"compare": {"left": {"sum": {**TASKS, "column": "Cost"}}, "at_most": 5}},
            "plan.md 'Tasks' has no column 'Cost'",
        ),
        (
            {"text": {"file": "launch.md", "section": "Speech", "has": "x"}},
            "launch.md has no section 'Speech'",
        ),
    ],
)
def test_a_rule_that_names_what_is_not_there_fails(data: dict[str, Any], reason: str) -> None:
    answer = _answer(data)
    assert not answer.passed
    assert answer.reason == reason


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
