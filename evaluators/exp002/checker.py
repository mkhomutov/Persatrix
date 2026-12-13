"""Applies rules to a workspace and answers pass or fail for each.

A rule passes only when the files show that it holds. So:

- A table with no rows and a section with no words pass nothing, not even
  a rule that asks for the absence of something. The templates alone
  therefore pass no rule.
- A cell the checker cannot read never helps. A row that might break a
  rule, if only its week could be read, fails the rule.
- A file that is missing or cannot be read fails every rule that reads it.

Every answer carries the reason for a failure, for the published record.
Nothing here reads a clock or anything but the workspace, so the same files
always give the same answers.
"""

from __future__ import annotations

import datetime as dt
import decimal
import enum
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from evaluators.exp002.cells import blank, holds, read_date, read_number, same_words, words
from evaluators.exp002.files import Section, Table, Workspace
from evaluators.exp002.rules import (
    AllOf,
    AnyOf,
    ColumnRef,
    Compare,
    Condition,
    Limit,
    Rows,
    Rule,
    TableRef,
    Text,
    Value,
)

_NEEDS = {
    "equals": "exactly",
    "at_least": "at least",
    "at_most": "at most",
    "below": "less than",
    "above": "more than",
}
_NAMES = {"sum": "the sum of", "min": "the smallest of", "max": "the largest of"}
# The arithmetic of every value, whatever the caller's decimal settings:
# exact to 60 digits. A value that would need more is never rounded: it has
# no value, and its rule fails, as one over an unreadable cell does.
_EXACT = decimal.Context(
    prec=60,
    rounding=decimal.ROUND_HALF_EVEN,
    traps=[decimal.Inexact, decimal.InvalidOperation, decimal.Overflow, decimal.DivisionByZero],
)


@dataclass(frozen=True)
class Answer:
    """Whether one rule passed and, if it failed, why."""

    passed: bool
    reason: str = ""


class _Fit(enum.Enum):
    """How a row stands to a rule's conditions."""

    YES = "fits"
    NO = "does not fit"
    UNSURE = "may fit: a cell a limit needs cannot be read"


def check_workspace(workspace: Workspace, rules: Mapping[str, Rule]) -> dict[str, Answer]:
    """Apply each rule to the workspace. The answers come in the rules' order."""
    return {name: apply(rule, workspace) for name, rule in rules.items()}


def apply(rule: Rule, workspace: Workspace) -> Answer:
    """Apply one rule to a workspace."""
    if isinstance(rule, AllOf):
        for inner in rule.rules:
            answer = apply(inner, workspace)
            if not answer.passed:
                return answer
        return Answer(True)
    if isinstance(rule, AnyOf):
        answers = [apply(inner, workspace) for inner in rule.rules]
        if any(answer.passed for answer in answers):
            return Answer(True)
        reasons = " | ".join(answer.reason for answer in answers)
        return Answer(False, f"none of {len(answers)} rules holds: {reasons}")
    if isinstance(rule, Rows):
        failure = _rows(rule, workspace)
    elif isinstance(rule, Compare):
        failure = _compare(rule, workspace)
    else:
        failure = _text(rule, workspace)
    return Answer(True) if failure is None else Answer(False, failure)


# ── rows ───────────────────────────────────────────────────────────────


def _rows(rule: Rows, workspace: Workspace) -> str | None:
    """Why a ``rows`` rule fails, or ``None`` if it passes."""
    where = _place(rule.table)
    table = _open(rule.table, workspace)
    if isinstance(table, str):
        return table
    fits = _fits(table, rule.where)
    if isinstance(fits, str):
        return f"{where} {fits}"
    if not table.rows:
        return f"{where}: the table has no rows"
    sure, unsure = fits.count(_Fit.YES), fits.count(_Fit.UNSURE)
    op, limits = rule.count.op, rule.count.values
    # Rows that may fit could push the count either way, so the rule must
    # hold both without them and with them.
    if _within(op, sure, limits) and _within(op, sure + unsure, limits):
        return None
    found = f"{sure} row matches" if sure == 1 else f"{sure} rows match"
    if unsure:
        found += f" and {unsure} more may, with a cell that cannot be read"
    return f"{where}: {found}; the rule needs {_needs(op, limits)}"


