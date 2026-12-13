"""What a hidden check's rule may say, read from a project file's plain data.

A rule is one of five things:

- ``rows``: how many rows of a table fit some conditions. "No task is given
  to the site manager in the weeks she is away" asks for no such row.
- ``compare``: a number worked out from a table (a sum, the smallest or
  largest of a column, a count of rows) set against a number or another
  such value. "The budget stays within the loan" is a sum and a limit.
- ``text``: words a section, or a whole file, must hold or must not hold.
- ``all`` and ``any``: several rules, of which every one or at least one
  must pass.

There is no code in a rule and no way to add any, so anyone can read what a
check tests. The reader is strict: a misspelt key, a number in quotes, a
phrase with no words, a key written twice or a rule that is always true or
never true is refused, so that no rule quietly tests something its author
did not write. :func:`load_yaml` reads a project file's YAML for it.
"""

from __future__ import annotations

import datetime as dt
import math
import re
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Generic, NamedTuple, TypeVar

import yaml

from evaluators.exp002.cells import holds, words
from evaluators.exp002.files import same_label

KINDS = ("all", "any", "rows", "compare", "text")
OPS = ("equals", "at_least", "at_most", "below", "above", "between")
AGGREGATES = ("sum", "min", "max", "count")
_OTHER_NAMES = {"before": "below", "after": "above"}
_WORD_TESTS = ("is", "has", "has_all", "lacks")
_TEXT_TESTS = ("has", "has_all", "lacks", "min_words")

T = TypeVar("T")


class RuleError(ValueError):
    """A rule is not written the way a rule may be."""


@dataclass(frozen=True)
class Limit(Generic[T]):
    """What a number, date or count is held against.

    ``op`` is one of :data:`OPS`. ``values`` holds one value, or the lower
    and the upper one for ``between``, which includes both ends.
    """

    op: str
    values: tuple[T, ...]


@dataclass(frozen=True)
class ColumnRef:
    """Another cell of the same row, named by its column."""

    column: str


@dataclass(frozen=True)
class TableRef:
    """The table under one heading of one file."""

    file: str
    section: str


@dataclass(frozen=True)
class Condition:
    """What one cell of a row must be for the row to fit.

    Every test that is set must hold. ``is_any`` asks for a cell that is one
    of the texts and nothing more, ``has`` for at least one of the phrases,
    ``has_all`` for each of them, ``lacks`` for none of them, and ``filled``
    for a cell that holds, or does not hold, any word.
    """

    column: str
    is_any: tuple[str, ...] = ()
    has: tuple[str, ...] = ()
    has_all: tuple[str, ...] = ()
    lacks: tuple[str, ...] = ()
    filled: bool | None = None
    limit: Limit[Decimal | dt.date | ColumnRef] | None = None


@dataclass(frozen=True)
class Rows:
    """How many rows of a table fit every condition."""

    table: TableRef
    where: tuple[Condition, ...]
    count: Limit[int]


@dataclass(frozen=True)
class Value:
    """A plain number, or a number worked out from the rows that fit.

    ``kind`` is ``number`` or one of :data:`AGGREGATES`. The result is
    multiplied by ``times`` and then has ``plus`` added.
    """

    kind: str
    number: Decimal | None = None
    table: TableRef | None = None
    column: str | None = None
    where: tuple[Condition, ...] = ()
    times: Decimal = Decimal(1)
    plus: Decimal = Decimal(0)


@dataclass(frozen=True)
class Compare:
    """One value held against one or two others."""

    left: Value
    limit: Limit[Value]


@dataclass(frozen=True)
class Text:
    """Words that a section must hold. ``section`` is ``None`` for the whole file."""

    file: str
    section: str | None
    has: tuple[str, ...] = ()
    has_all: tuple[str, ...] = ()
    lacks: tuple[str, ...] = ()
    min_words: int = 0


@dataclass(frozen=True)
class AllOf:
    rules: tuple[Rule, ...]


@dataclass(frozen=True)
class AnyOf:
    rules: tuple[Rule, ...]


Rule = AllOf | AnyOf | Rows | Compare | Text


class Reading(NamedTuple):
    """One thing a rule reads: a file's text, a section's text, or a section's table.

    ``section`` is ``None`` for the whole file. ``table`` says whether the
    table under the section is read, rather than its text; ``column`` then
    names one of the table's columns, or is ``None`` for the table itself.
    """

    file: str
    section: str | None
    column: str | None
    table: bool


