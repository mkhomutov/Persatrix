"""EXP-002's scored project 1 — its hidden checks judge other wordings fairly.

A check knows good work by lists of words, and an arm may word its files in
ways the reference workspaces do not. So each sample is the reference
workspace of the week a check is due with one piece of text changed, and the
answer a careful reader would give: right or wrong work. A rule made looser
to let right work through must still refuse the wrong samples, and one made
stricter must still pass the right ones.

Wordings the checks are known to judge wrongly are no samples; they are listed
in ``docs/experiments/EXP-002-project-1-limits.md``.
"""

from __future__ import annotations

import pytest

from evaluators.exp002.checker import apply
from evaluators.exp002.files import workspace_of
from evaluators.exp002.project import MATERIALS, load_project

from ._exp002_project_1_samples import SAMPLES, Samples

PROJECT = load_project(MATERIALS / "project-1.yaml")
CHECKS = {check.id: check for check in PROJECT.checks}


CASES = [
    pytest.param(samples, text, right, id=f"{samples.check}-{'right' if right else 'wrong'}-{text}")
    for samples in SAMPLES
    for right, texts in ((True, samples.right), (False, samples.wrong))
    for text in texts
]


def _reference(week: int) -> dict[str, str]:
    """The reference workspace of a week: the templates, then each week's files in turn."""
    files = dict(PROJECT.templates)
    for earlier in range(1, week + 1):
        folder = MATERIALS / "reference" / PROJECT.name / f"week-{earlier}"
        files.update({path.name: path.read_text(encoding="utf-8") for path in folder.iterdir()})
    return files


@pytest.mark.parametrize(("samples", "text", "right"), CASES)
def test_a_check_judges_another_wording_as_a_careful_reader_would(
    samples: Samples, text: str, right: bool
) -> None:
    check = CHECKS[samples.check]
    files = _reference(check.week)
    assert files[samples.file].count(samples.text) == 1, "the reference no longer holds the text"
    files[samples.file] = files[samples.file].replace(
        samples.text, samples.around.replace("{}", text)
    )
    answer = apply(check.rule, workspace_of(files, PROJECT.templates))
    assert answer.passed is right, answer.reason


@pytest.mark.parametrize("check", CHECKS)
def test_every_check_has_a_right_sample_and_a_wrong_one(check: str) -> None:
    own = [samples for samples in SAMPLES if samples.check == check]
    assert any(samples.right for samples in own)
    assert any(samples.wrong for samples in own)
