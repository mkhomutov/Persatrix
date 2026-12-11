"""Which Python the Makefile runs when no `PYTHON=` is given.

The system `python3` lacks the dev dependencies, so the default is the main
checkout's `.venv/bin/python` when that file exists. A linked worktree has no
`.venv` of its own, and git's common directory names the main checkout from
there too, so every worktree runs the same environment. Where there is no
`.venv`, as in CI, the default stays `python3`. So it does under an activated
virtual environment, whose `python3` comes first on the path, and on a path
with a space in it, which the recipes do not quote.

`make build-agents` installs `agents/` in editable mode. From a linked
worktree the default would point the main checkout's environment, which every
checkout shares, at the worktree's code, and so would that environment
activated. The two install targets refuse both unless `PYTHON=` is given;
any other activated environment is the user's own and installs as before.

Each test copies the Makefile into a throwaway repository and reads make's
dry run (`make -n`), so nothing is installed and this checkout's own `.venv`
plays no part. The Windows default is pinned in test_build_agents_python.py.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]

pytestmark = [
    pytest.mark.skipif(shutil.which("git") is None, reason="git not on PATH"),
    pytest.mark.skipif(shutil.which("make") is None, reason="make not on PATH"),
    pytest.mark.skipif(sys.platform == "win32", reason="the POSIX default; Windows keeps `python`"),
]

# make hands its command-line variables to child makes through the first four,
# git's hooks set the GIT_ ones, and the last two are what the default reads
# or ignores. Each test starts without them and adds only what it means to.
_DROPPED = ("MAKEFLAGS", "MFLAGS", "MAKEOVERRIDES", "MAKELEVEL", "VIRTUAL_ENV", "PYTHON")

# The recipe the tests read: `issues` runs `$(PYTHON) scripts/issues.py --print`.
_ISSUES_TAIL = " scripts/issues.py --print"


def _env(**extra: str) -> dict[str, str]:
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in _DROPPED and not key.startswith("GIT_")
    }
    # The user's own git config (a hooks path, signing) has no say here.
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    env.update(extra)
    return env


def _git(*args: str, cwd: Path) -> None:
    subprocess.run(
        ["git", *args], cwd=cwd, env=_env(), capture_output=True, text=True, check=True, timeout=60
    )


def _make(cwd: Path, target: str, *args: str, **env: str) -> subprocess.CompletedProcess[str]:
    """make's dry run of *target* in *cwd*. `OS=` keeps a Windows host on the POSIX branch."""
    return subprocess.run(
        ["make", "--no-print-directory", "-n", target, "OS=", *args],
        cwd=cwd,
        env=_env(**env),
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )


