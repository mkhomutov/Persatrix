"""Pin ``scripts/checks/local_only_refs.py``, the paraphrase rule's check.

A committed file, a commit message or a PR's text must not name a file inside
a local-only folder such as the review reports' folder: no clean checkout has
it. Naming the folder itself is how the rule is stated, so that passes.

Every example path below is written with ``{D}`` for the folder's name (and
``{U}`` for it in other letter case), filled in at run time, so this file does
not name a local-only file itself. The report names are invented: a real
report's file name is not repeated here either.
"""

from __future__ import annotations

import io
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml
from _git_fixture_helpers import git, run

from scripts.checks import SKIPPED, local_only_refs
from scripts.checks.local_only_refs import LOCAL_ONLY_DIRS, references, scan_commits

REPO_ROOT = Path(__file__).resolve().parents[3]
D = "pr-reviews"

# Each names a file inside the folder, in a form a doc, a comment or a message uses.
NAMED = [
    "Reviewed in docs/{D}/PR-0-deep-review.md §L3.",
    "Review report: `docs/{D}/pr0-deep-review.md` (gitignored, local).",
    "See the [report](../{D}/pr-0.md).",
    "See {D}/pr-0.md from a page in docs/.",
    "# Refs: docs/{D}/PR-1-deep-review.md",
    "https://github.com/o/r/blob/main/docs/{D}/pr-0.md",
    "Root-relative: [r](/docs/{D}/pr-0.md)",
    "Case: docs/{U}/pr-0.md",
    r"Windows: docs\{D}\pr-0.md",
    r"A name that starts like an escape: docs\{D}\new-review.md",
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
    # A string escape after the folder's name is not a file name.
    r'(root / ".gitignore").write_text("docs/{D}/\n")',
    r"printf 'docs/{D}\n' >> .gitignore",
    r'"docs/{D}/\t# local",',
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
        "# Title\n\nok\nReviewed in `docs/{D}/PR-0-review.md`, §L3.\n"
        "The rest is in docs/{D}/pr-2.md.\n"
    )
    found = references(text, "docs/x.md")
    assert {ref.where for ref in found} == {"docs/x.md"}
    assert [(ref.line, ref.path) for ref in found] == [
        (4, _fill("docs/{D}/PR-0-review.md")),
        (5, _fill("docs/{D}/pr-2.md")),
    ]


