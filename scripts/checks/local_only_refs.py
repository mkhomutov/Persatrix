#!/usr/bin/env python3
"""Fail when a committed file names a file that only one machine has.

The paraphrase rule (docs/methodology/review-process.md#the-paraphrase-rule):
a committed file, a commit message or a PR's text never names a local-only
file, because no clean checkout has it. A finding from a review report is
paraphrased instead. This check reads every tracked text file for a path
inside a folder listed in :data:`LOCAL_ONLY_DIRS`, such as
``docs/pr-reviews/<report>.md``, written whole or relative (``../pr-reviews/…``).
CI reads its checkout; the pre-commit hook passes ``--staged`` and reads the
copies the commit takes, which may differ from the working copy. With
``--stdin`` it reads a PR's title and body, or a commit message (the
commit-msg hook), as UTF-8; with ``--commits`` the messages of
a range of commits, which a squash merge here keeps in the commit on ``main``.

**Why an explicit list, not .gitignore.** Most of what .gitignore excludes is
made again by any checkout — the virtual environment, build output, a local
``.env`` copied from its example, a persona's ``.db`` store — and the guides
must name those paths to explain setup. What the rule protects is working
notes that exist on one machine, and only the review reports' folder holds
them. A unit test fails if a listed folder stops being ignored, so the list
cannot drift into naming a tracked one. A new local-only folder for notes is
added here, and to the folder doc_links.py, file_size.py and
amendment_evidence.py each leave out on their own.

**Why the folder's own name passes.** The rule is stated by naming the folder
(``docs/pr-reviews/``, its ``**`` glob in a size check's excludes), and that
points no reader at anything they lack. A reference is a file name after the
folder. So no file is exempt: the files that state the rule name only the
folder. A placeholder that starts with ``<`` or ``…`` also passes.

**What it does not catch.** A report's file name on its own, with no folder
before it; a path built from pieces in code; prose that sends a reader to the
folder without naming a file; and a squash message as edited in the merge
dialog. Review still owns those. It matches the folder's last name in any
place and letter case, so a tracked folder of that name elsewhere would be
flagged too; there is none.

Usage::

    python scripts/checks/local_only_refs.py              # tracked files
    python scripts/checks/local_only_refs.py --staged     # their staged copies
    python scripts/checks/local_only_refs.py --stdin LABEL < text
    python scripts/checks/local_only_refs.py --commits BASE..HEAD

Exit code: 0 clean, 1 with each reference listed, 2 when git cannot read the
range, 3 (skipped) when git cannot list the tracked files or, with
``--staged``, read their staged copies (it has a 10 s limit).
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from collections.abc import Iterator
from pathlib import Path, PurePosixPath
from typing import NamedTuple

REPO_ROOT = Path(__file__).resolve().parent.parent.parent

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts._git import git_bytes, git_output  # noqa: E402
from scripts.checks import SKIPPED, ensure_utf8_stdout  # noqa: E402

# Folders that hold working notes no clean checkout has. Each must stay in
# .gitignore (a unit test checks it).
LOCAL_ONLY_DIRS: tuple[str, ...] = ("docs/pr-reviews/",)

_NAMES = "|".join(re.escape(PurePosixPath(d).name) for d in LOCAL_ONLY_DIRS)
# The folder's name, not the tail of a longer one, then a separator and a file
# name that starts with a letter or digit. The separator is slashes or
# backslashes, not both, and a backslash before a lone letter such as the n in
# "docs/pr-reviews\n" is a string escape, not a Windows path.
_REFERENCE_RE = re.compile(
    rf"(?<![\w.-])(?:{_NAMES})(?:/+|\\+(?![abfnrtv](?!\w)))\w[^\s`'\"()<>\[\]]*",
    re.IGNORECASE,
)
# The path before the folder's name, kept for the report: docs/, ../, a URL.
_PATH_CHARS = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.-/\\:")
# Git's own test for a binary file: a NUL byte near the start.
_BINARY_PROBE = 8000
# A submodule's index entry names a commit in another repository, not a blob.
_GITLINK = b"160000"

RULE = "docs/methodology/review-process.md#the-paraphrase-rule"


class Reference(NamedTuple):
    where: str  # a file's path, a commit, or the label given with --stdin
    line: int
    path: str  # the reference as written


def references(text: str, where: str) -> list[Reference]:
    """Every path inside a local-only folder that *text* names."""
    found: list[Reference] = []
    # Split on newlines only: splitlines() also breaks at a form feed or a
    # record separator, and the line numbers would drift from an editor's.
    for number, line in enumerate(text.split("\n"), start=1):
        for match in _REFERENCE_RE.finditer(line):
            start = match.start()
            while start > 0 and line[start - 1] in _PATH_CHARS:
                start -= 1
            path = line[start : match.end()].rstrip(".,;:")
            found.append(Reference(where, number, path))
    return found


def _working_copies(repo_root: Path) -> Iterator[tuple[str, bytes]] | None:
    """Each tracked file's path and its bytes in the working tree, or ``None``
    when git cannot list them. A file missing from the working tree is skipped.
    A link is read as git stores it, as its target's path: CI's checkout has no
    report for a link into the folder to reach."""
    listing = git_bytes(repo_root, "ls-files", "-z")
    if listing is None:
        return None

    def read() -> Iterator[tuple[str, bytes]]:
        for raw in listing.split(b"\0"):
            if not raw:
                continue
            # The label is readable text; the file is opened by its name's own
            # bytes, which on Linux need not be UTF-8.
            rel = raw.decode("utf-8", errors="replace")
            path = repo_root / os.fsdecode(raw)
            try:
                data = os.fsencode(os.readlink(path)) if path.is_symlink() else path.read_bytes()
            except OSError:
                continue
            yield rel, data

    return read()


def _staged_copies(repo_root: Path) -> Iterator[tuple[str, bytes]] | None:
    """Each tracked file's path and its bytes in the index, which is what a
    commit takes, or ``None`` when git cannot read them."""
    listing = git_bytes(repo_root, "ls-files", "-z", "--stage")
    if listing is None:
        return None
    entries: list[tuple[str, bytes]] = []
    for raw in listing.split(b"\0"):
        meta, tab, rel = raw.partition(b"\t")
        if not tab:
            continue
        mode, sha, _stage = meta.split(b" ")
        if mode != _GITLINK:
            entries.append((rel.decode("utf-8", errors="replace"), sha))
    batch = git_bytes(
        repo_root, "cat-file", "--batch", stdin=b"".join(sha + b"\n" for _, sha in entries)
    )
    if batch is None:
        return None

    def read() -> Iterator[tuple[str, bytes]]:
        pos = 0
        for rel, _sha in entries:
            end = batch.index(b"\n", pos)
            header = batch[pos:end].split(b" ")  # "<sha> blob <size>" or "<sha> missing"
            pos = end + 1
            if len(header) != 3:
                continue
            size = int(header[2])
            yield rel, batch[pos : pos + size]
            pos += size + 1

    return read()


def scan_tracked(repo_root: Path, *, staged: bool = False) -> tuple[int, list[Reference]] | None:
    """``(files read, references)`` over the tracked text files — their staged
    copies when *staged* — or ``None`` when git cannot list them. Binary files
    are skipped."""
    files = _staged_copies(repo_root) if staged else _working_copies(repo_root)
    if files is None:
        return None
    read = 0
    found: list[Reference] = []
    for rel, data in files:
        if b"\0" in data[:_BINARY_PROBE]:
            continue
        read += 1
        found.extend(references(data.decode("utf-8", errors="replace"), rel))
    return read, found


def scan_commits(repo_root: Path, revision_range: str) -> tuple[int, list[Reference]] | None:
    """``(messages read, references)`` for the commits in *revision_range*,
    or ``None`` when git cannot read the range."""
    # NUL between commits: git refuses it inside a message, so no message can
    # end its record early.
    log = git_output(repo_root, "log", "-z", "--format=%H%n%B", revision_range, "--")
    if log is None:
        return None
    read = 0
    found: list[Reference] = []
    for record in log.split("\0"):
        sha, sep, message = record.partition("\n")
        if not sep:
            continue
        read += 1
        found.extend(references(message, f"commit {sha[:12]}"))
    return read, found


def main(argv: list[str] | None = None) -> int:
    ensure_utf8_stdout()
    parser = argparse.ArgumentParser(
        description="Fail when committed text names a local-only file."
    )
    source = parser.add_mutually_exclusive_group()
    source.add_argument(
        "--staged",
        action="store_true",
        help="read the tracked files' staged copies, which a commit takes",
    )
    source.add_argument(
        "--stdin", metavar="LABEL", help="check the text on stdin, reported as LABEL"
    )
    source.add_argument(
        "--commits", metavar="RANGE", help="check the messages of the commits in RANGE"
    )
    args = parser.parse_args(argv)

    folders = ", ".join(LOCAL_ONLY_DIRS)
    if args.stdin is not None:
        # As UTF-8, which git writes a message in, whatever the locale: on
        # Windows Python reads a pipe in the ANSI code page, which cannot
        # decode every UTF-8 byte.
        text = sys.stdin.buffer.read().decode("utf-8", errors="replace")
        found = references(text, args.stdin)
        print(f"[SCAN] Checked {args.stdin} for paths inside {folders}")
    elif args.commits is not None:
        scanned = scan_commits(REPO_ROOT, args.commits)
        if scanned is None:
            print(f"[ERROR] git could not read the commits in {args.commits}")
            return 2
        count, found = scanned
        print(
            f"[SCAN] Checked {count} commit message(s) in {args.commits} for paths inside {folders}"
        )
    else:
        listed = scan_tracked(REPO_ROOT, staged=args.staged)
        if listed is None:
            print("[SKIP] git could not read the tracked files")
            return SKIPPED
        count, found = listed
        copies = " (staged copies)" if args.staged else ""
        print(f"[SCAN] Checked {count} tracked text file(s){copies} for paths inside {folders}")

    if found:
        print(f"\n[FAIL] {len(found)} reference(s) to a local-only file:")
        for ref in found:
            print(f"  {ref.where}:{ref.line}: {ref.path}")
        print(f"\nNo clean checkout has these. Paraphrase the finding instead ({RULE}).")
        return 1
    print("[OK] Nothing names a local-only file.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
