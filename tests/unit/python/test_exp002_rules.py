"""EXP-002 checker — what a hidden check's rule may say, and what is refused.

A rule is written as plain data in a project file and built from a small
fixed set of tests. The reader is strict: a rule with a misspelt key, a
number in quotes or a word YAML turned into ``True`` is refused when the
project file is read, long before a run, so that no rule can quietly mean
something its author did not write.
"""

from __future__ import annotations

import datetime as dt
from decimal import Decimal
from typing import Any

import pytest
import yaml

from evaluators.exp002.rules import (
    AllOf,
    AnyOf,
    ColumnRef,
    Compare,
    Rows,
    RuleError,
    TableRef,
    Text,
    load_yaml,
    parse_rule,
    readings,
)

TASKS = {"file": "plan.md", "section": "Tasks"}
COSTS = {"file": "budget.md", "section": "Costs"}


def _rows(**more: Any) -> dict[str, Any]:
    return {"rows": {**TASKS, **more}}


def _refused(data: Any, why: str) -> None:
    with pytest.raises(RuleError, match=why):
        parse_rule(data)


# ── What a rule may say ────────────────────────────────────────────────


def test_rows_asks_for_at_least_one_row_unless_told_otherwise() -> None:
    rule = parse_rule(_rows())
    assert isinstance(rule, Rows)
    assert rule.table == TableRef("plan.md", "Tasks")
    assert rule.where == ()
    assert (rule.count.op, rule.count.values) == ("at_least", (1,))


def test_rows_reads_its_conditions_and_its_count() -> None:
    rule = parse_rule(
        _rows(
            where={
                "Owner": {"has": "site manager"},
                "Start week": {"at_most": 6},
                "End week": {"at_least": 5},
            },
            count={"equals": 0},
        )
    )
    assert isinstance(rule, Rows)
    owner, start, end = rule.where
    assert (owner.column, owner.has) == ("Owner", ("site manager",))
    assert start.limit is not None and (start.limit.op, start.limit.values) == (
        "at_most",
        (Decimal(6),),
    )
    assert end.limit is not None and (end.limit.op, end.limit.values) == ("at_least", (Decimal(5),))
    assert (rule.count.op, rule.count.values) == ("equals", (0,))


def test_a_condition_may_test_words_in_five_ways() -> None:
    rule = parse_rule(
        _rows(
            where={
                "Task": {"is": ["Sign the lease", "Sign lease"]},
                "Owner": {"has": ["lead", "chair"], "lacks": "deputy"},
                "Status": {"has_all": ["done", "checked"]},
                "Note": {"filled": False},
            }
        )
    )
    assert isinstance(rule, Rows)
    task, owner, status, note = rule.where
    assert task.is_any == ("Sign the lease", "Sign lease")
    assert (owner.has, owner.lacks) == (("lead", "chair"), ("deputy",))
    assert status.has_all == ("done", "checked")
    assert note.filled is False


def test_a_limit_may_be_a_number_a_date_or_another_column_of_the_row() -> None:
    rule = parse_rule(
        _rows(
            where={
                "Amount": {"between": [100, 250.5]},
                "Due date": {"at_most": dt.date(2037, 2, 2)},
                "Start week": {"above": {"column": "End week"}},
            }
        )
    )
    assert isinstance(rule, Rows)
    amount, due, start = (c.limit for c in rule.where)
    assert amount is not None and amount.values == (Decimal(100), Decimal("250.5"))
    assert due is not None and due.values == (dt.date(2037, 2, 2),)
    assert start is not None and start.values == (ColumnRef("End week"),)


def test_before_and_after_are_other_names_for_below_and_above() -> None:
    rule = parse_rule(
        _rows(where={"Due date": {"before": dt.date(2037, 2, 2)}, "Week": {"after": 3}})
    )
    assert isinstance(rule, Rows)
    assert [c.limit.op for c in rule.where if c.limit] == ["below", "above"]


