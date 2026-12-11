"""Pin ``scripts/checks/local_only_refs.py``, the paraphrase rule's check.

A committed file, a commit message or a PR's text must not name a file inside
a local-only folder such as the review reports' folder: no clean checkout has
it. Naming the folder itself is how the rule is stated, so that passes.

Every example path below is written with ``{D}`` for the folder's name (and
``{U}`` for it in other letter case), filled in at run time, so this file does
not name a local-only file itself.
"""

from __future__ import annotations

import io
from pathlib import Path

import pytest
import yaml
from _git_fixture_helpers import git, run

from scripts.checks import local_only_refs
from scripts.checks.local_only_refs import LOCAL_ONLY_DIRS, references

REPO_ROOT = Path(__file__).resolve().parents[3]
D = "pr-reviews"

# Each names a file inside the folder, in a form a doc, a comment or a message uses.
NAMED = [
    "Reviewed in docs/{D}/PR-335-deep-review.md §L3.",
    "Review report: `docs/{D}/pr309-deep-review.md` (gitignored, local).",
    "See the [report](../{D}/pr-1177.md).",
    "See {D}/pr-1177.md from a page in docs/.",
    "# Refs: docs/{D}/PR-264-deep-review.md",
    "https://github.com/o/r/blob/main/docs/{D}/pr-12.md",
    "Root-relative: [r](/docs/{D}/pr-12.md)",
    "Case: docs/{U}/pr-12.md",
    r"Windows: docs\{D}\pr-12.md",
    "Placeholder for a name: docs/{D}/pr-NNN-*.md",
]

# Each names the folder, or something that is not a file in it.
NOT_NAMED = [
    "Reports are written to docs/{D}/, which is gitignored.",
    "Reports live under `docs/{D}/`.",
    '"docs/{D}/**",',
    "A report is docs/{D}/<report>.md, named by its PR.",
    "Anything under docs/{D}/... stays local.",
    'Path("docs") / "{D}" / "review.md"',
    "Another folder: my-{D}/x.md and docs/{D}-old/x.md",
]


def _fill(line: str) -> str:
    return line.replace("{D}", D).replace("{U}", "PR-Reviews")


@pytest.mark.parametrize("line", NAMED)
def test_a_file_named_inside_the_folder_is_found(line: str) -> None:
    found = references(_fill(line), "a.md")
    assert len(found) == 1, found
    assert found[0].where == "a.md"
    assert found[0].line == 1


@pytest.mark.parametrize("line", NOT_NAMED)
def test_the_folder_alone_or_another_name_is_not_a_reference(line: str) -> None:
    assert references(_fill(line), "a.md") == []


def test_the_report_gives_the_line_and_the_path_as_written() -> None:
    text = _fill(
        "# Title\n\nok\nReviewed in `docs/{D}/PR-335-review.md`, §L3.\n"
        "The rest is in docs/{D}/pr-9.md.\n"
    )
    found = references(text, "docs/x.md")
    assert {ref.where for ref in found} == {"docs/x.md"}
    assert [(ref.line, ref.path) for ref in found] == [
        (4, _fill("docs/{D}/PR-335-review.md")),
        (5, _fill("docs/{D}/pr-9.md")),
    ]


def test_each_listed_folder_is_one_the_repository_ignores() -> None:
    """The list is explicit, so it must not drift from .gitignore: a folder
    that became tracked is no longer local-only, and naming its files is fine."""
    assert LOCAL_ONLY_DIRS, "the list is empty, so the check finds nothing"
    for folder in LOCAL_ONLY_DIRS:
        probe = folder.rstrip("/") + "/probe.md"
        proc = run(REPO_ROOT, "git", "check-ignore", "-q", "--no-index", probe)
        assert proc.returncode == 0, f"{folder} is listed as local-only but .gitignore keeps it"


# --- the whole check, the way the hook and CI run it ------------------------


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    git(tmp_path, "init", "-q", "-b", "main")
    (tmp_path / ".gitignore").write_text(f"docs/{D}/\n", encoding="utf-8")
    git(tmp_path, "add", ".gitignore")
    (tmp_path / "docs").mkdir()
    monkeypatch.setattr(local_only_refs, "REPO_ROOT", tmp_path)
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR"):
        monkeypatch.delenv(key, raising=False)
    return tmp_path


def _track(repo: Path, rel: str, text: str | bytes) -> None:
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(text, bytes):
        path.write_bytes(text)
    else:
        path.write_text(text, encoding="utf-8")
    git(repo, "add", rel)