def load_yaml(text: str) -> Any:
    """Read YAML strictly, for a project file. Raises :class:`RuleError`.

    YAML's own reading turns ``010`` into 8 and ``1:30`` into 90, and keeps
    only the last of two keys with the same name. Here a number must be
    written plainly, as ``40000``, ``-3`` or ``0.05``, and a key twice in one
    mapping is refused, as are a key that is a list or a mapping and a day
    not on the calendar. A number with a decimal point is read exactly.
    """
    try:
        return yaml.load(text, Loader=_StrictLoader)  # noqa: S506 - a SafeLoader, made stricter
    except yaml.YAMLError as error:
        if isinstance(error.__cause__, RuleError):
            raise error.__cause__ from None
        raise RuleError(f"the text is not YAML: {error}") from None


def parse_rule(data: object) -> Rule:
    """Read one rule from plain data, as YAML gives it. Raises :class:`RuleError`."""
    return _rule(data, "")


def readings(rule: Rule) -> frozenset[Reading]:
    """Every file, section and column a rule reads.

    A project file's reader uses this to refuse a rule that names something
    no template has, or reads a table where the template has none, since no
    arm could ever pass it.
    """
    none: frozenset[Reading] = frozenset()
    if isinstance(rule, AllOf | AnyOf):
        return none.union(*(readings(inner) for inner in rule.rules))
    if isinstance(rule, Text):
        return frozenset({Reading(rule.file, rule.section, None, table=False)})
    if isinstance(rule, Rows):
        return _table_readings(rule.table, None, rule.where)
    values = (rule.left, *rule.limit.values)
    return none.union(
        *(_table_readings(v.table, v.column, v.where) for v in values if v.table is not None)
    )


def _table_readings(
    table: TableRef, column: str | None, where: tuple[Condition, ...]
) -> frozenset[Reading]:
    columns = {column, *(condition.column for condition in where)}
    for condition in where:
        if condition.limit is not None:
            columns.update(v.column for v in condition.limit.values if isinstance(v, ColumnRef))
    return frozenset(
        Reading(table.file, table.section, name, table=True) for name in {None, *columns}
    )


# ── Reading a rule ─────────────────────────────────────────────────────


def _rule(data: object, at: str) -> Rule:
    start = f"{at}: " if at else ""
    if not isinstance(data, dict):
        raise RuleError(f"{start}a rule is a mapping with exactly one of {', '.join(KINDS)}")
    if len(data) != 1 or next(iter(data)) not in KINDS:
        raise RuleError(f"{start}a rule has exactly one of {', '.join(KINDS)}")
    kind, body = next(iter(data.items()))
    here = _join(at, kind)
    if kind in ("all", "any"):
        if not isinstance(body, list) or not body:
            raise RuleError(f"{here}: needs a list of at least one rule")
        inner = tuple(_rule(item, f"{here}[{place}]") for place, item in enumerate(body, start=1))
        return AllOf(inner) if kind == "all" else AnyOf(inner)
    if kind == "rows":
        return _rows(_mapping(body, here), here)
    if kind == "compare":
        return _compare(_mapping(body, here), here)
    return _text(_mapping(body, here), here)


def _rows(body: dict[Any, Any], at: str) -> Rows:
    _known(body, at, ("file", "section", "where", "count"))
    table = _table(body, at)
    where = _where(body.get("where"), f"{at}.where")
    count = _count(body["count"], f"{at}.count") if "count" in body else Limit("at_least", (1,))
    return Rows(table, where, count)


def _compare(body: dict[Any, Any], at: str) -> Compare:
    _known(body, at, ("left", *OPS, *_OTHER_NAMES))
    if "left" not in body:
        raise RuleError(f"{at}: needs 'left'")
    limits = [key for key in body if key != "left"]
    if len(limits) != 1:
        raise RuleError(f"{at}: needs one limit: {', '.join(OPS)}")
    key = limits[0]
    op = _op(key)
    left = _value(body["left"], f"{at}.left")
    if op == "between":
        if not isinstance(body[key], list) or len(body[key]) != 2:
            raise RuleError(f"{at}: 'between' needs two values")
        right = tuple(_value(item, f"{at}.{key}") for item in body[key])
        low, high = right[0].number, right[1].number
        if low is not None and high is not None and low > high:
            raise RuleError(f"{at}: 'between' needs its lower value first")
    else:
        right = (_value(body[key], f"{at}.{key}"),)
    if all(value.kind == "number" for value in (left, *right)):
        raise RuleError(f"{at}: sets two plain numbers against each other")
    numbers = [value.number for value in right if value.number is not None]
    if _plain_count(left) and len(numbers) == len(right):
        settled = _settled(op, numbers)
        if settled is not None:
            shown = ", ".join(str(number) for number in numbers)
            shown = f"[{shown}]" if op == "between" else shown
            raise RuleError(f"{at}: '{key}: {shown}' is {settled}")
    if left.number is not None and op != "between" and _plain_count(right[0]):
        settled = _settled(_MIRROR[op], [left.number])
        if settled is not None:
            raise RuleError(
                f"{at}: with 'left: {left.number}', '{key}' a count of rows is {settled}"
            )
    return Compare(left, Limit(op, right))


