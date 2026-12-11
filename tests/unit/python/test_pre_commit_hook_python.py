"""Which Python the pre-commit hook runs its checks with.

The hook is shared by every linked worktree, and the system ``python3`` lacks
the dev dependencies the checks need (ruff, for one). So, as ``make`` does,
the hook runs the main checkout's ``.venv/bin/python`` unless ``PYTHON`` names
an interpreter or a virtual environment is activated; where there is no
``.venv`` it runs ``python3``. Each case commits in a throwaway repository
with stand-in interpreters that record which one the hook started.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

import scripts.install_hooks as install_hooks

pytestmark = [
    pytest.mark.skipif(sys.platform == "win32", reason="the hook looks for .venv/bin/python"),
    pytest.mark.skipif(shutil.which("git") is None, reason="git not on PATH"),
    pytest.mark.skipif(shutil.which("bash") is None, reason="bash not on PATH"),
]

# A stand-in interpreter: it records the path it was started by and exits 0,
# so the commit goes through without running any check.
_STAND_IN = '#!/bin/sh\nprintf "%s\\n" "$0" >> "$HOOK_MARKER"\n'

# A git too old for --path-format echoes the flag back before the path.
_OLD_GIT = """\
#!/bin/sh
if [ "$1 $2 $3" = "rev-parse --path-format=absolute --git-common-dir" ]; then
    printf '%s\\n%s\\n' --path-format=absolute "$MAIN_GIT_DIR"
    exit 0