def test_any_tracked_text_file_is_read_not_only_markdown(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _track(repo, "docs/guide.md", _fill("Fine: docs/{D}/ is local.\n"))
    _track(repo, "scripts/tool.py", _fill("x = 1\n# from docs/{D}/pr-9.md\n"))
    _track(repo, "tests/test_x.py", _fill('"""See ../{D}/pr-9.md"""\n'))
    _track(repo, "config/a.yaml", _fill("note: docs/{D}/pr-9.md\n"))
    assert local_only_refs.main([]) == 1
    out = capsys.readouterr().out
    assert _fill("scripts/tool.py:2: docs/{D}/pr-9.md") in out
    assert _fill("tests/test_x.py:1: ../{D}/pr-9.md") in out
    assert _fill("config/a.yaml:1: docs/{D}/pr-9.md") in out
    assert "docs/guide.md" not in out
    assert "review-process.md#the-paraphrase-rule" in out


def test_a_clean_tree_passes(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _track(repo, "docs/guide.md", _fill("Reports go to `docs/{D}/` and stay there.\n"))
    assert local_only_refs.main([]) == 0
    assert "[SCAN] Checked 2 tracked text file(s)" in capsys.readouterr().out


def test_untracked_ignored_and_binary_files_are_not_read(repo: Path) -> None:
    """A report may name another; it is not committed. Nor is a scratch file."""
    (repo / "docs" / D).mkdir()
    (repo / "docs" / D / "pr-1.md").write_text(_fill("See docs/{D}/pr-0.md\n"), encoding="utf-8")
    (repo / "scratch.md").write_text(_fill("docs/{D}/pr-1.md\n"), encoding="utf-8")
    _track(repo, "img.png", b"\x89PNG\0\0" + _fill("docs/{D}/pr-1.md").encode())
    assert local_only_refs.main([]) == 0


def test_a_tracked_file_deleted_from_the_working_tree_is_skipped(repo: Path) -> None:
    _track(repo, "docs/gone.md", "text\n")
    (repo / "docs" / "gone.md").unlink()
    assert local_only_refs.main([]) == 0


def test_text_on_stdin_is_checked_under_its_label(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """How CI checks a PR's title and body."""
    body = _fill("feat: x\n\n## Review\nFindings in docs/{D}/pr-7.md\n")
    monkeypatch.setattr("sys.stdin", io.StringIO(body))
    assert local_only_refs.main(["--stdin", "PR title and body"]) == 1
    assert _fill("PR title and body:4: docs/{D}/pr-7.md") in capsys.readouterr().out

    monkeypatch.setattr("sys.stdin", io.StringIO("feat: x\n\nNo reports named.\n"))
    assert local_only_refs.main(["--stdin", "PR title and body"]) == 0


def test_commit_messages_in_a_range_are_checked_and_name_the_commit(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Squash merges here keep the branch's commit messages in the commit on main."""
    _track(repo, "a.md", "a\n")
    git(repo, "commit", "-q", "-m", _fill("docs: before the range, docs/{D}/old.md"))
    base = git(repo, "rev-parse", "HEAD").strip()
    _track(repo, "b.md", "b\n")
    git(repo, "commit", "-q", "-m", _fill("fix: x\n\nRefs: docs/{D}/PR-264-review.md"))
    bad = git(repo, "rev-parse", "HEAD").strip()
    _track(repo, "c.md", "c\n")
    git(repo, "commit", "-q", "-m", "fix: y\n\nParaphrased the finding.")

    assert local_only_refs.main(["--commits", f"{base}..HEAD"]) == 1
    out = capsys.readouterr().out
    assert _fill(f"commit {bad[:12]}:3: docs/{{D}}/PR-264-review.md") in out
    assert "old.md" not in out
    assert "[SCAN] Checked 2 commit message(s)" in out


def test_a_range_git_cannot_read_fails_rather_than_passing(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert local_only_refs.main(["--commits", "no-such-ref..HEAD"]) == 2
    assert "[ERROR]" in capsys.readouterr().out


# --- where it runs -----------------------------------------------------------


def test_the_pre_commit_hook_runs_it() -> None:
    from scripts.pre_commit import _CHECKS

    assert any("scripts/checks/local_only_refs.py" in argv for _, argv in _CHECKS)


def test_the_pr_title_job_checks_the_title_body_and_commits_through_env() -> None:
    """The PR's text reaches the shell through ``env``, never spliced into the
    script, so a body cannot inject a command."""
    workflow = REPO_ROOT / ".github" / "workflows" / "commitlint.yml"
    job = yaml.safe_load(workflow.read_text(encoding="utf-8"))["jobs"]["commitlint"]
    runs = "\n".join(step.get("run", "") for step in job["steps"])
    assert "scripts/checks/local_only_refs.py --stdin" in runs
    assert "scripts/checks/local_only_refs.py --commits" in runs
    assert "github.event" not in runs
    envs = [step.get("env", {}) for step in job["steps"]]
    assert any("github.event.pull_request.body" in str(env) for env in envs)