def test_line_numbers_count_newlines_only() -> None:
    """A form feed or a record separator inside a line does not start a new one."""
    text = _fill("a\x0cb\nc\x1cd\r\nsee docs/{D}/pr-0.md\r\n")
    assert [(ref.line, ref.path) for ref in references(text, "x")] == [
        (3, _fill("docs/{D}/pr-0.md"))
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


@pytest.mark.parametrize("argv", [[], ["--staged"]], ids=["working-tree", "staged"])
def test_any_tracked_text_file_is_read_not_only_markdown(
    repo: Path, capsys: pytest.CaptureFixture[str], argv: list[str]
) -> None:
    _track(repo, "docs/guide.md", _fill("Fine: docs/{D}/ is local.\n"))
    _track(repo, "scripts/tool.py", _fill("x = 1\n# from docs/{D}/pr-2.md\n"))
    _track(repo, "tests/test_x.py", _fill('"""See ../{D}/pr-2.md"""\n'))
    _track(repo, "config/a.yaml", _fill("note: docs/{D}/pr-2.md\n"))
    assert local_only_refs.main(argv) == 1
    out = capsys.readouterr().out
    assert _fill("scripts/tool.py:2: docs/{D}/pr-2.md") in out
    assert _fill("tests/test_x.py:1: ../{D}/pr-2.md") in out
    assert _fill("config/a.yaml:1: docs/{D}/pr-2.md") in out
    assert "docs/guide.md" not in out
    assert "review-process.md#the-paraphrase-rule" in out


@pytest.mark.parametrize("argv", [[], ["--staged"]], ids=["working-tree", "staged"])
def test_a_clean_tree_passes(
    repo: Path, capsys: pytest.CaptureFixture[str], argv: list[str]
) -> None:
    _track(repo, "docs/guide.md", _fill("Reports go to `docs/{D}/` and stay there.\n"))
    assert local_only_refs.main(argv) == 0
    assert "[SCAN] Checked 2 tracked text file(s)" in capsys.readouterr().out


@pytest.mark.parametrize("argv", [[], ["--staged"]], ids=["working-tree", "staged"])
def test_untracked_ignored_and_binary_files_are_not_read(repo: Path, argv: list[str]) -> None:
    """A report may name another; it is not committed. Nor is a scratch file."""
    (repo / "docs" / D).mkdir()
    (repo / "docs" / D / "pr-1.md").write_text(_fill("See docs/{D}/pr-0.md\n"), encoding="utf-8")
    (repo / "scratch.md").write_text(_fill("docs/{D}/pr-1.md\n"), encoding="utf-8")
    _track(repo, "img.png", b"\x89PNG\0\0" + _fill("docs/{D}/pr-1.md").encode())
    assert local_only_refs.main(argv) == 0


def test_a_tracked_file_deleted_from_the_working_tree_is_skipped(repo: Path) -> None:
    _track(repo, "docs/gone.md", "text\n")
    (repo / "docs" / "gone.md").unlink()
    assert local_only_refs.main([]) == 0


def test_staged_reads_what_the_commit_takes_not_the_working_copy(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The hook passes --staged: a commit takes the index, which may differ
    from the working copy in either direction."""
    _track(repo, "README.md", _fill("See docs/{D}/pr-0.md\n"))
    (repo / "README.md").write_text("Paraphrased, not staged yet.\n", encoding="utf-8")
    _track(repo, "docs/guide.md", "Clean.\n")
    (repo / "docs" / "guide.md").write_text(_fill("Draft: docs/{D}/pr-1.md\n"), encoding="utf-8")

    assert local_only_refs.main(["--staged"]) == 1
    out = capsys.readouterr().out
    assert _fill("README.md:1: docs/{D}/pr-0.md") in out
    assert "docs/guide.md" not in out
    assert "(staged copies)" in out

    assert local_only_refs.main([]) == 1
    out = capsys.readouterr().out
    assert _fill("docs/guide.md:1: docs/{D}/pr-1.md") in out
    assert "README.md" not in out


def test_staged_reads_only_blobs(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A submodule entry names a commit, not a file: it is not read even when
    that commit is in this repository. An entry whose blob is missing is skipped."""
    git(repo, "commit", "-q", "--allow-empty", "-m", _fill("docs: see docs/{D}/pr-0.md"))
    head = git(repo, "rev-parse", "HEAD").strip()
    git(repo, "update-index", "--add", "--cacheinfo", f"160000,{head},vendor/sub")
    git(repo, "update-index", "--add", "--cacheinfo", f"100644,{'1' * 40},ghost.md")
    _track(repo, "docs/guide.md", "Clean.\n")
    assert local_only_refs.main(["--staged"]) == 0
    assert "Checked 2 tracked text file(s) (staged copies)" in capsys.readouterr().out


@pytest.mark.parametrize("argv", [[], ["--staged"]], ids=["working-tree", "staged"])
def test_a_tracked_link_into_the_folder_is_a_reference(
    repo: Path, capsys: pytest.CaptureFixture[str], argv: list[str]
) -> None:
    """Git stores a link as its target's path, and CI's checkout has no report
    for it to reach. Where the report exists, its text is not what is read."""
    (repo / "docs" / D).mkdir()
    (repo / "docs" / D / "pr-0.md").write_text(_fill("See docs/{D}/pr-1.md\n"), encoding="utf-8")
    try:
        os.symlink(_fill("{D}/pr-0.md"), repo / "docs" / "latest.md")
        os.symlink(_fill("{D}/pr-2.md"), repo / "docs" / "dangling.md")
    except OSError:
        pytest.skip("this system cannot make a symlink")
    git(repo, "add", "docs/latest.md", "docs/dangling.md")
    assert local_only_refs.main(argv) == 1
    out = capsys.readouterr().out
    assert _fill("docs/latest.md:1: {D}/pr-0.md") in out
    assert _fill("docs/dangling.md:1: {D}/pr-2.md") in out
    assert "pr-1.md" not in out


def test_a_file_name_that_is_not_utf8_is_still_read(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Linux allows any bytes in a name; macOS's file system refuses them."""
    name = os.fsdecode(b"x\xff.md")
    try:
        (repo / name).write_text(_fill("docs/{D}/pr-0.md\n"), encoding="utf-8")
    except (OSError, UnicodeEncodeError):
        pytest.skip("this file system refuses a name that is not UTF-8")
    git(repo, "add", name)
    assert local_only_refs.main([]) == 1
    assert _fill("x\ufffd.md:1: docs/{D}/pr-0.md") in capsys.readouterr().out


@pytest.mark.parametrize("failing", ["ls-files", "cat-file"])
def test_staged_copies_git_cannot_read_are_a_skip_that_says_so(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], failing: str
) -> None:
    """The hook repeats a skip's last line; it must name the real cause. Git can
    fail listing the index or reading the blobs it lists (each has a 10 s limit)."""
    real = local_only_refs.git_bytes

    def git_bytes(repo_root: Path, *args: str, **kwargs: Any) -> bytes | None:
        return None if args[0] == failing else real(repo_root, *args, **kwargs)

    _track(repo, "a.md", "clean\n")
    monkeypatch.setattr(local_only_refs, "git_bytes", git_bytes)
    assert local_only_refs.main(["--staged"]) == SKIPPED
    assert "git could not read the tracked files" in capsys.readouterr().out


def _stdin(text: str) -> io.TextIOWrapper:
    """A stand-in stdin with the bytes underneath it, as a real pipe has."""
    return io.TextIOWrapper(io.BytesIO(text.encode("utf-8")), encoding="utf-8")


def test_text_on_stdin_is_checked_under_its_label(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """How CI checks a PR's title and body."""
    body = _fill("feat: x\n\n## Review\nFindings in docs/{D}/pr-0.md\n")
    monkeypatch.setattr("sys.stdin", _stdin(body))
    assert local_only_refs.main(["--stdin", "PR title and body"]) == 1
    assert _fill("PR title and body:4: docs/{D}/pr-0.md") in capsys.readouterr().out

    monkeypatch.setattr("sys.stdin", _stdin("feat: x\n\nNo reports named.\n"))
    assert local_only_refs.main(["--stdin", "PR title and body"]) == 0


def test_stdin_is_read_as_utf8_whatever_the_locale() -> None:
    """Git writes a commit message in UTF-8, and on Windows Python reads a pipe
    in the ANSI code page, such as cp1252, which cannot decode every UTF-8
    byte (the second byte of "Á" is one). The commit-msg hook runs this check
    on every commit, so such a message must be read, not refused with a
    traceback."""
    script = REPO_ROOT / "scripts" / "checks" / "local_only_refs.py"
    env = {key: value for key, value in os.environ.items() if key != "PYTHONUTF8"}
    env["PYTHONIOENCODING"] = "cp1252"

    def check(text: str) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(
            [sys.executable, str(script), "--stdin", "commit message"],
            input=text.encode("utf-8"),
            capture_output=True,
            env=env,
        )

    clean = check("docs: thanks to Ángel\n")
    assert clean.returncode == 0, clean.stdout + clean.stderr
    named = check(_fill("fix: Ángel's note\n\nRefs: docs/{D}/pr-0.md\n"))
    assert named.returncode == 1, named.stdout + named.stderr
    assert _fill("commit message:3: docs/{D}/pr-0.md").encode() in named.stdout


def test_commit_messages_in_a_range_are_checked_and_name_the_commit(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Squash merges here keep the branch's commit messages in the commit on main."""
    _track(repo, "a.md", "a\n")
    git(repo, "commit", "-q", "-m", _fill("docs: before the range, docs/{D}/old.md"))
    base = git(repo, "rev-parse", "HEAD").strip()
    _track(repo, "b.md", "b\n")
    git(repo, "commit", "-q", "-m", _fill("fix: x\n\nRefs: docs/{D}/PR-1-review.md"))
    bad = git(repo, "rev-parse", "HEAD").strip()
    _track(repo, "c.md", "c\n")
    git(repo, "commit", "-q", "-m", "fix: y\n\nParaphrased the finding.")

    assert local_only_refs.main(["--commits", f"{base}..HEAD"]) == 1
    out = capsys.readouterr().out
    assert _fill(f"commit {bad[:12]}:3: docs/{{D}}/PR-1-review.md") in out
    assert "old.md" not in out
    assert "[SCAN] Checked 2 commit message(s)" in out


def test_a_message_holding_a_record_separator_is_read_whole(repo: Path) -> None:
    _track(repo, "a.md", "a\n")
    git(repo, "commit", "-q", "-m", "docs: base")
    base = git(repo, "rev-parse", "HEAD").strip()
    _track(repo, "b.md", "b\n")
    git(repo, "commit", "-q", "-m", _fill("fix: x\n\nsee\x1e docs/{D}/pr-0.md"))
    scanned = scan_commits(repo, f"{base}..HEAD")
    assert scanned is not None
    count, found = scanned
    assert (count, [(ref.line, ref.path) for ref in found]) == (1, [(3, _fill("docs/{D}/pr-0.md"))])


def test_a_range_git_cannot_read_fails_rather_than_passing(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert local_only_refs.main(["--commits", "no-such-ref..HEAD"]) == 2
    assert "[ERROR]" in capsys.readouterr().out


# --- where it runs -----------------------------------------------------------


def test_the_pre_commit_hook_runs_it() -> None:
    from scripts.pre_commit import _CHECKS

    assert any(
        "scripts/checks/local_only_refs.py" in argv and "--staged" in argv for _, argv in _CHECKS
    )


def _pr_text_workflow() -> tuple[dict[Any, Any], list[dict[str, Any]]]:
    workflow = REPO_ROOT / ".github" / "workflows" / "commitlint.yml"
    parsed = yaml.safe_load(workflow.read_text(encoding="utf-8"))
    return parsed, parsed["jobs"]["commitlint"]["steps"]


def test_the_pr_title_job_checks_the_title_body_and_commits_through_env() -> None:
    """The PR's text reaches the shell through ``env``, never spliced into the
    script, so a body cannot inject a command."""
    _, steps = _pr_text_workflow()
    runs = "\n".join(step.get("run", "") for step in steps)
    assert "github.event" not in runs
    envs = [step.get("env", {}) for step in steps]
    assert any("github.event.pull_request.body" in str(env) for env in envs)


def test_the_pr_title_job_reruns_on_an_edit_and_cannot_be_waved_through() -> None:
    parsed, steps = _pr_text_workflow()
    # PyYAML reads the bare key `on` as True.
    assert "edited" in parsed[True]["pull_request"]["types"]
    assert "continue-on-error" not in parsed["jobs"]["commitlint"]
    assert not [step for step in steps if "continue-on-error" in step]
    [checkout] = [
        step for step in steps if str(step.get("uses", "")).startswith("actions/checkout")
    ]
    assert checkout["with"]["fetch-depth"] == 0
    # The default ref is the merge ref; HEAD^1..HEAD^2 means the PR's commits only there.
    assert "ref" not in checkout["with"]
    # Run even when the title check before them fails, so one red run lists everything.
    title = next(
        i for i, step in enumerate(steps) if "semantic-pull-request" in step.get("uses", "")
    )
    assert steps[title + 1 :], "nothing runs after the title check"
    assert all("!cancelled()" in step.get("if", "") for step in steps[title + 1 :])


@pytest.mark.skipif(shutil.which("bash") is None, reason="the step is a bash script")
@pytest.mark.parametrize("failing", ["", "--stdin", "--commits", "--stdin --commits"])
def test_the_pr_text_step_fails_when_either_check_fails(tmp_path: Path, failing: str) -> None:
    """Run the step's own script, as GitHub does (``bash -e``), with a stand-in
    ``python`` that logs what it is given and fails the checks named in FAIL."""
    _, steps = _pr_text_workflow()
    [step] = [step for step in steps if "local_only_refs.py" in step.get("run", "")]
    script = tmp_path / "step.sh"
    script.write_text(step["run"], encoding="utf-8")
    stub = tmp_path / "bin" / "python"
    stub.parent.mkdir()
    stub.write_text(
        "#!/usr/bin/env bash\n"
        'printf \'%s\\n\' "$*" >> "$LOG"\n'
        'if [ "$2" = --stdin ]; then cat >> "$LOG"; fi\n'
        'case " $FAIL " in *" $2 "*) exit 1 ;; esac\n',
        encoding="utf-8",
    )
    stub.chmod(0o755)
    log = tmp_path / "log.txt"
    # The step's own env block, filled in as GitHub would: an expression this
    # table does not know is a KeyError, so the title and body cannot be read
    # from anything else, or left out.
    event = {
        "${{ github.event.pull_request.title }}": "ci: the title",
        "${{ github.event.pull_request.body }}": "the body text",
    }
    env = {key: value for key, value in os.environ.items() if not key.startswith("PR_")}
    env.update({key: event[expr] for key, expr in step["env"].items()})
    env.update(
        {
            "PATH": f"{stub.parent}{os.pathsep}{os.environ.get('PATH', '')}",
            "LOG": str(log),
            "FAIL": failing,
        }
    )
    proc = subprocess.run(
        ["bash", "-e", str(script)], cwd=tmp_path, env=env, capture_output=True, text=True
    )
    assert (proc.returncode != 0) == bool(failing), proc.stdout + proc.stderr
    logged = log.read_text(encoding="utf-8")
    assert "local_only_refs.py --commits HEAD^1..HEAD^2" in logged
    assert "ci: the title" in logged
    assert "the body text" in logged