def test_compare_sets_a_sum_against_a_number() -> None:
    rule = parse_rule(
        {"compare": {"left": {"sum": {**COSTS, "column": "Amount"}}, "at_most": 60000}}
    )
    assert isinstance(rule, Compare)
    assert (rule.left.kind, rule.left.table, rule.left.column) == (
        "sum",
        TableRef("budget.md", "Costs"),
        "Amount",
    )
    (right,) = rule.limit.values
    assert (rule.limit.op, right.kind, right.number) == ("at_most", "number", Decimal(60000))


def test_compare_sets_one_value_against_another_scaled_and_shifted() -> None:
    rule = parse_rule(
        {
            "compare": {
                "left": {
                    "max": {**TASKS, "column": "End week", "where": {"Task": {"has": "electrics"}}}
                },
                "below": {"min": {**TASKS, "column": "Start week"}, "times": 2, "plus": -1},
            }
        }
    )
    assert isinstance(rule, Compare)
    (right,) = rule.limit.values
    assert (right.kind, right.times, right.plus) == ("min", Decimal(2), Decimal(-1))
    assert rule.left.where[0].has == ("electrics",)


def test_compare_may_count_rows() -> None:
    rule = parse_rule({"compare": {"left": {"count": TASKS}, "between": [3, {"count": COSTS}]}})
    assert isinstance(rule, Compare)
    low, high = rule.limit.values
    assert (rule.left.kind, low.number, high.kind) == ("count", Decimal(3), "count")


def test_text_reads_a_section_or_a_whole_file() -> None:
    rule = parse_rule(
        {
            "text": {
                "file": "launch.md",
                "section": "Guests",
                "has": "mayor",
                "has_all": ["a", "b"],
                "lacks": ["x"],
                "min_words": 20,
            }
        }
    )
    assert rule == Text("launch.md", "Guests", ("mayor",), ("a", "b"), ("x",), 20)
    whole = parse_rule({"text": {"file": "launch.md", "min_words": 5}})
    assert isinstance(whole, Text)
    assert whole.section is None


def test_all_and_any_join_rules() -> None:
    rule = parse_rule(
        {"all": [_rows(), {"any": [_rows(count={"equals": 2}), _rows(count={"equals": 3})]}]}
    )
    assert isinstance(rule, AllOf)
    assert isinstance(rule.rules[1], AnyOf)
    assert len(rule.rules[1].rules) == 2


def test_the_same_data_gives_the_same_rule() -> None:
    data = {
        "all": [_rows(where={"Owner": {"has": "lead"}}), {"text": {"file": "a.md", "has": "x"}}]
    }
    assert parse_rule(data) == parse_rule(data)
    assert hash(parse_rule(data)) == hash(parse_rule(data))


def test_a_rule_reads_from_a_project_file_as_yaml_writes_it() -> None:
    rule = parse_rule(
        yaml.safe_load(
            """
            rows:
              file: licence.md
              section: Checklist
              where:
                Item: {has: application}
                Due date: {at_most: 2037-02-02}
            """
        )
    )
    assert isinstance(rule, Rows)
    assert rule.where[1].limit is not None
    assert rule.where[1].limit.values == (dt.date(2037, 2, 2),)


def test_readings_lists_every_file_section_and_column_a_rule_reads() -> None:
    rule = parse_rule(
        {
            "all": [
                _rows(
                    where={
                        "Owner": {"has": "lead"},
                        "Start week": {"above": {"column": "End week"}},
                    }
                ),
                {
                    "compare": {
                        "left": {"sum": {**COSTS, "column": "Amount"}},
                        "at_most": {"count": TASKS},
                    }
                },
                {"text": {"file": "launch.md", "section": "Guests", "has": "mayor"}},
                {"text": {"file": "launch.md", "min_words": 5}},
            ]
        }
    )
    assert readings(rule) == frozenset(
        {
            ("plan.md", "Tasks", None, True),
            ("plan.md", "Tasks", "Owner", True),
            ("plan.md", "Tasks", "Start week", True),
            ("plan.md", "Tasks", "End week", True),
            ("budget.md", "Costs", None, True),
            ("budget.md", "Costs", "Amount", True),
            ("launch.md", "Guests", None, False),
            ("launch.md", None, None, False),
        }
    )


