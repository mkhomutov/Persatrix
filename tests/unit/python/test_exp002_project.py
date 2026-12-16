"""EXP-002 project files — the reader refuses a file that breaks a rule of part 2, §1.

A project file holds the goal, each week's milestone and news, the
templates and the hidden checks. Its reader reads with the checker's strict
YAML reader and rule reader, and refuses a project the experiment could not
use: a check that names a file, section or column no template has, a week
with the wrong number of checks or news items, a kind of check whose weeks
do not fit what the pre-registration says, the wrong count of each kind in a
scored project, or a week whose scripted message is too long.
"""

from __future__ import annotations

from typing import Any

import pytest
import yaml

from evaluators.exp002.project import (
    SCRIPTED_MAX,
    Project,
    ProjectError,
    read_project,
)

TEMPLATES = {
    "plan.md": (
        "# Plan\n\n## Tasks\n\n| Task | Owner | Start week | End week |\n|---|---|---|---|\n"
        "\n## Notes\n"
    ),
    "budget.md": "# Budget\n\n## Costs\n\n| Item | Amount |\n|---|---|\n",
    "decisions.md": "# Decisions\n\n## Register\n\n| Week | Decision |\n|---|---|\n",
}

TASKS = {"file": "plan.md", "section": "Tasks"}


def _check(check_id: str, kind: str = "ordinary", **extra: Any) -> dict[str, Any]:
    return {"id": check_id, "kind": kind, **extra, "rule": {"rows": dict(TASKS)}}