fi
exec "$REAL_GIT" "$@"
"""


@dataclass
class Repo:
    main: Path
    worktree: Path
    bin: Path
    marker: Path

    @property
    def venv_python(self) -> Path:
        return self.main / ".venv" / "bin" / "python"


def _write_executable(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    path.chmod(0o755)


def _clean_env() -> dict[str, str]:
    """The caller's environment without git's variables or a chosen Python.

    A GIT_DIR left in it would point every git call here at the caller's
    repository: git sets it for a hook run from a linked worktree.
    """
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in {"PYTHON", "VIRTUAL_ENV"} and not k.startswith("GIT_")
    }
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    return env


def _env(repo: Repo, **extra: str) -> dict[str, str]:
    """A clean environment with the stand-ins first on the PATH."""
    env = _clean_env()
    env["PATH"] = f"{repo.bin}{os.pathsep}{env.get('PATH', '')}"
    env["HOOK_MARKER"] = str(repo.marker)
    env.update(extra)
    return env


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
        env=_clean_env(),
    )


def _build(root: Path, *, venv: bool = True) -> Repo:
    """A main checkout with the hook installed, and a linked worktree."""
    root = root.resolve()
    main = root / "main"
    main.mkdir(parents=True)
    _git(main, "init", "-q")
    _git(main, "config", "user.email", "test@example.invalid")
    _git(main, "config", "user.name", "Test")
    # The hook only checks that the script exists; the stand-ins never run it.
    (main / "scripts").mkdir()
    (main / "scripts" / "pre_commit.py").write_text("# stand-in\n", encoding="utf-8")
    _git(main, "add", "-A")
    _git(main, "commit", "-qm", "init", "--no-verify")
    worktree = root / "wt"
    _git(main, "worktree", "add", "-q", "--detach", str(worktree))

    with (main / ".git" / "hooks" / "pre-commit").open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(install_hooks.HOOK_CONTENT)
    (main / ".git" / "hooks" / "pre-commit").chmod(0o755)

    repo = Repo(main=main, worktree=worktree, bin=root / "bin", marker=root / "started.txt")
    _write_executable(repo.bin / "python3", _STAND_IN)
    _write_executable(repo.bin / "python", _STAND_IN)
    if venv:
        _write_executable(repo.venv_python, _STAND_IN)
    return repo


@pytest.fixture
def repo(tmp_path: Path) -> Repo:
    return _build(tmp_path)


def _commit(cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    """Stage one new file in ``cwd`` and commit it through the hook."""
    change = cwd / f"change-{len(list(cwd.glob('change-*')))}.txt"
    change.write_text("change\n", encoding="utf-8")
    subprocess.run(["git", "add", change.name], cwd=cwd, check=True, env=env)
    return subprocess.run(
        ["git", "commit", "-qm", "change"], cwd=cwd, capture_output=True, text=True, env=env
    )


def _started(repo: Repo) -> list[str]:
    if not repo.marker.exists():
        return []
    return repo.marker.read_text(encoding="utf-8").splitlines()


def _committed(repo: Repo, cwd: Path, **extra: str) -> list[str]:
    """Commit in ``cwd``; return the interpreters the hook started."""
    proc = _commit(cwd, _env(repo, **extra))
    assert proc.returncode == 0, f"commit failed:\n{proc.stdout}\n{proc.stderr}"
    return _started(repo)


def test_main_checkout_runs_its_venv(repo: Repo) -> None:
    assert _committed(repo, repo.main) == [str(repo.venv_python)]


def test_worktree_runs_the_main_checkouts_venv(repo: Repo) -> None:
    assert _committed(repo, repo.worktree) == [str(repo.venv_python)]


def test_no_venv_runs_python3(tmp_path: Path) -> None:
    repo = _build(tmp_path, venv=False)
    assert _committed(repo, repo.worktree) == [str(repo.bin / "python3")]


def test_python_in_the_environment_wins(repo: Repo) -> None:
    chosen = repo.bin / "chosen-python"
    _write_executable(chosen, _STAND_IN)
    assert _committed(repo, repo.worktree, PYTHON=str(chosen)) == [str(chosen)]


def test_an_activated_environment_runs_its_python3(repo: Repo, tmp_path: Path) -> None:
    scratch = str(tmp_path / "scratch-venv")
    assert _committed(repo, repo.worktree, VIRTUAL_ENV=scratch) == [str(repo.bin / "python3")]


def test_a_path_with_a_space_still_finds_the_venv(tmp_path: Path) -> None:
    repo = _build(tmp_path / "with space")
    assert _committed(repo, repo.worktree) == [str(repo.venv_python)]


def test_a_broken_venv_link_fails_and_says_what_to_do(repo: Repo) -> None:
    """A dangling ``.venv/bin/python`` stops the commit with its path and the
    way on, rather than falling back to a ``python3`` without the dev
    dependencies."""
    repo.venv_python.unlink()
    repo.venv_python.symlink_to(repo.main / ".venv" / "gone" / "python3")
    proc = _commit(repo.worktree, _env(repo))
    assert proc.returncode != 0, "the commit went through with a broken .venv"
    assert f"{repo.venv_python} is a broken link" in proc.stderr, proc.stderr
    assert "PYTHON=" in proc.stderr, proc.stderr
    assert _started(repo) == []


def test_a_hook_outside_the_git_dir_still_finds_the_venv(repo: Repo, tmp_path: Path) -> None:
    """With ``core.hooksPath`` the hook's own path says nothing about the
    checkout; git names the main checkout either way."""
    elsewhere = tmp_path / "shared-hooks"
    elsewhere.mkdir()
    (repo.main / ".git" / "hooks" / "pre-commit").rename(elsewhere / "pre-commit")
    _git(repo.main, "config", "core.hooksPath", str(elsewhere))
    assert _committed(repo, repo.worktree) == [str(repo.venv_python)]


def test_a_git_without_path_format_falls_back_to_python3(repo: Repo) -> None:
    """Git before 2.31 echoes ``--path-format=absolute`` back. The hook is run
    directly here: under a commit, git puts its own directory first on PATH."""
    real_git = shutil.which("git")
    assert real_git is not None
    _write_executable(repo.bin / "git", _OLD_GIT)
    env = _env(repo, REAL_GIT=real_git, MAIN_GIT_DIR=str(repo.main / ".git"))
    proc = subprocess.run(
        ["bash", str(repo.main / ".git" / "hooks" / "pre-commit")],
        cwd=repo.worktree,
        capture_output=True,
        text=True,
        env=env,
    )
    assert proc.returncode == 0, proc.stderr
    assert _started(repo) == [str(repo.bin / "python3")]