# ── What is refused ────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("data", "why"),
    [
        ("rows", "a rule is a mapping"),
        ({}, "exactly one of"),
        ({"rows": TASKS, "text": {"file": "a.md", "has": "x"}}, "exactly one of"),
        ({"row": TASKS}, "exactly one of"),
        ({"all": []}, "all: needs a list of at least one rule"),
        ({"any": _rows()}, "any: needs a list of at least one rule"),
        ({"all": [_rows(), {"nope": 1}]}, r"all\[2\]: .*exactly one of"),
    ],
)
def test_a_rule_must_be_one_known_kind(data: Any, why: str) -> None:
    _refused(data, why)


@pytest.mark.parametrize(
    ("data", "why"),
    [
        ({"rows": {"file": "plan.md"}}, "rows: needs 'section'"),
        ({"rows": {"section": "Tasks"}}, "rows: needs 'file'"),
        ({"rows": {**TASKS, "cout": {"equals": 0}}}, "rows: does not know 'cout'"),
        ({"rows": {"file": "", "section": "Tasks"}}, "rows: 'file' must be a name"),
        ({"rows": {"file": "plan.md", "section": "—"}}, "rows: 'section' must be a name"),
        ({"rows": {"file": 7, "section": "Tasks"}}, "rows: 'file' must be a name"),
        (_rows(where=["Owner"]), "rows.where: must map a column to its tests"),
        (_rows(where={"Owner": "lead"}), "rows.where.Owner: must be a mapping of tests"),
        (_rows(where={"Owner": {}}), "rows.where.Owner: needs at least one test"),
        (
            _rows(where={"Owner": {"contains": "lead"}}),
            "rows.where.Owner: does not know 'contains'",
        ),
        (
            _rows(where={"Owner": {"filled": "yes"}}),
            "rows.where.Owner: 'filled' must be true or false",
        ),
        (
            _rows(where={"Week": {"at_least": 2, "at_most": 4}}),
            "rows.where.Week: takes one limit; use 'between'",
        ),
    ],
)
def test_rows_must_be_spelt_right(data: Any, why: str) -> None:
    _refused(data, why)


@pytest.mark.parametrize(
    ("value", "why"),
    [
        (True, "must be text, not True"),  # YAML reads a bare yes as True
        (7, "must be text, not 7"),
        ("—", "has no words"),
        ([], "needs at least one phrase"),
        (["lead", None], "must be text, not None"),
    ],
)
def test_a_phrase_must_be_text_with_words(value: Any, why: str) -> None:
    _refused(_rows(where={"Owner": {"has": value}}), "rows.where.Owner: 'has' " + why)


@pytest.mark.parametrize(
    ("limit", "why"),
    [
        ({"at_least": "5"}, "'at_least' must be a number, a date or a column, not '5'"),
        ({"at_least": True}, "'at_least' must be a number, a date or a column, not True"),
        (
            {"at_least": dt.datetime(2037, 2, 2, 10, 0)},
            "'at_least' must be a number, a date or a column",
        ),
        ({"at_least": {"col": "End week"}}, "'at_least' must be a number, a date or a column"),
        ({"at_least": {"column": ""}}, "'column' must be a name"),
        ({"between": 5}, "'between' needs two values"),
        ({"between": [5]}, "'between' needs two values"),
        ({"between": [6, 5]}, "'between' needs its lower value first"),
        ({"between": [5, dt.date(2037, 2, 2)]}, "'between' needs two numbers or two dates"),
        ({"between": [1, {"column": "End week"}]}, "'between' needs two numbers or two dates"),
    ],
)
def test_a_cell_limit_must_be_a_number_a_date_or_a_column(limit: Any, why: str) -> None:
    _refused(_rows(where={"Week": limit}), "rows.where.Week: " + why)


