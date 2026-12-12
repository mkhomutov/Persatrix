"""The commit-msg hook refuses a commit message that names a local-only file.

The paraphrase rule (docs/methodology/review-process.md#the-paraphrase-rule)
holds commit messages too, because a squash merge here keeps them on ``main``.
CI checks them in the ``Validate PR Title`` job, but by then a fix needs a
reword and a force push. So ``scripts/install_hooks.py`` also installs a
``commit-msg`` hook that runs ``scripts/checks/local_only_refs.py`` on the
message before git records it. Each case commits in a throwaway repository,
from its main checkout and from a linked worktree, through the hooks the real
installer wrote.

Example paths are written with ``{D}`` for the folder's name, as in
``test_local_only_refs.py``, so this file names no local-only file itself.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

import scripts.install_hooks as install_hooks

pytestmark = [
    pytest.mark.skipif(shutil.which("git") is None, reason="git not on PATH"),
    pytest.mark.skipif(shutil.which("bash") is None, reason="bash not on PATH"),
]

REPO_ROOT = install_hooks.REPO_ROOT
D = "pr-reviews"
NAMED = "fix: x\n\nRefs: docs/{D}/pr-0.md\n".replace("{D}", D)
REFERENCE = f"docs/{D}/pr-0.md"
# The characters git picks a comment character from when core.commentChar is
# "auto" (builtin/commit.c, adjust_comment_line_char).
CANDIDATES = "#;@!$%^&|:"


def _fill(text: str) -> str:
    return text.replace("{D}", D)


def _git_version() -> tuple[int, int]:
    out = subprocess.run(["git", "--version"], capture_output=True, text=True).stdout
    match = re.search(r"(\d+)\.(\d+)", out)
    return (int(match[1]), int(match[2])) if match else (0, 0)


def _editor(path: Path, script: str) -> str:
    """A stand-in editor: a shell script git runs on the message file."""
    path.write_text("#!/bin/sh\n" + script, encoding="utf-8")
    path.chmod(0o755)
    return str(path)


def _env(**extra: str) -> dict[str, str]:
    """The caller's environment without git's variables or its config.

    A GIT_DIR left in it would point every git call here at the caller's
    repository (git sets it for a hook run from a linked worktree), and a
    global ``core.hooksPath`` would send the hooks somewhere else. The hooks
    run this test's Python.
    """
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in {"PYTHON", "VIRTUAL_ENV"} and not k.startswith("GIT_")
    }
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    env["PYTHON"] = sys.executable
    env.update(extra)
    return env


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True, env=_env()
    ).stdout.strip()


def _install(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(cwd / "scripts" / "install_hooks.py"), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        env=_env(),
    )


@dataclass
class Repo:
    main: Path
    worktree: Path

    @property
    def hooks(self) -> Path:
        return self.main / ".git" / "hooks"


def _build(root: Path) -> Repo:
    """A main checkout holding a copy of ``scripts/``, and a linked worktree."""
    root = root.resolve()
    main = root / "main"
    main.mkdir()
    _git(main, "init", "-q")
    _git(main, "config", "user.email", "test@example.invalid")
    _git(main, "config", "user.name", "Test")
    shutil.copytree(
        REPO_ROOT / "scripts", main / "scripts", ignore=shutil.ignore_patterns("__pycache__")
    )
    # A tracked file that names a report, which a later commit paraphrases.
    (main / "notes.md").write_text(_fill("See docs/{D}/pr-0.md\n"), encoding="utf-8")
    _git(main, "add", "-A")
    _git(main, "commit", "-qm", "init", "--no-verify")
    worktree = root / "wt"
    _git(main, "worktree", "add", "-q", "--detach", str(worktree))
    return Repo(main=main, worktree=worktree)


@pytest.fixture
def repo(tmp_path: Path) -> Repo:
    """Hooks installed by the real installer, run from the linked worktree.

    The pre-commit hook's checks are not under test here, so a no-op stands
    in for that hook after the install.
    """
    repo = _build(tmp_path)
    proc = _install(repo.worktree, "--force")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    (repo.hooks / "pre-commit").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    return repo


def _commit(cwd: Path, *args: str, **env: str) -> subprocess.CompletedProcess[str]:
    """Stage one new file in ``cwd`` and commit it through the hooks."""
    change = cwd / f"change-{len(list(cwd.glob('change-*')))}.txt"
    change.write_text("change\n", encoding="utf-8")
    _git(cwd, "add", change.name)
    return subprocess.run(
        ["git", "commit", *args], cwd=cwd, capture_output=True, text=True, env=_env(**env)
    )


# --- the installer -----------------------------------------------------------


def test_the_installer_writes_both_hooks_where_git_reads_them(tmp_path: Path) -> None:
    """From a linked worktree, whose ``.git`` is a file, into the shared hooks
    folder of the main checkout."""
    repo = _build(tmp_path)
    proc = _install(repo.worktree, "--force")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    hooks = {
        name: (repo.hooks / name).read_text(encoding="utf-8")
        for name in ("pre-commit", "commit-msg")
    }
    assert hooks == {
        "pre-commit": install_hooks.HOOK_CONTENT,
        "commit-msg": install_hooks.COMMIT_MSG_HOOK_CONTENT,
    }
    if os.name != "nt":
        assert os.access(repo.hooks / "commit-msg", os.X_OK)
    assert str(repo.hooks / "commit-msg") in proc.stdout


def test_without_force_an_existing_hook_is_kept_and_nothing_is_written(tmp_path: Path) -> None:
    """A hook someone wrote for themselves is not overwritten without asking."""
    repo = _build(tmp_path)
    repo.hooks.mkdir(parents=True, exist_ok=True)
    own = "#!/bin/sh\n# someone's own hook\n"
    (repo.hooks / "commit-msg").write_text(own, encoding="utf-8")
    (repo.hooks / "pre-commit").unlink(missing_ok=True)

    proc = _install(repo.worktree)
    assert proc.returncode == 1
    assert str(repo.hooks / "commit-msg") in proc.stdout
    assert "--force" in proc.stdout
    assert (repo.hooks / "commit-msg").read_text(encoding="utf-8") == own
    assert not (repo.hooks / "pre-commit").exists()


def test_force_replaces_an_existing_commit_msg_hook(tmp_path: Path) -> None:
    """Else a later change to the hook never arrives, and the drift warning
    repeats on every commit."""
    repo = _build(tmp_path)
    repo.hooks.mkdir(parents=True, exist_ok=True)
    (repo.hooks / "commit-msg").write_text("#!/bin/sh\n# an older generation\n", encoding="utf-8")
    proc = _install(repo.worktree, "--force")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    installed = (repo.hooks / "commit-msg").read_text(encoding="utf-8")
    assert installed == install_hooks.COMMIT_MSG_HOOK_CONTENT


def test_the_hook_script_is_valid_bash() -> None:
    proc = subprocess.run(
        ["bash", "-n"], input=install_hooks.COMMIT_MSG_HOOK_CONTENT, capture_output=True, text=True
    )
    assert proc.returncode == 0, proc.stderr


# --- the hook ----------------------------------------------------------------


@pytest.mark.parametrize("where", ["main", "worktree"])
def test_a_message_naming_a_local_only_file_is_refused(repo: Repo, where: str) -> None:
    cwd = getattr(repo, where)
    before = _git(cwd, "rev-parse", "HEAD")
    proc = _commit(cwd, "-m", NAMED)
    assert proc.returncode != 0, "the commit went through"
    assert f"commit message:3: {REFERENCE}" in proc.stdout + proc.stderr
    assert _git(cwd, "rev-parse", "HEAD") == before


@pytest.mark.parametrize("where", ["main", "worktree"])
def test_a_message_that_names_only_the_folder_is_committed(repo: Repo, where: str) -> None:
    cwd = getattr(repo, where)
    message = _fill("docs: findings paraphrased; reports stay in docs/{D}/")
    proc = _commit(cwd, "-m", message)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert _git(cwd, "log", "-1", "--format=%s") == message


@pytest.mark.parametrize("comment", ["#", "% ", "auto"], ids=["default", "comment-string", "auto"])
def test_the_diff_that_git_commit_v_adds_is_not_read(
    repo: Repo, tmp_path: Path, comment: str
) -> None:
    """``git commit -v`` puts the staged diff under a scissors line in the
    message file, and git cuts it off before it records the message. A diff
    that removes a reference must not stop the commit that removes it. The
    scissors line starts with the comment string and a space, so a comment
    string that ends in a space puts two before the dashes. Under
    ``core.commentChar=auto`` the hook cuts there too."""
    if comment == "auto":
        _git(repo.main, "config", "core.commentChar", comment)
    elif comment != "#":
        if _git_version() < (2, 45):
            pytest.skip("core.commentString needs git 2.45")
        _git(repo.main, "config", "core.commentString", comment)
    seen = tmp_path / "seen.txt"
    editor = tmp_path / "editor.sh"
    # Write the subject above git's template, and keep a copy of what the
    # hook will read.
    editor.write_text(
        '#!/bin/sh\n{ printf "fix: paraphrase the finding\\n"; cat "$1"; } > "$1.new"\n'
        'mv "$1.new" "$1"\ncp "$1" "$SEEN"\n',
        encoding="utf-8",
    )
    editor.chmod(0o755)
    (repo.worktree / "notes.md").write_text("Paraphrased.\n", encoding="utf-8")
    _git(repo.worktree, "add", "notes.md")

    proc = subprocess.run(
        ["git", "commit", "-v"],
        cwd=repo.worktree,
        capture_output=True,
        text=True,
        env=_env(GIT_EDITOR=str(editor), SEEN=str(seen)),
    )
    # The reference was in the file, below the scissors line.
    message, scissors, diff = seen.read_text(encoding="utf-8").partition(" >8 ")
    assert scissors, "git commit -v wrote no scissors line"
    assert REFERENCE in diff and REFERENCE not in message
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert _git(repo.worktree, "log", "-1", "--format=%s") == "fix: paraphrase the finding"


def test_a_reference_above_the_diff_of_git_commit_v_is_still_refused(
    repo: Repo, tmp_path: Path
) -> None:
    editor = tmp_path / "editor.sh"
    editor.write_text(
        '#!/bin/sh\n{ printf "fix: x\\n\\nRefs: %s\\n" "$REF"; cat "$1"; } > "$1.new"\n'
        'mv "$1.new" "$1"\n',
        encoding="utf-8",
    )
    editor.chmod(0o755)
    proc = _commit(repo.worktree, "-v", GIT_EDITOR=str(editor), REF=REFERENCE)
    assert proc.returncode != 0, "the commit went through"
    assert f"commit message:3: {REFERENCE}" in proc.stdout + proc.stderr


def test_a_comment_line_is_read_under_m_where_git_keeps_it(repo: Repo) -> None:
    """With no editor, git keeps the message as given, comment lines too."""
    proc = _commit(repo.worktree, "-m", f"fix: x\n\n# Refs: {REFERENCE}\n")
    assert proc.returncode != 0, "the commit went through"
    assert f"commit message:3: {REFERENCE}" in proc.stdout + proc.stderr


def test_under_m_a_scissors_line_does_not_hide_what_follows(repo: Repo) -> None:
    """Git cuts the message at a scissors line only when an editor ran."""
    message = f"fix: x\n\n# {'-' * 24} >8 {'-' * 24}\nRefs: {REFERENCE}\n"
    proc = _commit(repo.worktree, "-m", message)
    assert proc.returncode != 0, "the commit went through"
    assert f"commit message:4: {REFERENCE}" in proc.stdout + proc.stderr


def test_a_comment_line_is_not_read_when_an_editor_ran(repo: Repo, tmp_path: Path) -> None:
    """After an editor git drops comment lines, so the hook does not read them."""
    editor = _editor(
        tmp_path / "editor.sh",
        '{ printf "fix: x\\n\\n# Refs: %s\\n" "$REF"; cat "$1"; } > "$1.new"\nmv "$1.new" "$1"\n',
    )
    proc = _commit(repo.worktree, GIT_EDITOR=editor, REF=REFERENCE)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    # The control: git did drop the line the hook left alone.
    assert REFERENCE not in _git(repo.worktree, "log", "-1", "--format=%B")


def test_under_auto_a_reference_on_an_ordinary_line_is_refused(repo: Repo, tmp_path: Path) -> None:
    """Under ``auto`` the hook drops the lines git may comment with, and reads
    the rest: a reference on a plain line or a bullet is refused."""
    _git(repo.main, "config", "core.commentChar", "auto")
    editor = _editor(
        tmp_path / "editor.sh",
        '{ printf "fix: x\\n\\n- see %s\\nRefs: %s\\n" "$REF" "$REF"; cat "$1"; } > "$1.new"\n'
        'mv "$1.new" "$1"\n',
    )
    proc = _commit(repo.worktree, GIT_EDITOR=editor, REF=REFERENCE)
    assert proc.returncode != 0, "the commit went through"
    for line in (3, 4):
        assert f"commit message:{line}: {REFERENCE}" in proc.stdout + proc.stderr


@pytest.mark.parametrize("picked", list(CANDIDATES))
def test_under_auto_git_comment_lines_are_not_read_whichever_character_git_picks(
    repo: Repo, tmp_path: Path, picked: str
) -> None:
    """Under ``auto`` git comments with the first candidate that no line of
    the message starts with, so lines starting with the ones before it make
    git pick each in turn. A file staged inside the folder puts its path on
    one of git's comment lines, which git drops, and so must the hook."""
    _git(repo.main, "config", "core.commentChar", "auto")
    before = CANDIDATES[: CANDIDATES.index(picked)]
    body = "".join(f"{c} line\n" for c in before) + "See the PR."
    staged = Path("docs", D, "pr-9.md")
    (repo.worktree / staged).parent.mkdir(parents=True, exist_ok=True)
    (repo.worktree / staged).write_text("x\n", encoding="utf-8")
    _git(repo.worktree, "add", "-f", str(staged))
    seen = tmp_path / "seen.txt"
    proc = subprocess.run(
        ["git", "commit", "-e", "-m", f"fix: x\n\n{body}"],
        cwd=repo.worktree,
        capture_output=True,
        text=True,
        env=_env(GIT_EDITOR=_editor(tmp_path / "editor.sh", 'cp "$1" "$SEEN"\n'), SEEN=str(seen)),
    )
    # The control: git commented with that character, on a line naming the file.
    lines = seen.read_text(encoding="utf-8").splitlines()
    assert any(line.startswith(picked) and staged.as_posix() in line for line in lines)
    assert proc.returncode == 0, proc.stdout + proc.stderr