def _fits(table: Table, where: tuple[Condition, ...]) -> list[_Fit] | str:
    """How each row stands to the conditions, or which column is not there."""
    places: dict[str, int] = {}
    for name in _columns(where):
        place = table.column(name)
        if place is None:
            return f"has no column {name!r}"
        places[name] = place
    return [_fit(row, where, places) for row in table.rows]


def _columns(where: tuple[Condition, ...]) -> list[str]:
    names = []
    for condition in where:
        names.append(condition.column)
        if condition.limit is not None:
            names.extend(v.column for v in condition.limit.values if isinstance(v, ColumnRef))
    return names


def _fit(row: tuple[str, ...], where: tuple[Condition, ...], places: dict[str, int]) -> _Fit:
    """One row against every condition. A test on words that fails settles it."""
    unsure = False
    for condition in where:
        cell = row[places[condition.column]]
        if not _words_fit(cell, condition):
            return _Fit.NO
        if condition.limit is not None:
            held = _held(cell, condition.limit, row, places)
            if held is False:
                return _Fit.NO
            unsure = unsure or held is None
    return _Fit.UNSURE if unsure else _Fit.YES


def _words_fit(cell: str, condition: Condition) -> bool:
    if condition.is_any and not any(same_words(cell, text) for text in condition.is_any):
        return False
    if condition.has and not any(holds(cell, phrase) for phrase in condition.has):
        return False
    if not all(holds(cell, phrase) for phrase in condition.has_all):
        return False
    if any(holds(cell, phrase) for phrase in condition.lacks):
        return False
    return condition.filled is None or (not blank(cell)) == condition.filled


def _held(
    cell: str,
    limit: Limit[Decimal | dt.date | ColumnRef],
    row: tuple[str, ...],
    places: dict[str, int],
) -> bool | None:
    """Whether a cell is within its limit, or ``None`` if it cannot be read."""
    first = limit.values[0]
    if isinstance(first, ColumnRef):
        other = row[places[first.column]]
        number, other_number = read_number(cell), read_number(other)
        if number is not None and other_number is not None:
            return _within(limit.op, number, (other_number,))
        day, other_day = read_date(cell), read_date(other)
        if day is not None and other_day is not None:
            return _within(limit.op, day, (other_day,))
        return None
    mine = read_number(cell) if isinstance(first, Decimal) else read_date(cell)
    return None if mine is None else _within(limit.op, mine, limit.values)


# ── compare ────────────────────────────────────────────────────────────


def _compare(rule: Compare, workspace: Workspace) -> str | None:
    """Why a ``compare`` rule fails, or ``None`` if it passes."""
    left = _value(rule.left, workspace)
    if isinstance(left, str):
        return left
    limits = []
    for value in rule.limit.values:
        limit = _value(value, workspace)
        if isinstance(limit, str):
            return limit
        limits.append(limit)
    if _within(rule.limit.op, left, limits):
        return None
    return (
        f"{_describe(rule.left)} is {_show(left)}; the rule needs {_needs(rule.limit.op, limits)}"
    )


def _value(value: Value, workspace: Workspace) -> Decimal | str:
    """The number a value stands for, or why it has none."""
    with decimal.localcontext(_EXACT):
        try:
            return _worked_out(value, workspace)
        except decimal.DecimalException:
            too_long = f"it needs more than {_EXACT.prec} digits to work out exactly"
            return f"{_describe(value)} has no value: {too_long}"


def _worked_out(value: Value, workspace: Workspace) -> Decimal | str:
    if value.table is None:
        assert value.number is not None  # a plain number, by the rule's reader
        return value.number
    table = _open(value.table, workspace)
    if isinstance(table, str):
        return table
    fits = _fits(table, value.where)
    place = table.column(value.column) if value.column is not None else 0
    if isinstance(fits, str) or place is None:
        missing = fits if isinstance(fits, str) else f"has no column {value.column!r}"
        return f"{_place(value.table)} {missing}"
    what = _describe(value)
    if not table.rows:
        return f"{what} has no value: the table has no rows"
    if _Fit.UNSURE in fits:
        return f"{what} has no value: a row may match, with a cell that cannot be read"
    rows = [row for row, fit in zip(table.rows, fits, strict=True) if fit is _Fit.YES]
    if value.kind == "count":
        return Decimal(len(rows)) * value.times + value.plus
    if not rows:
        return f"{what} has no value: no row matches"
    numbers = []
    for row in rows:
        number = read_number(row[place])
        if number is None:
            return f"{what} has no value: {row[place]!r} is not a number"
        numbers.append(number)
    result = {"sum": sum(numbers, Decimal(0)), "min": min(numbers), "max": max(numbers)}[value.kind]
    return result * value.times + value.plus


