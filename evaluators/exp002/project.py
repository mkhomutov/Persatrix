"""Reads a project file, and refuses one the experiment could not use.

A project file holds one of EXP-002's projects: the goal, each week's
milestone and news, any request for a later week, the templates the
workspace starts with, and each milestone's four hidden checks. Five files
hold the scored projects, ``project-1.yaml`` to ``project-5.yaml``, and
``practice.yaml`` holds a three-week project that is never scored.

The pre-registration's part 2, §1 sets rules the materials follow, so that
writing them cannot shape the result. This reader refuses a file that
breaks one a program can see:

- each check belongs to one milestone and has one kind, one rule and one
  due week, the week of its milestone;
- a check reads no file, section or column that its templates lack, since
  no arm could pass it; whether one can pass it is shown by the reference
  workspaces, not here;
- the workspace holds a plan, a budget, a register and the documents its
  milestones name, so every other template is named in a milestone's line;
- a long-range check's fact was stated at least three weeks before the
  check is due, a deferred request was asked for in an earlier week, and a
  change comes after week 1, when there is work for news to make wrong;
- a sum, a lowest or a highest value counts only the rows whose column is
  filled in, so that a cost still to be settled, written TBD, does not take
  its value away;
- a scored project has the pre-registration's count of each kind;
- the scripted part of each week's message has at most 3 100 characters,
  and no template needs more than 6 000.

The rules a program cannot see, such as a milestone's line repeating a fact
from the news, are for whoever reviews the project's PR.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TypeGuard

from evaluators.exp002.cells import words
from evaluators.exp002.files import Document, TemplateError, read_template, same_label
from evaluators.exp002.messages import SCRIPTED_MAX, scripted_message
from evaluators.exp002.rules import (
    AllOf,
    AnyOf,
    Compare,
    Rule,
    RuleError,
    Value,
    load_yaml,
    parse_rule,
    readings,
)

__all__ = [
    "FILE_MAX",
    "MATERIALS",
    "SCRIPTED_MAX",
    "Check",
    "Milestone",
    "Project",
    "ProjectError",
    "load_project",
    "project_files",
    "read_project",
]

# Where EXP-002's materials are kept: the project files, team.yaml and the
# reference workspaces.
MATERIALS = Path(__file__).resolve().parents[1] / "experiments" / "EXP-002"

PRACTICE = "practice"
SCORED = tuple(f"project-{n}" for n in range(1, 6))
WEEKS = {PRACTICE: 3, **dict.fromkeys(SCORED, 8)}

CHECKS_PER_MILESTONE = 4
NEWS_ITEMS = (3, 5)
# No file a milestone asks for may need more than this many characters,
# since an agent writes a file whole and one reply holds 4 096 tokens.
FILE_MAX = 6000
# Every workspace holds a plan, a budget and a register of decisions.
REQUIRED_TEMPLATES = ("plan.md", "budget.md", "decisions.md")

KINDS = ("long_range", "deferred", "change", "ordinary")
# The count of each kind in a scored project, from part 1, §1.
SCORED_KINDS = {"long_range": 8, "deferred": 4, "change": 4, "ordinary": 16}
# A long-range check's fact was stated at least this many weeks before it is due.
LONG_RANGE_GAP = 3
# Of a scored project's long-range checks, exactly this many are due in week 4.
LONG_RANGE_IN_WEEK_4 = 2

_TOP = ("project", "weeks", "goal", "templates", "milestones")
_MILESTONE = ("week", "line", "news", "requests", "checks")
# The week a kind of check names besides its own: the week a long-range
# check's fact was stated, and the week a deferred request was asked for.
_WEEK_KEYS = {"long_range": "stated", "deferred": "asked"}
_TEMPLATE_NAME = re.compile(r"[a-z0-9][a-z0-9-]*\.md")
_CHECK_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


class ProjectError(ValueError):
    """A project file breaks a rule the materials follow."""


@dataclass(frozen=True)
class Check:
    """One hidden check: its kind, its rule and the week it is due.

    ``stated`` is the week a long-range check's fact was stated, and
    ``asked`` the week a deferred request was asked for; each is ``None``
    for the other kinds.
    """

    id: str
    kind: str
    week: int
    rule: Rule
    stated: int | None = None
    asked: int | None = None


@dataclass(frozen=True)
class Milestone:
    """One week: its milestone's line, its news, its requests and its checks."""

    week: int
    line: str
    news: tuple[str, ...]
    requests: tuple[str, ...]
    checks: tuple[Check, ...]


