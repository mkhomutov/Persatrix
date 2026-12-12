#!/usr/bin/env python3
"""Install the git hooks where git actually reads hooks from.

Creates (or overwrites with ``--force``) two hook scripts:

* ``pre-commit`` runs ``scripts/pre_commit.py``, the fast checks.
* ``commit-msg`` runs ``scripts/checks/local_only_refs.py --stdin`` on the
  commit message, so a message that names a local-only file is refused
  before git records it, not later in CI, where the fix is a reword and a
  force push.

Each runs its script with ``$PYTHON``; without it, and with no virtual
environment activated, with the main checkout's ``.venv/bin/python``;
otherwise with the first ``python3``, then ``python``, on the ``PATH``. The
generated hooks work on Windows (Git for Windows), macOS, and Linux.

The destination is resolved per invocation rather than assumed to be
``.git/hooks/``: every linked worktree shares the main checkout's hooks
directory, and ``core.hooksPath`` overrides it outright.  Run this from any
worktree — the path it reports is the one git will read.

Usage::

    python scripts/install_hooks.py [--force]

Options:
    --force   Overwrite existing hooks without prompting. Without it, an
              existing hook stops the install and nothing is written.
"""

from __future__ import annotations

import argparse
import os
import stat
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.checks import ensure_utf8_streams  # noqa: E402

# Variables through which git inherits *which repository* it is operating on.
# They must not leak into the resolution below: git honours them over ``cwd``,
# so an installer run from inside another hook, `git rebase -x`, or
# `git bisect run` would otherwise resolve — and install into — whichever
# repository git was already working on. Deliberately narrow: config- and
# transport-level GIT_* variables are left alone, because `core.hooksPath` may
# legitimately arrive through `GIT_CONFIG_GLOBAL`.
_GIT_REPO_LOCATION_VARS = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_COMMON_DIR",
    "GIT_INDEX_FILE",
)

# Generous: this is a local metadata read, so anything approaching it means
# git is wedged rather than slow, and the caller wants an answer either way.
_GIT_TIMEOUT_S = 10


def _hooks_dir() -> Path | None:
    """Return the directory git actually reads hooks from, or ``None``.

    Not ``REPO_ROOT / ".git" / "hooks"``: inside a linked worktree
    ``<worktree>/.git`` is a *file* (a gitdir pointer), so that form both
    fails the is-a-directory guard and names a path git never reads. Hooks
    live in the common git dir, which every worktree shares.

    ``git rev-parse --git-path hooks`` resolves the effective location in one
    call — it returns the common dir's ``hooks`` from a linked worktree and
    honours a ``core.hooksPath`` override. The path is relative to the repo
    root when git is run there, so relative results are anchored to
    :data:`REPO_ROOT`.

    ``None`` means git could not answer — not installed, not a repository, or
    refusing it (``detected dubious ownership`` is the common one). There is
    deliberately no filesystem fallback: the obvious guess is wrong in exactly
    the case this function exists for, since in a linked worktree
    ``REPO_ROOT / ".git"`` is a *file* and creating ``hooks`` beneath it raises
    ``NotADirectoryError``. Callers report the failure instead of guessing.
    """
    env = {k: v for k, v in os.environ.items() if k not in _GIT_REPO_LOCATION_VARS}
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--git-path", "hooks"],
            cwd=REPO_ROOT,
            capture_output=True,
            # Explicit codec rather than ``text=True``: that decodes with the
            # locale encoding and raises UnicodeDecodeError, which derives from
            # ValueError and so escapes the except clause below entirely.
            encoding="utf-8",
            errors="replace",
            check=True,
            # A hung git (index.lock contention, a network-backed checkout, a
            # credential helper prompting on stdin) must not block forever.
            # TimeoutExpired is a SubprocessError, so it lands in the same
            # fallback as any other failure.
            timeout=_GIT_TIMEOUT_S,
            env=env,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    if not out:
        return None
    hooks = Path(out)
    return hooks if hooks.is_absolute() else REPO_ROOT / hooks


def installed_hook_paths() -> dict[str, Path] | None:
    """Return the path git reads each hook in :data:`HOOKS` from, or ``None``.

    The public counterpart to :func:`_hooks_dir`, for callers that need to
    inspect the *installed* hooks — notably ``scripts/pre_commit.py``, which
    compares each against :data:`HOOKS` to spot a stale install.
    """
    hooks = _hooks_dir()
    return None if hooks is None else {name: hooks / name for name in HOOKS}


# The hooks are built from the blocks below, so both find the checkout and
# pick a Python the same way. "@HOOK@" is the hook's name and "@SCRIPT@" the
# tracked script it runs; the blocks hold shell braces, so str.format is not
# used.
_HEADER = """\
#!/usr/bin/env bash
# Auto-generated by scripts/install_hooks.py — do not edit manually.
# To regenerate: python scripts/install_hooks.py --force
"""

