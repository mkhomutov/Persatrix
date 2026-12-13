"""Shared pieces of the EXP-002 checker's tests: four templates, a filled-in
workspace written against them, and short ways to build and apply a rule.

Shared by ``test_exp002_checker.py`` (when each kind of rule passes or
fails) and ``test_exp002_conditions.py`` (the pre-registration's conditions
2 and 3), so that neither file passes the 700-line warning. The pattern
mirrors ``_exp001_judge_test_helpers.py``: a private module beside the test
files, imported by name.
"""

from __future__ import annotations

from typing import Any

from evaluators.exp002.checker import Answer, apply
from evaluators.exp002.files import Workspace, workspace_of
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


def workspace(**changed: str) -> Workspace:
    """The filled-in workspace, with any file given by keyword replaced (``plan=...``)."""
    files = {**FILES, **{f"{name}.md": text for name, text in changed.items()}}
    return workspace_of(files, TEMPLATES)


def answer(data: Any, within: Workspace | None = None) -> Answer:
    return apply(parse_rule(data), within or workspace())


def passes(data: Any, within: Workspace | None = None) -> bool:
    return answer(data, within).passed


def rows_rule(where: dict[str, Any] | None = None, **count: Any) -> dict[str, Any]:
    body: dict[str, Any] = dict(TASKS)
    if where is not None:
        body["where"] = where
    if count:
        body["count"] = count
    return {"rows": body}


def plan_with(row: str) -> Workspace:
    return workspace(plan=PLAN + row + "\n")