def _python(cwd: Path, *args: str, **env: str) -> str:
    """The interpreter make would run `scripts/issues.py` with in *cwd*."""
    proc = _make(cwd, "issues", *args, **env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    lines = [line for line in proc.stdout.splitlines() if line.endswith(_ISSUES_TAIL)]
    assert len(lines) == 1, f"expected one issues line, found {proc.stdout!r}"
    return lines[0][: -len(_ISSUES_TAIL)]


def _install_lines(proc: subprocess.CompletedProcess[str]) -> list[str]:
    return [line for line in proc.stdout.splitlines() if " -m pip install " in line]


def _installs_with(proc: subprocess.CompletedProcess[str], python: str | Path) -> None:
    """The dry run succeeded and its one install line runs pip from *python*."""
    assert proc.returncode == 0, proc.stdout + proc.stderr
    lines = _install_lines(proc)
    assert len(lines) == 1, f"expected one install line, found {lines}"
    assert lines[0].startswith(f"{python} -m pip install "), lines[0]


def _venv_python(checkout: Path) -> Path:
    python = checkout / ".venv" / "bin" / "python"
    python.parent.mkdir(parents=True)
    python.write_text("#!/bin/sh\n", encoding="utf-8")
    python.chmod(0o755)
    return python


def _repository(path: Path) -> Path:
    """A git repository at *path* whose one commit holds this Makefile."""
    path.mkdir(parents=True)
    shutil.copy2(REPO_ROOT / "Makefile", path / "Makefile")
    _git("init", "-q", cwd=path)
    _git("add", "Makefile", cwd=path)
    _git(
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.invalid",
        "commit",
        "-qm",
        "init",
        "--no-verify",
        cwd=path,
    )
    return path


@dataclass(frozen=True)
class Checkouts:
    main: Path
    worktree: Path
    venv_python: Path


@pytest.fixture
def checkouts(tmp_path: Path) -> Checkouts:
    """A main checkout with a `.venv`, and a linked worktree of it, which has none."""
    main = _repository(tmp_path / "main")
    worktree = tmp_path / "wt"
    _git("worktree", "add", "-q", "--detach", str(worktree), cwd=main)
    assert (worktree / ".git").is_file(), "a linked worktree's .git is a file"
    return Checkouts(main, worktree, _venv_python(main))


def test_the_main_checkout_runs_its_venv(checkouts: Checkouts) -> None:
    assert _python(checkouts.main) == str(checkouts.venv_python)


def test_a_linked_worktree_runs_the_main_checkouts_venv(checkouts: Checkouts) -> None:
    assert not (checkouts.worktree / ".venv").exists()
    assert _python(checkouts.worktree) == str(checkouts.venv_python)


def test_a_checkout_with_no_venv_runs_python3(tmp_path: Path) -> None:
    """CI's case: a fresh clone, with the runner's Python on the path."""
    assert _python(_repository(tmp_path / "ci")) == "python3"


def test_a_folder_outside_git_runs_python3(tmp_path: Path) -> None:
    """An unpacked source archive: git finds no repository, so there is no main checkout."""
    folder = tmp_path / "archive"
    folder.mkdir()
    shutil.copy2(REPO_ROOT / "Makefile", folder / "Makefile")
    _venv_python(folder)
    assert _python(folder, GIT_CEILING_DIRECTORIES=str(tmp_path)) == "python3"


def test_an_activated_virtual_environment_keeps_python3(checkouts: Checkouts) -> None:
    """Its `python3` comes first on the path; a scratch environment is not
    swapped for the shared one behind the user's back."""
    assert _python(checkouts.main, VIRTUAL_ENV="/elsewhere/venv") == "python3"
    assert _python(checkouts.worktree, VIRTUAL_ENV="/elsewhere/venv") == "python3"


def test_a_checkout_path_with_a_space_runs_python3(tmp_path: Path) -> None:
    """The recipes run `$(PYTHON)` unquoted, so such a path would split in two.

    make splits it too: the tail of `.../with space/main/.git` reads as the
    relative path `space/main`, so a file planted there must not be taken.
    """
    main = _repository(tmp_path / "with space" / "main")
    _venv_python(main)
    _venv_python(main / "space" / "main")
    assert _python(main) == "python3"


@pytest.mark.parametrize("where", ["main", "worktree"])
def test_python_on_the_command_line_wins(checkouts: Checkouts, where: str) -> None:
    cwd = getattr(checkouts, where)
    assert _python(cwd, "PYTHON=/given/python") == "/given/python"


def test_python_in_the_environment_does_not_replace_the_default(checkouts: Checkouts) -> None:
    """Other tools read an exported PYTHON too, so only the command line counts.
    scripts/release/sweep.py passes its interpreter through MAKEFLAGS for this."""
    assert _python(checkouts.main, PYTHON="/exported/python") == str(checkouts.venv_python)
    assert _python(checkouts.main, MAKEFLAGS="PYTHON=/given/python") == "/given/python"


INSTALL_TARGETS = ("build-agents", "build-agents-providers")


@pytest.mark.parametrize("target", INSTALL_TARGETS)
def test_install_in_the_main_checkout_goes_into_its_venv(checkouts: Checkouts, target: str) -> None:
    _installs_with(_make(checkouts.main, target), checkouts.venv_python)


def _refuses(proc: subprocess.CompletedProcess[str], checkouts: Checkouts) -> None:
    """The dry run stopped before any install, naming the shared environment."""
    assert proc.returncode != 0, proc.stdout
    assert _install_lines(proc) == [], proc.stdout
    assert str(checkouts.main / ".venv") in proc.stderr, proc.stderr
    assert "PYTHON=" in proc.stderr, proc.stderr


@pytest.mark.parametrize("target", INSTALL_TARGETS)
def test_install_in_a_worktree_refuses_the_shared_venv(checkouts: Checkouts, target: str) -> None:
    _refuses(_make(checkouts.worktree, target), checkouts)


@pytest.mark.parametrize("target", INSTALL_TARGETS)
def test_install_in_a_worktree_refuses_the_shared_venv_activated(
    checkouts: Checkouts, target: str
) -> None:
    """`python3` is then the shared environment's own, so the install would reach it."""
    shared = str(checkouts.main / ".venv")
    _refuses(_make(checkouts.worktree, target, VIRTUAL_ENV=shared), checkouts)


@pytest.mark.parametrize("target", INSTALL_TARGETS)
def test_install_in_a_worktree_under_another_environment_proceeds(
    checkouts: Checkouts, target: str
) -> None:
    """A scratch environment activated in a worktree is the user's own."""
    proc = _make(checkouts.worktree, target, VIRTUAL_ENV="/elsewhere/venv")
    _installs_with(proc, "python3")


@pytest.mark.parametrize("target", INSTALL_TARGETS)
def test_install_in_the_main_checkout_with_its_venv_activated_proceeds(
    checkouts: Checkouts, target: str
) -> None:
    """CONTRIBUTING's Quick Start: activate `.venv`, then `make build-agents`."""
    shared = str(checkouts.main / ".venv")
    _installs_with(_make(checkouts.main, target, VIRTUAL_ENV=shared), "python3")


@pytest.mark.parametrize("target", INSTALL_TARGETS)
def test_install_in_a_worktree_with_python_given_proceeds(
    checkouts: Checkouts, target: str
) -> None:
    given = f"PYTHON={checkouts.venv_python}"
    _installs_with(_make(checkouts.worktree, target, given), checkouts.venv_python)


@pytest.mark.parametrize("target", INSTALL_TARGETS)
def test_install_with_no_venv_uses_python3(tmp_path: Path, target: str) -> None:
    """CI installs through `make build-agents` with no `PYTHON=`."""
    _installs_with(_make(_repository(tmp_path / "ci"), target), "python3")