_ROOT = """
# Resolve the working tree THIS commit belongs to.
#
# `$0` is not usable for that: linked worktrees share the main checkout's
# `.git/hooks` directory, so `dirname "$0"/../..` resolves to the MAIN
# checkout no matter which worktree is committing. The hook would then
# regenerate FILEMAP.md against the main checkout's path while `git ls-files`
# and `git add` act on the committing worktree's index (GIT_DIR /
# GIT_INDEX_FILE are inherited) — writing one tree's file map into the other
# tree's working copy and leaving the main checkout dirty and wrong.
#
# `git rev-parse --show-toplevel` reads the inherited GIT_DIR and returns the
# committing worktree every time, main or linked.
REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null)"
if [ -z "$REPO_ROOT" ]; then
    REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
fi
cd "$REPO_ROOT" || exit 1
"""

_GUARD = """
# The hook is shared across every worktree, but the script it delegates to is
# tracked content and so varies per branch. A worktree checked out on a branch
# that predates @SCRIPT@ (or an orphan/docs-only branch) has no
# copy to run — skip rather than reject the commit with a bare interpreter
# error naming a file the author never expected to need.
if [ ! -f @SCRIPT@ ]; then
    echo "@HOOK@: no @SCRIPT@ on this branch — skipping checks." >&2
    exit 0
fi
"""

_PYTHON = """
# Which Python runs the checks: $PYTHON when set (make, by contrast, ignores
# an exported PYTHON); else, with no virtual environment activated, the main
# checkout's .venv, which every worktree shares and which has the dev
# dependencies the checks need; else the first python3, then python, on the
# PATH.
if [ -z "${PYTHON:-}" ] && [ -z "${VIRTUAL_ENV:-}" ]; then
    # The main checkout's .git, which git names the same from every worktree.
    # A git too old for --path-format echoes the flag back, so the path it
    # makes does not exist and the hook falls through to python3.
    MAIN_GIT_DIR="$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null)"
    case "$MAIN_GIT_DIR" in
        */.git)
            VENV_PYTHON="${MAIN_GIT_DIR%/.git}/.venv/bin/python"
            if [ -e "$VENV_PYTHON" ]; then
                PYTHON="$VENV_PYTHON"
            elif [ -L "$VENV_PYTHON" ]; then
                # Stop rather than run a python3 that lacks the dev dependencies.
                echo "@HOOK@: $VENV_PYTHON is a broken link." >&2
                echo "Rebuild the main checkout's .venv, or name another interpreter:" >&2
                echo "    PYTHON=/path/to/python git commit" >&2
                exit 1
            fi
            ;;
    esac
fi
if [ -z "${PYTHON:-}" ]; then
    if command -v python3 >/dev/null 2>&1; then
        PYTHON=python3
    elif command -v python >/dev/null 2>&1; then
        PYTHON=python
    else
        echo "Error: Python not found. Set PYTHON env var." >&2
        exit 1
    fi
fi
"""

# git names the message file from the folder it started the hook in, and may
# name it by a relative path, so the hook opens it before the cd in _ROOT.
_OPEN_MESSAGE = """
# Open the message file now: git names it from the folder it started this
# hook in, and the hook moves to the top of the working tree below, so that it
# runs this branch's own copy of the check.
exec 3<"$1" || exit 1
"""