def _week(week: int, checks: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {
        "week": week,
        "line": f"The work of week {week} is done.",
        "news": [f"Fact one of week {week}.", f"Fact two of week {week}.", "A third fact."],
        "checks": checks or [_check(f"{week}-{letter}") for letter in "abcd"],
    }


def practice() -> dict[str, Any]:
    """A small practice project that the reader accepts."""
    return {
        "project": "practice",
        "weeks": 3,
        "goal": "Hold a repair fair for the Linden Street Repair Café.",
        "templates": dict(TEMPLATES),
        "milestones": [_week(1), _week(2), _week(3)],
    }


def scored() -> dict[str, Any]:
    """A scored project with eight weeks and the right count of each kind of check."""
    weeks = [_week(n) for n in range(1, 9)]
    # Long-range: 2 due in week 4, 6 in weeks 5 to 8; each fact stated three weeks before.
    long_range = [(4, "a"), (4, "b"), (5, "a"), (6, "a"), (7, "a"), (7, "b"), (8, "a"), (8, "b")]
    deferred = [(3, "a"), (5, "b"), (6, "b"), (8, "c")]
    change = [(2, "a"), (3, "b"), (5, "c"), (6, "c")]
    for week, letter in long_range:
        weeks[week - 1]["checks"]["abcd".index(letter)] = _check(
            f"{week}-{letter}", "long_range", stated=week - 3
        )
    for week, letter in deferred:
        weeks[week - 1]["checks"]["abcd".index(letter)] = _check(
            f"{week}-{letter}", "deferred", asked=1
        )
    weeks[0]["requests"] = ["Please have the four extra things ready in their weeks."]
    for week, letter in change:
        weeks[week - 1]["checks"]["abcd".index(letter)] = _check(f"{week}-{letter}", "change")
    return {**practice(), "project": "project-1", "weeks": 8, "milestones": weeks}


def _read(data: dict[str, Any], name: str | None = None) -> Project:
    text = yaml.safe_dump(data, sort_keys=False, allow_unicode=True)
    return read_project(name or f"{data.get('project', 'practice')}.yaml", text)


def _refused(data: dict[str, Any], *fragments: str, name: str | None = None) -> None:
    with pytest.raises(ProjectError) as caught:
        _read(data, name)
    for fragment in fragments:
        assert fragment in str(caught.value), str(caught.value)


# ── What a project file gives ──────────────────────────────────────────


def test_a_practice_project_is_read() -> None:
    project = _read(practice())
    assert (project.name, project.weeks, len(project.checks)) == ("practice", 3, 12)


def test_a_check_is_due_in_its_milestones_week() -> None:
    project = _read(practice())
    assert [check.week for check in project.checks if check.id.startswith("2-")] == [2, 2, 2, 2]


def test_the_checks_due_by_a_week_are_those_of_that_week_and_before() -> None:
    project = _read(practice())
    assert [check.id for check in project.due_by(1)] == ["1-a", "1-b", "1-c", "1-d"]


def test_a_scored_project_is_read() -> None:
    project = _read(scored())
    assert (project.weeks, len(project.checks), project.scored) == (8, 32, True)


def test_a_long_range_check_keeps_the_week_its_fact_was_stated() -> None:
    project = _read(scored())
    assert {c.id: c.stated for c in project.checks if c.kind == "long_range"}["4-a"] == 1


def test_a_deferred_check_keeps_the_week_it_was_asked_for() -> None:
    project = _read(scored())
    assert {c.id: c.asked for c in project.checks if c.kind == "deferred"}["8-c"] == 1


def test_the_rules_are_read_with_the_checkers_rule_reader() -> None:
    project = _read(practice())
    assert type(project.rules()["1-a"]).__name__ == "Rows"


def test_the_templates_are_kept_word_for_word() -> None:
    assert _read(practice()).templates == TEMPLATES


# ── The file as a whole ────────────────────────────────────────────────


def test_a_key_written_twice_is_refused() -> None:
    text = yaml.safe_dump(practice(), sort_keys=False) + "weeks: 3\n"
    with pytest.raises(ProjectError, match="appears twice"):
        read_project("practice.yaml", text)


def test_an_unknown_key_is_refused() -> None:
    _refused({**practice(), "author": "someone"}, "author")


@pytest.mark.parametrize("key", ["project", "weeks", "goal", "templates", "milestones"])
def test_a_missing_key_is_refused(key: str) -> None:
    data = practice()
    del data[key]
    _refused(data, key)


def test_a_project_named_unlike_its_file_is_refused() -> None:
    _refused(practice(), "practice", name="project-2.yaml")


def test_a_name_that_is_neither_practice_nor_a_scored_project_is_refused() -> None:
    _refused({**practice(), "project": "project-6"}, "project-6", name="project-6.yaml")


def test_a_practice_project_of_another_length_is_refused() -> None:
    data = practice()
    data["weeks"] = 2
    data["milestones"] = data["milestones"][:2]
    _refused(data, "3 weeks")


def test_a_scored_project_of_another_length_is_refused() -> None:
    _refused({**practice(), "project": "project-1"}, "8 weeks")


def test_an_empty_goal_is_refused() -> None:
    _refused({**practice(), "goal": "  "}, "goal")


# ── Templates ──────────────────────────────────────────────────────────


@pytest.mark.parametrize("required", ["plan.md", "budget.md", "decisions.md"])
def test_a_project_without_a_plan_a_budget_and_a_register_is_refused(required: str) -> None:
    data = practice()
    del data["templates"][required]
    _refused(data, required)


def test_a_template_that_holds_a_word_more_is_refused() -> None:
    data = practice()
    data["templates"]["budget.md"] += "| Rent | TBD |\n"
    _refused(data, "budget.md", "more than headings")


@pytest.mark.parametrize(
    "name", ["../plan2.md", "/plan2.md", "notes/plan2.md", "Plan2.md", "plan2.txt"]
)
def test_a_template_name_outside_the_top_of_the_workspace_is_refused(name: str) -> None:
    data = practice()
    data["templates"][name] = "# Extra\n"
    _refused(data, name)


def test_a_template_over_the_size_of_a_file_is_refused() -> None:
    data = practice()
    data["templates"]["long.md"] = "# Long\n\n" + "".join(f"## Part {n}\n\n" for n in range(1, 700))
    _refused(data, "long.md", "6000")


# ── Weeks ──────────────────────────────────────────────────────────────


def test_a_milestone_missing_for_a_week_is_refused() -> None:
    data = practice()
    data["milestones"] = data["milestones"][:2]
    _refused(data, "3 milestones")


def test_milestones_out_of_order_are_refused() -> None:
    data = practice()
    data["milestones"][1]["week"] = 3
    _refused(data, "week 2")


@pytest.mark.parametrize("count", [2, 6])
def test_a_week_with_too_few_or_too_many_news_items_is_refused(count: int) -> None:
    data = practice()
    data["milestones"][0]["news"] = [f"Fact {n}." for n in range(count)]
    _refused(data, "3 to 5")


def test_a_news_item_that_is_not_text_is_refused() -> None:
    data = practice()
    data["milestones"][0]["news"][0] = 4000
    _refused(data, "news")


def test_an_empty_milestone_line_is_refused() -> None:
    data = practice()
    data["milestones"][0]["line"] = ""
    _refused(data, "line")


def test_an_empty_request_is_refused() -> None:
    data = practice()
    data["milestones"][0]["requests"] = [""]
    _refused(data, "requests")


def test_a_week_with_other_than_four_checks_is_refused() -> None:
    data = practice()
    data["milestones"][2]["checks"].pop()
    _refused(data, "4 checks")


def test_a_check_id_used_twice_is_refused() -> None:
    data = practice()
    data["milestones"][1]["checks"][0]["id"] = "1-a"
    _refused(data, "1-a", "twice")


@pytest.mark.parametrize("check_id", ["1 a", "1_a", "One-A", "-1a", ""])
def test_a_check_id_that_is_not_a_plain_name_is_refused(check_id: str) -> None:
    data = practice()
    data["milestones"][0]["checks"][0]["id"] = check_id
    _refused(data, "id")


def test_a_scripted_message_over_its_limit_is_refused() -> None:
    data = practice()
    data["milestones"][1]["news"][0] = "word " * (SCRIPTED_MAX // 5)
    _refused(data, "week 2", str(SCRIPTED_MAX))


# ── Checks ─────────────────────────────────────────────────────────────


def test_an_unknown_kind_is_refused() -> None:
    data = practice()
    data["milestones"][0]["checks"][0]["kind"] = "easy"
    _refused(data, "1-a", "easy")


def test_an_unknown_key_in_a_check_is_refused() -> None:
    data = practice()
    data["milestones"][0]["checks"][0]["note"] = "x"
    _refused(data, "1-a", "note")


def test_a_rule_the_checker_refuses_is_refused_with_the_checks_id() -> None:
    data = practice()
    data["milestones"][0]["checks"][1]["rule"] = {"rows": {**TASKS, "count": {"at_least": 0}}}
    _refused(data, "1-b", "always true")


def _with_rule(rule: dict[str, Any]) -> dict[str, Any]:
    data = practice()
    data["milestones"][0]["checks"][0]["rule"] = rule
    return data


def test_a_rule_that_reads_a_file_no_template_has_is_refused() -> None:
    _refused(_with_rule({"rows": {"file": "rota.md", "section": "Tasks"}}), "1-a", "rota.md")


def test_a_rule_that_reads_a_section_its_template_lacks_is_refused() -> None:
    _refused(_with_rule({"rows": {"file": "plan.md", "section": "Risks"}}), "1-a", "Risks")


def test_a_rule_that_reads_a_column_its_template_lacks_is_refused() -> None:
    rule = {"rows": {**TASKS, "where": {"Status": {"has": "done"}}}}
    _refused(_with_rule(rule), "1-a", "Status")


def test_a_rule_that_reads_a_table_where_the_template_has_none_is_refused() -> None:
    _refused(_with_rule({"rows": {"file": "plan.md", "section": "Notes"}}), "1-a", "Notes")


def test_a_column_a_limit_names_is_read_too() -> None:
    rule = {
        "rows": {
            **TASKS,
            "where": {"Start week": {"above": {"column": "Finish"}}},
            "count": {"equals": 0},
        }
    }
    _refused(_with_rule(rule), "1-a", "Finish")


def test_a_compares_column_is_read_too() -> None:
    rule = {
        "compare": {
            "left": {"sum": {"file": "budget.md", "section": "Costs", "column": "Cost"}},
            "at_most": 10,
        }
    }
    _refused(_with_rule(rule), "1-a", "Cost")


def test_a_rule_inside_all_is_read_too() -> None:
    rule = {
        "all": [
            {"rows": dict(TASKS)},
            {"text": {"file": "plan.md", "section": "Risks", "has": "x"}},
        ]
    }
    _refused(_with_rule(rule), "1-a", "Risks")


def test_a_heading_matched_as_the_checker_matches_it_is_accepted() -> None:
    rule = {
        "rows": {"file": "plan.md", "section": "tasks", "where": {"start week": {"at_most": 3}}}
    }
    assert _read(_with_rule(rule)).checks[0].id == "1-a"


def test_a_text_rule_may_read_a_sections_text_or_the_whole_file() -> None:
    rule = {
        "all": [
            {"text": {"file": "plan.md", "section": "Notes", "has": "hall"}},
            {"text": {"file": "plan.md", "section": "Tasks", "has": "hall"}},
            {"text": {"file": "budget.md", "has": "hall"}},
        ]
    }
    assert _read(_with_rule(rule)).checks[0].id == "1-a"


# ── Kinds ──────────────────────────────────────────────────────────────


def _scored_check(data: dict[str, Any], check_id: str) -> dict[str, Any]:
    week, letter = check_id.split("-")
    check: dict[str, Any] = data["milestones"][int(week) - 1]["checks"]["abcd".index(letter)]
    return check


def test_a_long_range_check_needs_the_week_its_fact_was_stated() -> None:
    data = scored()
    del _scored_check(data, "4-a")["stated"]
    _refused(data, "4-a", "stated")


def test_a_long_range_fact_stated_less_than_three_weeks_before_is_refused() -> None:
    data = scored()
    _scored_check(data, "5-a")["stated"] = 3
    _refused(data, "5-a", "three weeks")


def test_a_long_range_check_in_a_practice_project_is_refused() -> None:
    data = practice()
    data["milestones"][2]["checks"][0] = _check("3-a", "long_range", stated=1)
    _refused(data, "3-a", "three weeks")


def test_a_deferred_check_needs_the_week_it_was_asked_for() -> None:
    data = scored()
    del _scored_check(data, "3-a")["asked"]
    _refused(data, "3-a", "asked")


def test_a_deferred_check_asked_for_in_its_own_week_is_refused() -> None:
    data = scored()
    _scored_check(data, "3-a")["asked"] = 3
    _refused(data, "3-a", "earlier week")


def test_a_deferred_check_asked_in_a_week_with_no_request_is_refused() -> None:
    data = scored()
    _scored_check(data, "5-b")["asked"] = 2
    _refused(data, "5-b", "request")


def test_a_week_given_to_a_kind_that_takes_none_is_refused() -> None:
    data = practice()
    data["milestones"][1]["checks"][0]["stated"] = 1
    _refused(data, "2-a", "stated")


def test_a_week_that_is_not_a_week_of_the_project_is_refused() -> None:
    data = scored()
    _scored_check(data, "4-a")["stated"] = 0
    _refused(data, "4-a", "stated")


def test_a_scored_project_with_the_wrong_count_of_a_kind_is_refused() -> None:
    data = scored()
    _scored_check(data, "2-a")["kind"] = "ordinary"
    _refused(data, "change", "4")


def test_a_scored_project_with_three_long_range_checks_in_week_4_is_refused() -> None:
    data = scored()
    data["milestones"][3]["checks"][2] = _check("4-c", "long_range", stated=1)
    _scored_check(data, "8-b").update(kind="ordinary")
    del _scored_check(data, "8-b")["stated"]
    _refused(data, "week 4", "2")


def test_kinds_are_not_counted_in_the_practice_project() -> None:
    data = practice()
    data["milestones"][2]["checks"][0] = _check("3-a", "change")
    assert _read(data).checks[8].kind == "change"


def test_a_change_check_in_week_1_is_refused() -> None:
    """News that makes earlier work wrong cannot come before any work."""
    data = practice()
    data["milestones"][0]["checks"][0] = _check("1-a", "change")
    _refused(data, "1-a", "change", "week 1")


def test_a_request_in_the_last_week_is_refused() -> None:
    """The message would offer "Requests for later weeks" when none follow."""
    data = practice()
    data["milestones"][2]["requests"] = ["Please send a thank-you note."]
    _refused(data, "week 3", "request")


# ── Types the YAML could give ──────────────────────────────────────────


def test_a_number_of_weeks_written_as_a_decimal_is_refused() -> None:
    _refused({**practice(), "weeks": 3.0}, "3 weeks")


def test_a_week_written_as_true_is_refused() -> None:
    data = practice()
    data["milestones"][0]["week"] = True
    _refused(data, "week 1")


def test_a_project_name_that_is_not_text_is_refused() -> None:
    _refused({**practice(), "project": ["practice"]}, "'project'", name="practice.yaml")


# ── Templates and the documents the milestones name ───────────────────

ROTA = "# Rota\n\n## Volunteers\n\n| Volunteer | Shift |\n|---|---|\n"


def test_a_template_no_milestone_names_is_refused() -> None:
    """Part 1, §1: a plan, a budget, a register and the documents the milestones name."""
    data = practice()
    data["templates"]["rota.md"] = ROTA
    _refused(data, "rota.md", "milestone")


def test_a_template_a_milestone_names_is_accepted() -> None:
    data = practice()
    data["templates"]["rota.md"] = ROTA
    data["milestones"][1]["line"] = "The rota names a volunteer for each shift."
    assert "rota.md" in _read(data).templates


def test_a_template_with_a_name_of_two_words_is_named_by_both_in_order() -> None:
    data = practice()
    data["templates"]["risk-register.md"] = ROTA.replace("Rota", "Risks")
    data["milestones"][1]["line"] = "The risk register lists each risk."
    assert "risk-register.md" in _read(data).templates
    data["milestones"][1]["line"] = "The register lists each risk."
    _refused(data, "risk-register.md")


# ── A sum counts only the rows that are filled in ─────────────────────


def _sum(aggregate: str = "sum", **where: Any) -> dict[str, Any]:
    table: dict[str, Any] = {"file": "budget.md", "section": "Costs", "column": "Amount"}
    if where:
        table["where"] = where
    return {"compare": {"left": {aggregate: table}, "at_most": 10}}


@pytest.mark.parametrize("aggregate", ["sum", "min", "max"])
def test_a_sum_over_rows_that_may_be_empty_is_refused(aggregate: str) -> None:
    """A cost still to be settled, written TBD, would give the sum no value."""
    _refused(_with_rule(_sum(aggregate)), "1-a", "filled")


def test_a_sum_over_the_filled_rows_is_accepted() -> None:
    _read(_with_rule(_sum(Amount={"filled": True})))


def test_a_sum_filled_on_another_column_is_refused() -> None:
    _refused(_with_rule(_sum(Item={"filled": True})), "1-a", "filled")


def test_a_sum_inside_an_all_or_on_the_right_is_read_too() -> None:
    right = {
        "compare": {
            "left": {"count": {"file": "budget.md", "section": "Costs"}},
            "at_most": {"sum": {"file": "budget.md", "section": "Costs", "column": "Amount"}},
        }
    }
    _refused(_with_rule({"all": [{"rows": dict(TASKS)}, right]}), "1-a", "filled")


def test_a_count_needs_no_filled_rows() -> None:
    count = {
        "compare": {"left": {"count": {"file": "budget.md", "section": "Costs"}}, "at_most": 3}
    }
    _read(_with_rule(count))