# A limit read from the other side: "0 is at most the count" is "the count
# is at least 0".
_MIRROR = {
    "equals": "equals",
    "at_least": "at_most",
    "at_most": "at_least",
    "below": "above",
    "above": "below",
}


def _plain_count(value: Value) -> bool:
    """Whether a value is a count of rows, neither multiplied nor added to."""
    return value.kind == "count" and (value.times, value.plus) == (1, 0)


def _settled(op: str, numbers: list[Decimal]) -> str | None:
    """Whether a count of rows, which is 0, 1, 2 and so on, always or never meets a limit."""
    first = numbers[0]
    if (op == "at_least" and first <= 0) or (op == "above" and first < 0):
        return "always true"
    if (op in ("at_most", "equals") and first < 0) or (op == "below" and first <= 0):
        return "never true"
    if op == "equals" and first != first.to_integral_value():
        return "never true"
    if op == "between" and math.floor(numbers[1]) < max(math.ceil(first), 0):
        return "never true"
    return None


def _text(body: dict[Any, Any], at: str) -> Text:
    _known(body, at, ("file", "section", *_TEXT_TESTS))
    file = _name(body, at, "file")
    section = _name(body, at, "section") if "section" in body else None
    if not any(key in body for key in _TEXT_TESTS):
        raise RuleError(f"{at}: needs at least one of {', '.join(_TEXT_TESTS)}")
    min_words = body.get("min_words", 0)
    if "min_words" in body and (not _whole(min_words) or min_words < 1):
        raise RuleError(f"{at}: 'min_words' must be a whole number, 1 or more")
    phrases = {key: _phrases(body[key], at, key) if key in body else () for key in _WORD_TESTS[1:]}
    _not_both(phrases, at)
    return Text(file, section, phrases["has"], phrases["has_all"], phrases["lacks"], min_words)


def _where(data: object, at: str) -> tuple[Condition, ...]:
    if data is None:
        return ()
    if not isinstance(data, dict):
        raise RuleError(f"{at}: must map a column to its tests")
    for column in data:
        if not isinstance(column, str) or not words(column):
            raise RuleError(f"{at}: a column must be a name, not {column!r}")
    return tuple(_condition(column, tests, f"{at}.{column}") for column, tests in data.items())


def _condition(column: str, tests: object, at: str) -> Condition:
    if not isinstance(tests, dict):
        raise RuleError(f"{at}: must be a mapping of tests")
    if not tests:
        raise RuleError(f"{at}: needs at least one test")
    _known(tests, at, (*_WORD_TESTS, "filled", *OPS, *_OTHER_NAMES))
    limits = [key for key in tests if key not in (*_WORD_TESTS, "filled")]
    if len(limits) > 1:
        raise RuleError(f"{at}: takes one limit; use 'between' for a range")
    if "filled" in tests and not isinstance(tests["filled"], bool):
        raise RuleError(f"{at}: 'filled' must be true or false")
    phrases = {key: _phrases(tests[key], at, key) if key in tests else () for key in _WORD_TESTS}
    _not_both(phrases, at)
    if tests.get("filled") is False:
        for key in tests:
            if key not in ("filled", "lacks"):
                raise RuleError(f"{at}: an empty cell cannot also pass {key!r}")
    limit = _cell_limit(limits[0], tests[limits[0]], at) if limits else None
    if limit is not None and any(
        isinstance(v, ColumnRef) and same_label(v.column, column) for v in limit.values
    ):
        raise RuleError(f"{at}: is set against itself")
    return Condition(
        column,
        is_any=phrases["is"],
        has=phrases["has"],
        has_all=phrases["has_all"],
        lacks=phrases["lacks"],
        filled=tests.get("filled"),
        limit=limit,
    )