# Each case: the setting, the body of the commit to reword, and the comment
# character git then uses. The body's last line starts with no candidate: git
# 2.54 and later leave out a message's trailing comment-like lines when they
# choose.
REWORDS = {
    "default": (None, "#1182 asked for it.\nSee the PR.", "#"),
    "auto": (("core.commentChar", "auto"), "#1182 asked for it.\nSee the PR.", ";"),
    "Auto": (("core.commentChar", "Auto"), "#1182 asked for it.\nSee the PR.", ";"),
    "auto-at": (
        ("core.commentChar", "auto"),
        "#1182 asked for it.\n;So did the review.\nSee the PR.",
        "@",
    ),
    "commentString-auto": (
        ("core.commentString", "auto"),
        "#1182 asked for it.\nSee the PR.",
        ";",
    ),
}


@pytest.mark.parametrize("case", list(REWORDS))
def test_a_reword_that_removes_a_reference_goes_through_rebase(
    repo: Repo, tmp_path: Path, case: str
) -> None:
    """During ``git rebase -i`` git's commented status in the message file
    repeats the subjects of the todo list, the reworded commit's old subject
    among them. Git drops those lines, so the reword that removes a reference
    goes through, as does a reword of the commit after it. Under ``auto``,
    which git reads in any letter case and under either key, git picks its
    comment character from a fixed set, by what the message's lines start
    with."""
    setting, body, picked = REWORDS[case]
    if setting is not None:
        if setting[0] == "core.commentString" and _git_version() < (2, 45):
            pytest.skip("core.commentString needs git 2.45")
        _git(repo.main, "config", *setting)
    named = _commit(
        repo.worktree,
        "--no-verify",
        "-m",
        f"fix: address the finding in {REFERENCE}\n\n{body}",
    )
    assert named.returncode == 0, named.stdout + named.stderr
    assert _commit(repo.worktree, "-m", "fix: unrelated").returncode == 0
    seen = tmp_path / "seen"
    seen.mkdir()
    # Reword both: the first to drop the reference, the second unchanged.
    sequence = _editor(tmp_path / "sequence.sh", "sed -i.bak 's/^pick/reword/' \"$1\"\n")
    editor = _editor(
        tmp_path / "editor.sh",
        'cp "$1" "$SEEN/$(ls "$SEEN" | wc -l | tr -d " ")"\n'
        'sed \'s/^fix: address the finding in .*/fix: address the finding/\' "$1" > "$1.new"\n'
        'mv "$1.new" "$1"\n',
    )
    proc = subprocess.run(
        ["git", "rebase", "-i", "HEAD~2"],
        cwd=repo.worktree,
        capture_output=True,
        text=True,
        env=_env(GIT_SEQUENCE_EDITOR=sequence, GIT_EDITOR=editor, SEEN=str(seen)),
    )
    # The control: each message file git wrote named the report in a comment.
    files = [path.read_text(encoding="utf-8") for path in sorted(seen.iterdir())]
    assert files, "git ran no editor"
    assert all(
        any(line[:1] in CANDIDATES and REFERENCE in line for line in text.splitlines())
        for text in files
    )
    assert any(line.startswith(picked) and REFERENCE in line for line in files[0].splitlines()), (
        f"git did not comment with {picked!r}"
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    subjects = _git(repo.worktree, "log", "-2", "--format=%s").splitlines()
    assert subjects == ["fix: unrelated", "fix: address the finding"]


@pytest.mark.parametrize("first", ["core.commentChar", "core.commentString"])
def test_the_later_of_the_two_comment_keys_counts(repo: Repo, tmp_path: Path, first: str) -> None:
    """Git takes its comment character from whichever of core.commentChar
    and core.commentString it reads last, whichever key that is. Here the
    first says "auto" and the later "%", so git keeps a line that starts with
    "#", and the hook must read it."""
    if _git_version() < (2, 45):
        pytest.skip("core.commentString needs git 2.45")
    later = "core.commentString" if first == "core.commentChar" else "core.commentChar"
    _git(repo.main, "config", first, "auto")
    _git(repo.main, "config", later, "%")
    editor = _editor(
        tmp_path / "editor.sh",
        '{ printf "fix: x\\n\\n#see %s\\n" "$REF"; cat "$1"; } > "$1.new"\nmv "$1.new" "$1"\n',
    )
    proc = _commit(repo.worktree, GIT_EDITOR=editor, REF=REFERENCE)
    assert proc.returncode != 0, "the commit went through"
    assert f"commit message:3: {REFERENCE}" in proc.stdout + proc.stderr
    # The control: past the hook, git records the line.
    kept = _commit(repo.worktree, "--no-verify", GIT_EDITOR=editor, REF=REFERENCE)
    assert kept.returncode == 0, kept.stdout + kept.stderr
    assert f"#see {REFERENCE}" in _git(repo.worktree, "log", "-1", "--format=%B")


# A stand-in for BSD sed under a UTF-8 locale, which stops at the first line
# that is not UTF-8 after printing the lines before it. Elsewhere it runs the
# real sed. It lets a Linux run, whose GNU sed passes such bytes through, catch
# a hook that leaves the locale alone.
BSD_LIKE_SED = """\
import os, sys
locale = os.environ.get("LC_ALL") or os.environ.get("LC_CTYPE") or os.environ.get("LANG") or "C"
if locale in ("C", "POSIX"):
    os.execv(os.environ["REAL_SED"], ["sed", *sys.argv[1:]])
for line in sys.stdin.buffer.read().splitlines(keepends=True):
    try:
        line.decode("utf-8")
    except UnicodeDecodeError:
        print("sed: RE error: illegal byte sequence", file=sys.stderr)
        sys.exit(1)
    sys.stdout.buffer.write(line)
"""


@pytest.mark.parametrize("sed", ["real", "bsd-like"])
def test_a_byte_that_is_not_utf8_does_not_hide_the_message(
    repo: Repo, tmp_path: Path, sed: str
) -> None:
    """BSD sed, under a UTF-8 locale, stops at such a byte, having printed
    only the lines before it; the check would then pass a message cut short.
    Git records the whole message, with a warning. The real sed shows this on
    macOS only; the stand-in shows it everywhere."""
    path = os.environ.get("PATH", "")
    if sed == "bsd-like":
        real_sed = shutil.which("sed")
        assert real_sed is not None
        stand_in = tmp_path / "bin" / "sed"
        stand_in.parent.mkdir()
        stand_in.write_text(f"#!{sys.executable}\n{BSD_LIKE_SED}", encoding="utf-8")
        stand_in.chmod(0o755)
        path = f"{stand_in.parent}{os.pathsep}{path}"
    else:
        real_sed = ""
    editor = _editor(
        tmp_path / "editor.sh",
        '{ printf "fix: caf\\351\\n\\nRefs: %s\\n" "$REF"; cat "$1"; } > "$1.new"\n'
        'mv "$1.new" "$1"\n',
    )
    proc = _commit(
        repo.worktree,
        GIT_EDITOR=editor,
        REF=REFERENCE,
        LC_ALL="en_US.UTF-8",
        PATH=path,
        REAL_SED=real_sed,
    )
    assert proc.returncode != 0, "the commit went through"
    assert f"commit message:3: {REFERENCE}" in proc.stdout + proc.stderr


def test_a_scissors_like_line_without_a_comment_string_is_read_past(
    repo: Repo, tmp_path: Path
) -> None:
    """Git cuts only at its comment string, a space and the dashes. An
    indented line of dashes is part of the message, and so is what follows."""
    editor = _editor(
        tmp_path / "editor.sh",
        f'{{ printf "fix: x\\n\\n    {"-" * 24} >8 {"-" * 24}\\nRefs: %s\\n" "$REF"; '
        'cat "$1"; } > "$1.new"\nmv "$1.new" "$1"\n',
    )
    proc = _commit(repo.worktree, GIT_EDITOR=editor, REF=REFERENCE)
    assert proc.returncode != 0, "the commit went through"
    assert f"commit message:4: {REFERENCE}" in proc.stdout + proc.stderr


@pytest.mark.parametrize("failing", ["sed", "git"])
def test_a_message_that_cannot_be_read_stops_the_commit(
    repo: Repo, tmp_path: Path, failing: str
) -> None:
    """A filter that fails would hand the check an empty or partial message,
    which it passes. Each filter is made to fail in turn: ``sed``, which
    reads the file first, and ``git stripspace`` after it. The hook is run
    directly: under a commit, git puts its own directory first on the PATH."""
    real_git = shutil.which("git")
    assert real_git is not None
    shim = tmp_path / "bin" / failing
    shim.parent.mkdir()
    shim.write_text(
        "#!/bin/sh\nexit 1\n"
        if failing == "sed"
        else '#!/bin/sh\nif [ "$1" = stripspace ]; then exit 1; fi\nexec "$REAL_GIT" "$@"\n',
        encoding="utf-8",
    )
    shim.chmod(0o755)
    message = tmp_path / "MSG"
    message.write_text("fix: x\n", encoding="utf-8")
    env = _env(
        REAL_GIT=real_git,
        GIT_EDITOR="vi",
        PATH=f"{shim.parent}{os.pathsep}{os.environ.get('PATH', '')}",
    )
    proc = subprocess.run(
        ["bash", str(repo.hooks / "commit-msg"), str(message)],
        cwd=repo.worktree,
        capture_output=True,
        text=True,
        env=env,
    )
    assert proc.returncode != 0, proc.stdout + proc.stderr
    assert "could not be read" in proc.stderr


@pytest.mark.parametrize("editor", [":", "vi"], ids=["no-editor", "editor"])
def test_a_check_that_cannot_start_is_not_blamed_on_the_message(
    repo: Repo, tmp_path: Path, editor: str
) -> None:
    """When the check cannot start, the step that feeds it the message fails
    too, for want of a reader. The hook stops the commit, and does not say
    the message could not be read. The message is longer than a pipe holds,
    so the feeding step cannot finish before the check fails to start."""
    message = tmp_path / "MSG"
    message.write_text("fix: x\n\n" + "Body text.\n" * 20000, encoding="utf-8")
    proc = subprocess.run(
        ["bash", str(repo.hooks / "commit-msg"), str(message)],
        cwd=repo.worktree,
        capture_output=True,
        text=True,
        env=_env(GIT_EDITOR=editor, PYTHON=str(tmp_path / "no-such-python")),
    )
    assert proc.returncode != 0, proc.stdout + proc.stderr
    assert "no-such-python" in proc.stderr
    assert "could not be read" not in proc.stderr


def test_the_message_file_is_read_from_where_git_named_it(repo: Repo, tmp_path: Path) -> None:
    """Git may name the message file by a path relative to the folder it ran
    the hook in. The hook opens it before it moves to the top of the working
    tree, so the path holds even when that move goes elsewhere: here
    ``git rev-parse --show-toplevel`` fails and the hook falls back to the
    checkout above its own folder. The hook is run directly: under a commit,
    git puts its own directory first on the PATH, ahead of the stand-in."""
    real_git = shutil.which("git")
    assert real_git is not None
    shim = tmp_path / "bin" / "git"
    shim.parent.mkdir()
    shim.write_text(
        '#!/bin/sh\nif [ "$1 $2" = "rev-parse --show-toplevel" ]; then exit 128; fi\n'
        'exec "$REAL_GIT" "$@"\n',
        encoding="utf-8",
    )
    shim.chmod(0o755)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "MSG").write_text(NAMED, encoding="utf-8")
    env = _env(REAL_GIT=real_git, PATH=f"{shim.parent}{os.pathsep}{os.environ.get('PATH', '')}")

    proc = subprocess.run(
        ["bash", str(repo.hooks / "commit-msg"), "MSG"],
        cwd=elsewhere,
        capture_output=True,
        text=True,
        env=env,
    )
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert f"commit message:3: {REFERENCE}" in proc.stdout, proc.stdout + proc.stderr