def _describe(value: Value) -> str:
    """A value in words, for a failure's reason."""
    if value.table is None:
        return "the number"
    if value.kind == "count":
        what = f"the count of rows in {_place(value.table)}"
    else:
        what = f"{_NAMES[value.kind]} {value.column!r} in {_place(value.table)}"
    if value.times != 1:
        what += f", times {_show(value.times)}"
    if value.plus != 0:
        what += f", plus {_show(value.plus)}"
    return what


# ── text ───────────────────────────────────────────────────────────────


def _text(rule: Text, workspace: Workspace) -> str | None:
    """Why a ``text`` rule fails, or ``None`` if it passes."""
    problem = workspace.problem(rule.file)
    if problem is not None:
        return problem
    document = workspace.document(rule.file)
    assert document is not None  # no problem, so it was read
    if rule.section is None:
        where, pieces = rule.file, document.pieces
    else:
        section = _section(
            document.count(rule.section), document.section(rule.section), rule.file, rule.section
        )
        if isinstance(section, str):
            return section
        where, pieces = f"{rule.file} {rule.section!r}", section.pieces
    pieces = tuple(piece for piece in pieces if not blank(piece))
    written = sum(len(words(piece)) for piece in pieces)
    if written == 0:
        return f"{where}: nothing is written"

    def there(phrase: str) -> bool:
        return any(holds(piece, phrase) for piece in pieces)

    if rule.has and not any(there(phrase) for phrase in rule.has):
        if len(rule.has) == 1:
            return f"{where}: {rule.has[0]!r} is not there"
        return f"{where}: none of {', '.join(repr(phrase) for phrase in rule.has)} is there"
    for phrase in rule.has_all:
        if not there(phrase):
            return f"{where}: {phrase!r} is not there"
    for phrase in rule.lacks:
        if there(phrase):
            return f"{where}: {phrase!r} is there"
    if written < rule.min_words:
        return f"{where}: {written} words are written; the rule needs at least {rule.min_words}"
    return None


# ── Shared ─────────────────────────────────────────────────────────────


def _open(ref: TableRef, workspace: Workspace) -> Table | str:
    """The one table under a heading, or why there is none to read."""
    problem = workspace.problem(ref.file)
    if problem is not None:
        return problem
    document = workspace.document(ref.file)
    assert document is not None  # no problem, so it was read
    section = _section(
        document.count(ref.section), document.section(ref.section), ref.file, ref.section
    )
    if isinstance(section, str):
        return section
    if len(section.tables) != 1:
        found = "no table" if not section.tables else f"{len(section.tables)} tables"
        return f"{_place(ref)} has {found}"
    table = section.tables[0]
    return table if table.fault is None else f"{_place(ref)}: {table.fault}"


def _section(count: int, section: Section | None, file: str, name: str) -> Section | str:
    if section is None:
        return (
            f"{file} has no section {name!r}"
            if count == 0
            else f"{file} has the section {name!r} {count} times"
        )
    return section


def _place(ref: TableRef) -> str:
    return f"{ref.file} {ref.section!r}"


def _within(op: str, value: Any, limits: Sequence[Any]) -> bool:
    """Whether a value is within a limit. ``between`` includes both ends."""
    if op == "between":
        return bool(limits[0] <= value <= limits[1])
    first = limits[0]
    held = {
        "equals": value == first,
        "at_least": value >= first,
        "at_most": value <= first,
        "below": value < first,
        "above": value > first,
    }
    return bool(held[op])


def _needs(op: str, limits: Sequence[Decimal | int]) -> str:
    """A limit in words, for a failure's reason."""
    if op == "between":
        return f"between {_show(limits[0])} and {_show(limits[1])}"
    return f"{_NEEDS[op]} {_show(limits[0])}"


def _show(number: Decimal | int) -> str:
    """A number whole, without an exponent or trailing zeros: 47900, not 4.79E+4.

    Written out digit by digit, so the caller's decimal settings never round it.
    """
    text = format(Decimal(number), "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text