# The pattern matches git's scissors line, and any line like it: a prefix with
# no spaces (git's is the comment string, "#" unless core.commentChar or
# core.commentString says otherwise), one or more spaces, and 24 dashes either
# side of ">8". Git cuts only at its own, and only with -v or
# --cleanup=scissors; the hook cuts at any after an editor, so it may miss a
# reference below a line typed to look like one, which CI still reads. The
# candidates are the characters git picks a comment character from under
# "auto" (adjust_comment_line_char in git's builtin/commit.c). Raw, so the
# backslashes reach the hook.
_CHECK_MESSAGE = r"""
# The paraphrase rule (docs/methodology/review-process.md#the-paraphrase-rule):
# refuse a message that names a local-only file, as CI would. Read the message
# as git keeps it by default. Git sets GIT_EDITOR to ":" for this hook when no
# editor ran (-m, -F): git then keeps the message as given, so read it whole.
# After an editor, git drops comment lines and cuts the message at the
# scissors line that `git commit -v` writes above the staged diff. So do the
# same: else a diff that removes a reference, or the commented status that
# `git rebase -i` writes, which repeats the subjects of nearby commits, would
# stop the very commit that removes the reference.
#
# Three cases read more than git keeps, and may refuse a commit git would
# record clean: a GIT_EDITOR of ":" set by you rather than git, and
# --cleanup=strip or commit.cleanup=strip with -m or -F. Nothing here tells
# them from the default. Use --no-verify.
#
# The filters run in the C locale: in a UTF-8 one, BSD sed stops at a byte
# that is not UTF-8, and the check would see only the lines before it. The
# check reads its input as UTF-8 whatever the locale.
export LC_ALL=C
SCISSORS='^[^[:space:]]\{1,\}  *-\{24\} >8 -\{24\}$'
# Whether git picks its comment character itself: core.commentChar or
# core.commentString is "auto", in any letter case. Git goes by whichever of
# the two it reads last, so only the last line of the listing counts.
comment_auto() {
    last="$(git config --get-regexp '^core\.comment(char|string)$' | tail -n 1)"
    case "${last#* }" in [Aa][Uu][Tt][Oo]) return 0 ;; esac
    return 1
}
set -o pipefail
if [ "${GIT_EDITOR-}" = ":" ]; then
    cat <&3
elif comment_auto; then
    # Which of these git chose depends on the message and on git's version:
    # drop every line that starts with any of them. A line of your own that
    # starts with one goes unchecked here; CI still checks it.
    sed -n -e "/$SCISSORS/q" -e '/^[#;@!$%^&|:]/d' -e p <&3
else
    sed -n -e "/$SCISSORS/q" -e p <&3 | git stripspace --strip-comments
fi | "$PYTHON" scripts/checks/local_only_refs.py --stdin "commit message"
# The check's own failure comes first: when it cannot start, the step that
# feeds it fails too, for want of a reader, and the message is not to blame.
status=("${PIPESTATUS[@]}")
if [ "${status[1]}" != 0 ]; then
    exit "${status[1]}"
fi
if [ "${status[0]}" != 0 ]; then
    echo "commit-msg: the message could not be read and was not checked." >&2
    echo "The commit is stopped. Bypass with: git commit --no-verify" >&2
    exit 1
fi
"""


def _hook(name: str, script: str, *blocks: str) -> str:
    """One hook's text: the header, then *blocks* in order, the run step last."""
    text = "".join(blocks).replace("@HOOK@", name).replace("@SCRIPT@", script)
    return _HEADER + text


HOOK_CONTENT = _hook(
    "pre-commit",
    "scripts/pre_commit.py",
    _ROOT,
    _GUARD,
    _PYTHON,
    '"$PYTHON" scripts/pre_commit.py\n',
)

COMMIT_MSG_HOOK_CONTENT = _hook(
    "commit-msg",
    "scripts/checks/local_only_refs.py",
    _OPEN_MESSAGE,
    _ROOT,
    _GUARD,
    _PYTHON,
    _CHECK_MESSAGE,
)

# Every hook the installer writes, by the name git runs it under.
HOOKS: dict[str, str] = {
    "pre-commit": HOOK_CONTENT,
    "commit-msg": COMMIT_MSG_HOOK_CONTENT,
}


def main(argv: list[str] | None = None) -> int:
    ensure_utf8_streams()

    parser = argparse.ArgumentParser(description="Install the git hooks.")
    parser.add_argument("--force", action="store_true", help="Overwrite existing hooks.")
    args = parser.parse_args(argv)

    # git's own answer is the repository check: it resolves the hooks
    # directory from any worktree, main or linked, and a failure to resolve is
    # exactly the not-a-repository case. A separate ``.git`` probe would be a
    # second, weaker mechanism that disagrees with this one — it passes on a
    # linked worktree's ``.git`` *file* and would send the writes below into a
    # path git never reads.
    hooks_dir = _hooks_dir()
    if hooks_dir is None:
        print(
            "Error: could not resolve this repository's hooks directory. "
            "Is git installed, and is this a git repository?",
            file=sys.stderr,
        )
        return 1

    hooks_dir.mkdir(parents=True, exist_ok=True)
    paths = {name: hooks_dir / name for name in HOOKS}

    # All or nothing: a hook someone wrote for themselves is not overwritten
    # without --force, and the others are not installed beside it either.
    existing = [path for path in paths.values() if path.exists()]
    if existing and not args.force:
        for path in existing:
            print(f"Hook already exists at: {path}")
        print("Use --force to overwrite.")
        return 1

    for name, path in paths.items():
        # newline="\n" keeps the hook LF-terminated (a CRLF shebang line breaks
        # the hook under Git for Windows' bash). Path.open() rather than
        # Path.write_text(newline=...) so this installer runs under a 3.9
        # `python3` too — the kwarg form is 3.10+.
        with path.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write(HOOKS[name])

        if os.name != "nt":
            st = path.stat()
            path.chmod(st.st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

        print(f"✓ {name} hook installed at: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