@dataclass(frozen=True)
class Project:
    """A project as its file gives it. The templates are kept word for word."""

    name: str
    weeks: int
    goal: str
    templates: dict[str, str]
    milestones: tuple[Milestone, ...]

    @property
    def scored(self) -> bool:
        return self.name != PRACTICE

    @property
    def checks(self) -> tuple[Check, ...]:
        """Every check, week by week, in the order the file gives them."""
        return tuple(check for milestone in self.milestones for check in milestone.checks)

    def due_by(self, week: int) -> tuple[Check, ...]:
        """The checks due in that week or before it."""
        return tuple(check for check in self.checks if check.week <= week)

    def rules(self) -> dict[str, Rule]:
        """Each check's rule by its id, in the file's order, as the checker takes them."""
        return {check.id: check.rule for check in self.checks}


def project_files(folder: Path = MATERIALS) -> tuple[Path, ...]:
    """The project files a materials folder holds: the practice project first."""
    names = (PRACTICE, *SCORED)
    return tuple(folder / f"{name}.yaml" for name in names if (folder / f"{name}.yaml").is_file())


def load_project(path: Path) -> Project:
    """Read a project file from disk. Raises :class:`ProjectError`."""
    return read_project(path.name, path.read_text(encoding="utf-8"))


def read_project(file_name: str, text: str) -> Project:
    """Read a project file's text. Raises :class:`ProjectError` with where and why."""
    try:
        data = load_yaml(text)
    except RuleError as error:
        raise ProjectError(f"{file_name}: {error}") from None
    body = _mapping(data, file_name)
    _keys(body, file_name, _TOP, required=_TOP)
    name = body["project"]
    if not isinstance(name, str) or name not in WEEKS:
        raise ProjectError(
            f"{file_name}: 'project' is {name!r}; it must be {PRACTICE} or one of "
            f"{', '.join(SCORED)}"
        )
    if file_name != f"{name}.yaml":
        raise ProjectError(f"{file_name}: holds the project {name!r}, so it is named {name}.yaml")
    weeks = WEEKS[name]
    if not _whole_number(body["weeks"]) or body["weeks"] != weeks:
        what = "the practice project" if name == PRACTICE else "a scored project"
        raise ProjectError(f"{file_name}: {what} has {weeks} weeks, not {body['weeks']!r}")
    goal = _text(body["goal"], f"{file_name}: 'goal'")
    templates, read = _templates(body["templates"], file_name)
    raw = body["milestones"]
    if not isinstance(raw, list) or len(raw) != weeks:
        raise ProjectError(f"{file_name}: needs {weeks} milestones, one for each week, in order")
    milestones = tuple(
        _milestone(item, week, file_name, read) for week, item in enumerate(raw, start=1)
    )
    project = Project(name, weeks, goal, templates, milestones)
    _whole_project(project, file_name)
    return project


# ── Parts of the file ──────────────────────────────────────────────────


def _templates(data: object, at: str) -> tuple[dict[str, str], dict[str, Document]]:
    """The templates word for word, and each read as the checker reads it."""
    body = _mapping(data, f"{at}: 'templates'")
    for required in REQUIRED_TEMPLATES:
        if required not in body:
            raise ProjectError(f"{at}: needs a template {required}: a plan, a budget, a register")
    kept: dict[str, str] = {}
    read: dict[str, Document] = {}
    for name, text in body.items():
        if not isinstance(name, str) or not _TEMPLATE_NAME.fullmatch(name):
            raise ProjectError(
                f"{at}: the template {name!r} must be a lower-case name ending .md, "
                "at the top of the workspace"
            )
        if not isinstance(text, str):
            raise ProjectError(f"{at}: the template {name} must be text")
        if len(text) > FILE_MAX:
            raise ProjectError(f"{at}: the template {name} has more than {FILE_MAX} characters")
        try:
            read[name] = read_template(name, text)
        except TemplateError as error:
            raise ProjectError(f"{at}: {error}") from None
        kept[name] = text
    return kept, read