def _cell_limit(key: str, value: object, at: str) -> Limit[Decimal | dt.date | ColumnRef]:
    op = _op(key)
    if op == "between":
        if not isinstance(value, list) or len(value) != 2:
            raise RuleError(f"{at}: 'between' needs two values")
        low, high = _scalar(value[0]), _scalar(value[1])
        if isinstance(low, Decimal) and isinstance(high, Decimal):
            crossed = low > high
        elif isinstance(low, dt.date) and isinstance(high, dt.date):
            crossed = low > high
        else:
            raise RuleError(f"{at}: 'between' needs two numbers or two dates")
        if crossed:
            raise RuleError(f"{at}: 'between' needs its lower value first")
        return Limit(op, (low, high))
    if isinstance(value, dict) and set(value) == {"column"}:
        if not isinstance(value["column"], str) or not words(value["column"]):
            raise RuleError(f"{at}: 'column' must be a name")
        return Limit(op, (ColumnRef(value["column"]),))
    single = _scalar(value)
    if single is None:
        raise RuleError(f"{at}: {key!r} must be a number, a date or a column, not {value!r}")
    return Limit(op, (single,))


def _count(value: object, at: str) -> Limit[int]:
    if not isinstance(value, dict) or len(value) != 1:
        raise RuleError(f"{at}: must be a mapping with one limit")
    key, raw = next(iter(value.items()))
    _known(value, at, (*OPS, *_OTHER_NAMES))
    op = _op(key)
    numbers = raw if op == "between" else [raw]
    if op == "between" and (not isinstance(raw, list) or len(raw) != 2):
        raise RuleError(f"{at}: 'between' needs two values")
    if not all(_whole(number) and number >= 0 for number in numbers):
        raise RuleError(f"{at}: {key!r} must be a whole number, 0 or more")
    if op == "between" and numbers[0] > numbers[1]:
        raise RuleError(f"{at}: 'between' needs its lower value first")
    if (op, numbers[0]) == ("at_least", 0):
        raise RuleError(f"{at}: '{key}: 0' is always true")
    if (op, numbers[0]) == ("below", 0):
        raise RuleError(f"{at}: '{key}: 0' is never true")
    return Limit(op, tuple(numbers))


def _value(data: object, at: str) -> Value:
    number = _number(data)
    if number is not None:
        return Value("number", number=number)
    kinds = [key for key in data if key in AGGREGATES] if isinstance(data, dict) else []
    if not isinstance(data, dict) or len(kinds) != 1:
        raise RuleError(f"{at}: must be a number or one of {', '.join(AGGREGATES)}")
    _known(data, at, (*AGGREGATES, "times", "plus"))
    times = _number(data["times"]) if "times" in data else Decimal(1)
    plus = _number(data["plus"]) if "plus" in data else Decimal(0)
    if times is None:
        raise RuleError(f"{at}: 'times' must be a number")
    if times == 0:
        raise RuleError(f"{at}: 'times' must not be 0")
    if plus is None:
        raise RuleError(f"{at}: 'plus' must be a number")
    kind = kinds[0]
    here = f"{at}.{kind}"
    body = _mapping(data[kind], here)
    counted = kind == "count"
    _known(
        body,
        here,
        ("file", "section", "where") if counted else ("file", "section", "column", "where"),
    )
    return Value(
        kind,
        table=_table(body, here),
        column=None if counted else _name(body, here, "column"),
        where=_where(body.get("where"), f"{here}.where"),
        times=times,
        plus=plus,
    )


# ── Small readers ──────────────────────────────────────────────────────


def _join(at: str, name: str) -> str:
    return f"{at}.{name}" if at else name


def _mapping(data: object, at: str) -> dict[Any, Any]:
    if not isinstance(data, dict):
        raise RuleError(f"{at}: must be a mapping")
    return data


def _known(body: dict[Any, Any], at: str, keys: tuple[str, ...]) -> None:
    for key in body:
        if key not in keys:
            raise RuleError(f"{at}: does not know {key!r}")


def _table(body: dict[Any, Any], at: str) -> TableRef:
    return TableRef(_name(body, at, "file"), _name(body, at, "section"))


def _name(body: dict[Any, Any], at: str, key: str) -> str:
    if key not in body:
        raise RuleError(f"{at}: needs {key!r}")
    name = body[key]
    if not isinstance(name, str) or not words(name):
        raise RuleError(f"{at}: {key!r} must be a name")
    return name