def test_a_branch_without_the_check_skips_it(repo: Repo) -> None:
    """Every worktree shares the one hook, and a branch older than the check
    has no copy of it to run."""
    (repo.worktree / "scripts" / "checks" / "local_only_refs.py").unlink()
    proc = _commit(repo.worktree, "-m", NAMED)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "skipping checks" in proc.stderr


# --- the drift warning ---------------------------------------------------------


def _stale_hook_warning_in(repo: Path) -> str | None:
    """``pre_commit._stale_hook_warning()``, asked from inside ``repo``: the
    hooks it compares are the ones that checkout's installer resolves."""
    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; sys.path.insert(0, '.'); "
            "from scripts.pre_commit import _stale_hook_warning; "
            "w = _stale_hook_warning(); "
            "print(w if w is not None else '', end='')",
        ],
        cwd=repo,
        capture_output=True,
        text=True,
        env=_env(),
    )
    assert proc.returncode == 0, proc.stderr
    return proc.stdout or None


# Each case: what is done to the installed commit-msg hook, and how the
# warning names it.
DRIFTS = {"missing": "is missing", "older": "differs", "unreadable": "cannot be read"}


@pytest.mark.parametrize("change", list(DRIFTS))
def test_a_commit_msg_hook_missing_or_older_is_reported(tmp_path: Path, change: str) -> None:
    """A checkout that installed only the pre-commit hook, before this hook
    existed, is told to re-run the installer, in words that say what is
    wrong with the hook it has."""
    if change == "unreadable" and os.geteuid() == 0:
        pytest.skip("root reads a file whatever its mode")
    repo = _build(tmp_path)
    assert _install(repo.main, "--force").returncode == 0
    hook = repo.hooks / "commit-msg"
    if change == "missing":
        hook.unlink()
    elif change == "older":
        hook.write_text("#!/usr/bin/env bash\n# an older generation\n", encoding="utf-8")
    else:
        hook.chmod(0)

    warning = _stale_hook_warning_in(repo.worktree)
    assert warning is not None, "the drift was not reported"
    assert f"commit-msg {DRIFTS[change]} ({hook})" in warning
    assert "install_hooks.py --force" in warning
    # --force replaces a commit-msg hook of the contributor's own, so say so.
    assert "replaces both hooks" in warning


def test_no_warning_when_both_hooks_are_current(tmp_path: Path) -> None:
    repo = _build(tmp_path)
    assert _install(repo.main, "--force").returncode == 0
    assert _stale_hook_warning_in(repo.worktree) is None