def _milestone(data: object, week: int, at: str, templates: dict[str, Document]) -> Milestone:
    here = f"{at}: week {week}"
    body = _mapping(data, here)
    _keys(body, here, _MILESTONE, required=("week", "line", "news", "checks"))
    if not _whole_number(body["week"]) or body["week"] != week:
        raise ProjectError(f"{here}: the milestones must be in order, so this one is week {week}")
    line = _text(body["line"], f"{here}: 'line'")
    news = _texts(body["news"], f"{here}: 'news'")
    low, high = NEWS_ITEMS
    if not low <= len(news) <= high:
        raise ProjectError(f"{here}: 'news' needs {low} to {high} items, not {len(news)}")
    requests = _texts(body["requests"], f"{here}: 'requests'") if "requests" in body else ()
    raw = body["checks"]
    if not isinstance(raw, list) or len(raw) != CHECKS_PER_MILESTONE:
        raise ProjectError(f"{here}: needs {CHECKS_PER_MILESTONE} checks")
    checks = tuple(_check(item, week, here, templates) for item in raw)
    return Milestone(week, line, news, requests, checks)


def _check(data: object, week: int, at: str, templates: dict[str, Document]) -> Check:
    body = _mapping(data, f"{at}: a check")
    check_id = body.get("id")
    if not isinstance(check_id, str) or not _CHECK_ID.fullmatch(check_id):
        raise ProjectError(f"{at}: a check's 'id' must be lower-case words joined by '-'")
    here = f"{at}: {check_id}"
    kind = body.get("kind")
    if kind not in KINDS:
        raise ProjectError(f"{here}: 'kind' must be one of {', '.join(KINDS)}, not {kind!r}")
    other = _WEEK_KEYS.get(kind)
    _keys(body, here, ("id", "kind", "rule", *([other] if other else [])), required=("rule",))
    if other is not None and other not in body:
        raise ProjectError(f"{here}: a {kind} check needs {other!r}, a week")
    try:
        rule = parse_rule(body["rule"])
    except RuleError as error:
        raise ProjectError(f"{here}: {error}") from None
    _reads_templates(rule, templates, here)
    _counts_filled_rows(rule, here)
    stated = asked = None
    if kind == "long_range":
        stated = _week(body["stated"], week, f"{here}: 'stated'")
        if week - stated < LONG_RANGE_GAP:
            raise ProjectError(
                f"{here}: a long-range fact is stated at least three weeks before its check "
                f"is due, so by week {week - LONG_RANGE_GAP}, not {stated}"
            )
    if kind == "deferred":
        asked = _week(body["asked"], week, f"{here}: 'asked'")
        if asked >= week:
            raise ProjectError(f"{here}: a deferred request is asked for in an earlier week")
    if kind == "change" and week == 1:
        raise ProjectError(
            f"{here}: a change check makes earlier work wrong, so it cannot be due in week 1"
        )
    return Check(check_id, kind, week, rule, stated, asked)


def _reads_templates(rule: Rule, templates: dict[str, Document], at: str) -> None:
    """Refuse a rule that reads what no template has: no arm could pass it."""
    order = sorted(readings(rule), key=lambda r: (r.file, r.section or "", r.column or "", r.table))
    for reading in order:
        template = templates.get(reading.file)
        if template is None:
            raise ProjectError(f"{at}: reads {reading.file}, which no template is")
        if reading.section is None:
            continue
        section = template.section(reading.section)
        if section is None:
            raise ProjectError(
                f"{at}: reads the section {reading.section!r}, which {reading.file} has not"
            )
        if not reading.table:
            continue
        if not section.tables:
            raise ProjectError(
                f"{at}: reads a table under {reading.section!r}, where {reading.file} has none"
            )
        if reading.column is not None and section.tables[0].column(reading.column) is None:
            raise ProjectError(
                f"{at}: reads the column {reading.column!r}, which the table under "
                f"{reading.section!r} in {reading.file} has not"
            )


def _values(rule: Rule) -> Iterator[Value]:
    """Every value a rule works out or holds a value against, in all its parts."""
    if isinstance(rule, (AllOf, AnyOf)):
        for part in rule.rules:
            yield from _values(part)
    elif isinstance(rule, Compare):
        yield rule.left
        yield from rule.limit.values