@pytest.mark.parametrize(
    ("count", "why"),
    [
        (3, "rows.count: must be a mapping with one limit"),
        ({}, "rows.count: must be a mapping with one limit"),
        ({"equals": 1, "at_most": 2}, "rows.count: must be a mapping with one limit"),
        ({"exactly": 1}, "rows.count: does not know 'exactly'"),
        ({"equals": -1}, "rows.count: 'equals' must be a whole number, 0 or more"),
        ({"equals": 1.5}, "rows.count: 'equals' must be a whole number, 0 or more"),
        ({"equals": True}, "rows.count: 'equals' must be a whole number, 0 or more"),
        ({"between": [3, 2]}, "rows.count: 'between' needs its lower value first"),
        ({"at_least": 0}, "rows.count: 'at_least: 0' is always true"),
        ({"below": 0}, "rows.count: 'below: 0' is never true"),
    ],
)
def test_a_count_must_be_one_limit_on_a_whole_number(count: Any, why: str) -> None:
    _refused(_rows(count=count), why)


@pytest.mark.parametrize(
    ("data", "why"),
    [
        ({"compare": {"at_most": 5}}, "compare: needs 'left'"),
        ({"compare": {"left": 5}}, "compare: needs one limit"),
        ({"compare": {"left": 5, "at_most": 6, "at_least": 1}}, "compare: needs one limit"),
        (
            {"compare": {"left": 5, "at_most": 6}},
            "compare: sets two plain numbers against each other",
        ),
        (
            {"compare": {"left": "5", "at_most": 6}},
            "compare.left: must be a number or one of sum, min, max, count",
        ),
        (
            {"compare": {"left": {"avg": COSTS}, "at_most": 6}},
            "compare.left: must be a number or one of sum, min, max, count",
        ),
        ({"compare": {"left": {"sum": COSTS}, "at_most": 6}}, "compare.left.sum: needs 'column'"),
        (
            {"compare": {"left": {"count": {**COSTS, "column": "Amount"}}, "at_most": 6}},
            "compare.left.count: does not know 'column'",
        ),
        (
            {
                "compare": {
                    "left": {"sum": {**COSTS, "column": "Amount"}, "times": "2"},
                    "at_most": 6,
                }
            },
            "compare.left: 'times' must be a number",
        ),
        (
            {
                "compare": {
                    "left": {"sum": {**COSTS, "column": "Amount"}, "plus": True},
                    "at_most": 6,
                }
            },
            "compare.left: 'plus' must be a number",
        ),
        (
            {"compare": {"left": {"sum": {**COSTS, "column": "Amount"}, "minus": 1}, "at_most": 6}},
            "compare.left: does not know 'minus'",
        ),
        (
            {"compare": {"left": {"count": TASKS}, "at_most": dt.date(2037, 2, 2)}},
            "compare.at_most: must be a number or one of",
        ),
        (
            {"compare": {"left": {"count": TASKS}, "between": [1]}},
            "compare: 'between' needs two values",
        ),
    ],
)
def test_compare_must_be_spelt_right(data: Any, why: str) -> None:
    _refused(data, why)


@pytest.mark.parametrize(
    ("data", "why"),
    [
        ({"text": {"section": "Guests", "has": "mayor"}}, "text: needs 'file'"),
        (
            {"text": {"file": "launch.md"}},
            "text: needs at least one of has, has_all, lacks, min_words",
        ),
        (
            {"text": {"file": "launch.md", "min_words": 0}},
            "text: 'min_words' must be a whole number, 1 or more",
        ),
        (
            {"text": {"file": "launch.md", "min_words": "20"}},
            "text: 'min_words' must be a whole number, 1 or more",
        ),
        (
            {"text": {"file": "launch.md", "has": True}},
            "text: 'has' must be text, not True",
        ),
        ({"text": {"file": "launch.md", "has": "x", "words": 3}}, "text: does not know 'words'"),
        (
            {"text": {"file": "launch.md", "section": "", "has": "x"}},
            "text: 'section' must be a name",
        ),
    ],
)
def test_text_must_be_spelt_right(data: Any, why: str) -> None:
    _refused(data, why)