def _phrases(value: object, at: str, key: str) -> tuple[str, ...]:
    items = value if isinstance(value, list) else [value]
    if not items:
        raise RuleError(f"{at}: {key!r} needs at least one phrase")
    for item in items:
        if not isinstance(item, str):
            raise RuleError(f"{at}: {key!r} must be text, not {item!r}")
        if not words(item):
            raise RuleError(f"{at}: {key!r} has no words: {item!r}")
    return tuple(items)


def _op(key: str) -> str:
    return _OTHER_NAMES.get(key, key)


def _whole(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _number(value: object) -> Decimal | None:
    """A number as YAML gives it, exactly; ``True`` and ``False`` are not numbers."""
    if isinstance(value, Decimal):
        return value if value.is_finite() else None
    if isinstance(value, bool) or not isinstance(value, int | float) or value != value:
        return None
    if isinstance(value, float) and value in (float("inf"), float("-inf")):
        return None
    return Decimal(str(value))


def _not_both(phrases: dict[str, tuple[str, ...]], at: str) -> None:
    """Refuse a phrase that is asked for and refused at once: no text passes that.

    ``is`` and ``has`` ask for one of their texts, so a refused phrase clashes
    only when every one of them holds it. ``has_all`` asks for each of its
    phrases, so one that holds it is enough.
    """
    for refused in phrases.get("lacks", ()):
        one_of = (phrases.get(key, ()) for key in ("is", "has"))
        clash = any(texts and all(holds(text, refused) for text in texts) for texts in one_of)
        if clash or any(holds(text, refused) for text in phrases.get("has_all", ())):
            raise RuleError(f"{at}: {refused!r} is both asked for and refused")


# ── Reading YAML strictly ──────────────────────────────────────────────

# A number written plainly: a sign, digits with no leading zero, and an
# optional decimal part.
_PLAIN_INT = re.compile(r"[-+]?(?:0|[1-9][0-9]*)")
_PLAIN_DECIMAL = re.compile(r"[-+]?(?:0|[1-9][0-9]*)\.[0-9]+")


class _StrictLoader(yaml.SafeLoader):
    """YAML's safe reader, refusing duplicate keys and numbers in other forms."""

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict[Any, Any]:
        seen: set[Any] = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=True)
            try:
                hash(key)
            except TypeError:
                raise yaml.constructor.ConstructorError(
                    None, None, "a key must be a single value", key_node.start_mark
                ) from RuleError(f"a key must be a single value, not {key!r}")
            if key in seen:
                raise yaml.constructor.ConstructorError(
                    None, None, f"{key!r} appears twice", key_node.start_mark
                ) from RuleError(f"{key!r} appears twice in one mapping")
            seen.add(key)
        return super().construct_mapping(node, deep=deep)


def _strict_int(loader: yaml.SafeLoader, node: yaml.Node) -> int:
    text = str(loader.construct_scalar(node))  # type: ignore[arg-type]
    if not _PLAIN_INT.fullmatch(text):
        raise yaml.constructor.ConstructorError(
            None, None, f"{text!r} is not a plain number", node.start_mark
        ) from RuleError(f"{text!r} is not a plain number; write it in quotes if it is text")
    return int(text)


def _strict_float(loader: yaml.SafeLoader, node: yaml.Node) -> Decimal:
    text = str(loader.construct_scalar(node))  # type: ignore[arg-type]
    if not _PLAIN_DECIMAL.fullmatch(text):
        raise yaml.constructor.ConstructorError(
            None, None, f"{text!r} is not a plain number", node.start_mark
        ) from RuleError(f"{text!r} is not a plain number; write it in quotes if it is text")
    return Decimal(text)


def _strict_day(loader: yaml.SafeLoader, node: yaml.Node) -> dt.date:
    try:
        return yaml.constructor.SafeConstructor.construct_yaml_timestamp(loader, node)  # type: ignore[arg-type]
    except ValueError:
        text = str(loader.construct_scalar(node))  # type: ignore[arg-type]
        raise yaml.constructor.ConstructorError(
            None, None, f"{text!r} is not a day", node.start_mark
        ) from RuleError(f"{text!r} is not a day on the calendar")


_StrictLoader.add_constructor("tag:yaml.org,2002:int", _strict_int)
_StrictLoader.add_constructor("tag:yaml.org,2002:float", _strict_float)
_StrictLoader.add_constructor("tag:yaml.org,2002:timestamp", _strict_day)


def _scalar(value: object) -> Decimal | dt.date | None:
    """A number or a day. A day with a time of day is neither."""
    if isinstance(value, dt.date) and not isinstance(value, dt.datetime):
        return value
    return _number(value)
