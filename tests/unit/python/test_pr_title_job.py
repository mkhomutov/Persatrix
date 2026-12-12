"""Pin what the ``Validate PR Title`` job checks of the title a squash merge
puts on ``main``.

The repository squashes with ``squash_merge_commit_title`` set to
``COMMIT_OR_PR_TITLE``: a PR with one commit lands under that commit's
subject, not the PR's title. So the title step also checks the subject of a
one-commit PR's commit, with the same types. The step's action does that when
``validateSingleCommit`` is on: it lists the PR's commits through the API and,
when exactly one is not a merge commit, checks that commit's subject as it
checks the title. Merge commits are left out because GitHub leaves them out
when it picks the squash title.

The action runs on GitHub, not here, so these tests read the workflow: they
fail when the option, the token or the permission the action lists commits
with is dropped, or the job is renamed.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "commitlint.yml"


def _job() -> dict[str, Any]:
    parsed = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    job: dict[str, Any] = parsed["jobs"]["commitlint"]
    return job


def _title_step() -> dict[str, Any]:
    [step] = [
        step
        for step in _job()["steps"]
        if "amannn/action-semantic-pull-request" in str(step.get("uses", ""))
    ]
    return step


def test_the_title_step_also_checks_a_one_commit_prs_commit_subject() -> None:
    # The action reads the input with JSON.parse, so it must be YAML's true,
    # which GitHub passes on as the text "true".
    assert _title_step()["with"].get("validateSingleCommit") is True


def test_the_title_step_can_list_the_prs_commits() -> None:
    """The action reads the PR's current title, and lists its commits, through
    the API with the job's token."""
    assert _title_step().get("env", {}).get("GITHUB_TOKEN") == "${{ secrets.GITHUB_TOKEN }}"
    assert _job()["permissions"].get("pull-requests") == "read"


def test_the_job_keeps_the_name_branch_protection_requires() -> None:
    protection = json.loads(
        (REPO_ROOT / "docs" / "methodology" / "branch-protection.json").read_text(encoding="utf-8")
    )
    assert _job()["name"] == "Validate PR Title"
    assert "Validate PR Title" in protection["contexts"]