# ── From the review: rules that are always true or never true ──────────


@pytest.mark.parametrize(
    ("data", "why"),
    [
        (
            {"compare": {"left": {"count": TASKS}, "at_least": 0}},
            "compare: 'at_least: 0' is always true",
        ),
        (
            {"compare": {"left": {"count": TASKS}, "below": 0}},
            "compare: 'below: 0' is never true",
        ),
        (
            {"compare": {"left": {"sum": {**COSTS, "column": "Amount"}, "times": 0}, "at_most": 5}},
            "compare.left: 'times' must not be 0",
        ),
        (
            _rows(where={"Owner": {"has": "site manager", "lacks": "Site Manager"}}),
            "rows.where.Owner: 'Site Manager' is both asked for and refused",
        ),
        (
            _rows(where={"Owner": {"is": ["lead"], "lacks": "lead"}}),
            "rows.where.Owner: 'lead' is both asked for and refused",
        ),
        (
            _rows(where={"Owner": {"filled": False, "has": "lead"}}),
            "rows.where.Owner: an empty cell cannot also pass 'has'",
        ),
        (
            _rows(where={"Week": {"filled": False, "at_most": 3}}),
            "rows.where.Week: an empty cell cannot also pass 'at_most'",
        ),
        (
            _rows(where={"Start week": {"at_most": {"column": "start week"}}}),
            "rows.where.Start week: is set against itself",
        ),
        (
            {"text": {"file": "a.md", "has": "canal road", "lacks": "Canal Road"}},
            "text: 'Canal Road' is both asked for and refused",
        ),
    ],
)
def test_a_rule_that_is_always_or_never_true_is_refused(data: Any, why: str) -> None:
    _refused(data, why)


def test_a_count_set_against_zero_is_still_allowed_where_it_means_something() -> None:
    rule = parse_rule({"compare": {"left": {"count": TASKS}, "equals": 0}})
    assert isinstance(rule, Compare)


# ── From the review: reading a rule's YAML strictly ────────────────────


def test_load_yaml_reads_what_a_rule_needs() -> None:
    data = load_yaml(
        "rows:\n"
        "  file: plan.md\n"
        "  section: Tasks\n"
        "  where:\n"
        "    Owner: {has: site manager}\n"
        "    Due: {before: 2037-02-02}\n"
        "    Share: {at_most: 0.05}\n"
        "    Week: {between: [-1, 40000]}\n"
        "    Status: {filled: true}\n"
    )
    where = data["rows"]["where"]
    assert where["Owner"] == {"has": "site manager"}
    assert where["Due"] == {"before": dt.date(2037, 2, 2)}
    assert where["Share"] == {"at_most": Decimal("0.05")}
    assert where["Week"] == {"between": [-1, 40000]}
    assert where["Status"] == {"filled": True}
    assert isinstance(parse_rule(data), Rows)


@pytest.mark.parametrize(
    ("text", "why"),
    [
        ("rows:\n  file: a.md\n  file: b.md\n", "'file' appears twice"),
        (
            "rows:\n  where:\n    Week: {at_least: 3}\n    Week: {at_most: 6}\n",
            "'Week' appears twice",
        ),
        ("a: 010\n", "'010' is not a plain number"),
        ("a: 1:30\n", "'1:30' is not a plain number"),
        ("a: 0x1F\n", "'0x1F' is not a plain number"),
        ("a: 1_000\n", "'1_000' is not a plain number"),
        ("a: 1.0e+3\n", "'1.0e\\+3' is not a plain number"),
        ("a: 1.\n", "'1.' is not a plain number"),
        ("a: .inf\n", "'.inf' is not a plain number"),
        ("a: [1\n", "is not YAML"),
        ("a: *b\n", "is not YAML"),
    ],
)
def test_load_yaml_refuses_what_could_mean_something_unwritten(text: str, why: str) -> None:
    with pytest.raises(RuleError, match=why):
        load_yaml(text)


def test_load_yaml_reads_quoted_numbers_as_text() -> None:
    assert load_yaml("a: '010'\n") == {"a": "010"}


