# The Pre-commit Hook

> **Last updated**: 2026-12-12
> The local copy of the checks, run on every commit, and the `commit-msg`
> hook beside it. Split out of the
> [automation catalogue](automation-catalogue.md), which lists everything
> else that runs without a human typing the steps.

## What it runs

`python scripts/install_hooks.py [--force]` writes two hooks, `pre-commit`
and `commit-msg`, into whatever directory `git rev-parse --git-path hooks`
names (so linked worktrees and `core.hooksPath` both work). An existing hook
stops the install and nothing is written; `--force` overwrites both,
including a `commit-msg` hook of your own. The pre-commit hook runs
`scripts/pre_commit.py`, and both hooks run their script with the Python
that `PYTHON` names; without it, and with no virtual environment activated,
with the main checkout's `.venv/bin/python`; otherwise with the first
`python3`, then `python`, on the `PATH`. That script is
**version-controlled** and warns when an installed hook has drifted from the
installer or is missing. Sixteen steps (three regenerations, then thirteen checks), target
under 10 s:

0. regenerate `FILEMAP.md` and `docs/merged-prs.md`, flip merged PRs' plan
rows, and stage them ·
1. `gofmt -l` on staged Go blobs (CRLF-safe) · 2. `ruff check agents/` ·
3. `cargo fmt --check` · 4. doc links · 5. leaked markup · 6. status markers ·
7. RFC index freshness · 8. ROADMAP status rows · 9. file sizes (`--strict`) ·
10. plan status, on the staged copies (no "PR open" row for a merged PR) · 11. amendment
evidence · 12. methodology conformance · 13. local-only references, on the
staged copies (no tracked file names a file in `docs/pr-reviews/`). A step that
exits 3 could not run in this checkout (a shallow clone, a merge conflict left
unresolved, or git that cannot read the staged copies): it is reported as
skipped, its file is not
staged, and its reason is repeated after the results.

Because the hook is outside version control it is absent for anyone who did
not run the installer. Since the CI-promotion PR every step has a CI
counterpart: gofmt and cargo fmt in the `Go` / `Rust` jobs, ruff in `Python`,
the doc checks and FILEMAP freshness in `Docs hygiene`, the RFC index, the
ROADMAP status rows and file sizes in `Validate configs` / `File size check`.
The hook is the fast local copy, not the only copy.

## The commit-msg hook

The `commit-msg` hook runs `scripts/checks/local_only_refs.py --stdin
"commit message"` on the message git is about to record, and refuses one
that names a file inside `docs/pr-reviews/` (the
[paraphrase rule](review-process.md#the-paraphrase-rule)). The `Validate PR
Title` job checks the same messages, because a squash merge keeps them on
`main`, but by then the fix is a reword and a force push.

The hook reads the message as git keeps it by default. With `-m` or `-F` no
editor runs and git keeps the message as given, so the hook reads it whole,
comment lines too. After an editor, git drops comment lines and cuts the
message at the scissors line that `git commit -v` writes above the staged
diff, and the hook does the same. So neither that diff nor the commented
status `git rebase -i` writes, which repeats nearby commits' subjects, stops
the commit that removes a reference. When `core.commentChar` or
`core.commentString` is `auto` (whichever of the two git reads last), git
picks its comment character from `#;@!$%^&|:`, so the hook drops every line
that starts with one of them. A line of your own that starts with one then
goes unchecked by the hook; CI still checks it. If the message cannot be
read, the hook stops the commit rather than pass it unchecked.

The hook cannot tell some settings from the default. Where `commit.cleanup`
or `--cleanup` keeps comment lines after an editor, a comment that names a
report passes the hook, and the `Validate PR Title` job still fails it. The
other way round, a `GIT_EDITOR` of `:` that you set yourself, or
`--cleanup=strip` or `commit.cleanup=strip` with `-m` or `-F`, makes the hook
read lines git drops, so it may refuse a commit git would record clean: use
`--no-verify` there.

After an editor, the hook also stops reading at any line shaped like git's
scissors line, one you typed or quoted included, while git stops only at its
own: a reference below such a line passes the hook, and CI still fails it.
`git commit --fixup` and `--squash` write the old subject into the new
message, after `amend!`, `fixup!` or `squash!`, and git keeps that line until
the rebase that folds the commits together. So where the old subject names a
report the hook refuses them: reword with `git rebase -i` instead.

On a branch without the script the hook skips, with a note, as the
pre-commit hook does. `git commit --no-verify` skips both hooks.

## Related documentation

- [automation-catalogue.md](automation-catalogue.md) — every target, script and workflow
- [enforcement-matrix.md](enforcement-matrix.md) — which checks CI requires