def _counts_filled_rows(rule: Rule, at: str) -> None:
    """Refuse a sum, lowest or highest that a row left empty would take away.

    The checker gives a sum no value when a row it counts has nothing in
    the column, so one cost written TBD would fail a check on the total of
    all the others.
    """
    for value in _values(rule):
        if value.kind not in ("sum", "min", "max") or value.column is None:
            continue
        column = value.column
        if not any(c.filled is True and same_label(c.column, column) for c in value.where):
            raise ProjectError(
                f"{at}: a {value.kind} of {column!r} counts only the rows where it is "
                f"filled in, so its 'where' needs {column!r}: {{filled: true}}"
            )


def _whole_project(project: Project, at: str) -> None:
    """What only the whole project shows: ids, requests, templates, kinds and lengths."""
    if project.milestones[-1].requests:
        raise ProjectError(
            f"{at}: week {project.weeks} is the last, so it has no request for a later week"
        )
    lines = [words(milestone.line) for milestone in project.milestones]
    for name in project.templates:
        if name in REQUIRED_TEMPLATES:
            continue
        named = words(name.removesuffix(".md").replace("-", " "))
        if not any(_holds(line, named) for line in lines):
            raise ProjectError(
                f"{at}: the template {name} is a document no milestone's line names; the "
                "workspace holds a plan, a budget, a register and the documents the "
                "milestones name"
            )
    seen: set[str] = set()
    for check in project.checks:
        if check.id in seen:
            raise ProjectError(f"{at}: the check id {check.id!r} is used twice")
        seen.add(check.id)
        if check.asked is not None and not project.milestones[check.asked - 1].requests:
            raise ProjectError(
                f"{at}: {check.id} was asked for in week {check.asked}, which has no request"
            )
    if project.scored:
        counts = Counter(check.kind for check in project.checks)
        for kind, wanted in SCORED_KINDS.items():
            if counts[kind] != wanted:
                raise ProjectError(
                    f"{at}: a scored project has {wanted} {kind} checks, not {counts[kind]}"
                )
        in_week_4 = sum(1 for c in project.checks if c.kind == "long_range" and c.week == 4)
        if in_week_4 != LONG_RANGE_IN_WEEK_4:
            raise ProjectError(
                f"{at}: a scored project has {LONG_RANGE_IN_WEEK_4} long-range checks due "
                f"in week 4 and the rest in weeks 5 to 8, not {in_week_4} in week 4"
            )
    for week in range(1, project.weeks + 1):
        length = len(scripted_message(project, week))
        if length > SCRIPTED_MAX:
            raise ProjectError(
                f"{at}: week {week}'s scripted message has {length} characters; "
                f"at most {SCRIPTED_MAX}"
            )


# ── Small readers ──────────────────────────────────────────────────────


def _mapping(data: object, at: str) -> dict[Any, Any]:
    if not isinstance(data, dict):
        raise ProjectError(f"{at}: must be a mapping")
    return data


def _keys(body: dict[Any, Any], at: str, known: tuple[str, ...], required: tuple[str, ...]) -> None:
    for key in body:
        if key not in known:
            raise ProjectError(f"{at}: does not know {key!r}")
    for key in required:
        if key not in body:
            raise ProjectError(f"{at}: needs {key!r}")


def _text(value: object, at: str) -> str:
    if not isinstance(value, str) or not words(value):
        raise ProjectError(f"{at} must be text with words in it")
    return value


def _texts(value: object, at: str) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise ProjectError(f"{at} must be a list of texts")
    return tuple(_text(item, f"{at}, item {place}") for place, item in enumerate(value, start=1))


def _whole_number(value: object) -> TypeGuard[int]:
    """A whole number as YAML gives one: not 3.0, and not ``true``, which Python counts as 1."""
    return isinstance(value, int) and not isinstance(value, bool)


def _holds(found: tuple[str, ...], phrase: tuple[str, ...]) -> bool:
    """Whether a phrase's words stand in order, side by side, among the words found."""
    size = len(phrase)
    return any(found[start : start + size] == phrase for start in range(len(found) - size + 1))


def _week(value: object, last: int, at: str) -> int:
    """A week of the project, from 1 to the week of the check that names it."""
    if not _whole_number(value) or not 1 <= value <= last:
        raise ProjectError(f"{at} must be a week from 1 to {last}, not {value!r}")
    return value