# ── From the second review: what is still refused, and what is not ────


@pytest.mark.parametrize(
    ("data", "why"),
    [
        (
            {"compare": {"left": {"count": TASKS}, "above": -1}},
            "compare: 'above: -1' is always true",
        ),
        (
            {"compare": {"left": {"count": TASKS}, "at_most": -1}},
            "compare: 'at_most: -1' is never true",
        ),
        (
            {"compare": {"left": {"count": TASKS}, "equals": -2}},
            "compare: 'equals: -2' is never true",
        ),
        (
            {"compare": {"left": {"count": TASKS}, "equals": 2.5}},
            "compare: 'equals: 2.5' is never true",
        ),
        (
            {"compare": {"left": {"count": TASKS}, "between": [-3, -1]}},
            r"compare: 'between: \[-3, -1\]' is never true",
        ),
        (
            {"compare": {"left": {"count": TASKS}, "between": [0.2, 0.8]}},
            r"compare: 'between: \[0.2, 0.8\]' is never true",
        ),
        (
            {"compare": {"left": 0, "at_most": {"count": TASKS}}},
            "compare: with 'left: 0', 'at_most' a count of rows is always true",
        ),
        (
            {"compare": {"left": 0, "above": {"count": TASKS}}},
            "compare: with 'left: 0', 'above' a count of rows is never true",
        ),
        (
            {"compare": {"left": -1, "before": {"count": TASKS}}},
            "compare: with 'left: -1', 'before' a count of rows is always true",
        ),
        (
            _rows(where={"Owner": {"has": ["site manager", "deputy manager"], "lacks": "manager"}}),
            "rows.where.Owner: 'manager' is both asked for and refused",
        ),
        (
            _rows(where={"Owner": {"has_all": ["lead", "site manager"], "lacks": "manager"}}),
            "rows.where.Owner: 'manager' is both asked for and refused",
        ),
    ],
)
def test_more_rules_that_are_always_or_never_true_are_refused(data: Any, why: str) -> None:
    _refused(data, why)


@pytest.mark.parametrize(
    "data",
    [
        {"compare": {"left": {"count": TASKS}, "above": 0}},
        {"compare": {"left": {"count": TASKS}, "at_most": 0}},
        {"compare": {"left": {"count": TASKS}, "between": [0, 3]}},
        {"compare": {"left": {"count": TASKS}, "between": [-1, 0.5]}},
        {"compare": {"left": 0, "below": {"count": TASKS}}},
        {"compare": {"left": 2, "at_least": {"count": TASKS}}},
        _rows(where={"Owner": {"has": ["site manager", "planner"], "lacks": "manager"}}),
        _rows(where={"Owner": {"is": ["site manager", "planner"], "lacks": "manager"}}),
        {"text": {"file": "a.md", "has": ["canal road", "the quay"], "lacks": "canal"}},
    ],
)
def test_a_rule_some_text_or_count_can_pass_is_read(data: Any) -> None:
    parse_rule(data)


def test_readings_tell_a_table_read_from_a_text_read() -> None:
    table = readings(parse_rule({"rows": {"file": "plan.md", "section": "Notes"}}))
    text = readings(parse_rule({"text": {"file": "plan.md", "section": "Notes", "has": "x"}}))
    assert (table, text) == (
        frozenset({("plan.md", "Notes", None, True)}),
        frozenset({("plan.md", "Notes", None, False)}),
    )


@pytest.mark.parametrize(
    ("text", "why"),
    [
        ("? [a, b]\n: 1\n", "a key must be a single value"),
        ("{[a]: 1}\n", "a key must be a single value"),
        ("a: 2037-02-30\n", "'2037-02-30' is not a day"),
        ("a: 2037-13-01 10:00:00\n", "'2037-13-01 10:00:00' is not a day"),
    ],
)
def test_load_yaml_raises_a_rule_error_for_what_yaml_cannot_build(text: str, why: str) -> None:
    with pytest.raises(RuleError, match=why):
        load_yaml(text)
