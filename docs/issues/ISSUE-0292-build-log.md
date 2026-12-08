# ISSUE-0292 — the filing's log: what other documents said, its later notes and the ruling's review (record)

**Companion to**: [ISSUE-0292](ISSUE-0292-memory-store-newer-than-its-build-is-opened-not-refused.md)
**Covers**: what other documents said when the issue was filed, the filing's later dated notes, and the review of the ruling's record with what was done about each finding
**Fix**: [#1172](https://github.com/mkhomutov/Persatrix/pull/1172), recorded with its review in [a log of its own](ISSUE-0292-fix-build-log.md)

Split out on 2026-12-07, when the note that records the maintainer's
ruling took the issue past the point where a file should be split,
about 2 900 words. Splitting rather than trimming follows the precedent
of [ISSUE-0293's log](ISSUE-0293-build-log.md), where a section and
dated notes also moved whole. The issue keeps the finding, the runs,
the proposed fix, the note that says how it was filed, and the ruling.

The first section is moved whole from the issue's Context, and the two
notes after it whole from the issue's Notes. In them, "above" is the
issue's text.

## What other documents said when the issue was filed

Moved whole. It describes the documents as they stood on 2026-12-06.
The ruling of 2026-12-07 reworded the plan's box and added a dated
correction to each of the two released notes. The template and the
release cycle are as they were.

Other documents still read as if every store refused:

- The [v0.4.0 plan](../v0.4.0-plan.md)'s tag-PR checklist has the box
  "Migration gate in the report's Final Pre-Tag Verification: a
  `v0.3.16` store opened by this build and the downgrade refused". Its
  own Upgrade Note 1 says an older agent build fails on a migrated
  memory store, so the plan says both.
- The [version plan template](../templates/VERSION_PLAN_TEMPLATE.md) has
  the same box, and the
  [release cycle](../methodology/release-cycle.md) asks for "the older
  build refusing the migrated store".
- Two released notes in the [changelog](../../CHANGELOG.md) say it to
  operators. The `[0.3.12]` Upgrade Notes, for a release that migrated
  both stores: "a migrated store refuses to open under an older
  binary". The `[0.3.15]` notes: a store at "persona-memory 19" under a
  v0.3.14 binary "meets a `user_version` from the future". The memory
  store keeps its version in a table, not in `user_version`, and
  `v0.3.14` opened a store at 20 with no error, as above.

What they say holds for the channels store and the accounts store. For
a memory store the downgrade is not refused. The
[v0.3.12 report](../manual-tests/v0.3.12-execution-report.md) shows the
split: its migration gate proved the refusal on the channels store, and
for the memory store it proved the upgrade only. v0.4.0 migrates the
memory store too, so whoever ticks its box meets the same split.

## Notes moved from the issue

> 2026-12-06 — #1166 merged the same day, before this issue did, and
> ISSUE-0291 is resolved. The text above was brought up to date: the
> runner's table and the older-build runs were made again on `main`
> with migration 21 in it, with the same results, and what was first
> taken from that pull request's description is now cited from the
> changelog's Upgrade Notes row and the plan's Upgrade Note 1.
>
> 2026-12-07 — the two runs of the real `v0.3.16` process were added:
> the one on a store with the version column renamed, and the one that
> takes direct messages on a store at 21, with its run on a store at
> 20 beside it.

## The review of the ruling's record, 2026-12-07

The ruling was written down by
[#1171](https://github.com/mkhomutov/Persatrix/pull/1171). It was
reviewed once before merge, by a reviewer who had not seen it written.
Every fact the text added held. The ten findings were about how the
ruling is recorded, and about wording.

| # | Severity | Finding | What was done |
|---|----------|---------|---------------|
| F-1 | Medium | The tag PR's box cannot be ticked without the fix, so the tag waits for a fix the same text called unslotted, and no sequencing amendment says so. The commit message gave "unslotted" as ruled where the note gave it as the drafter's reading. | Fixed in the note: what was ruled and what is the drafter's reading are two paragraphs, and the second says the fix gates the tag, scopes nothing and waits for an amendment to ratify it. The amendment itself is not written. |
| F-2 | Medium | The rule that the fix merges before the release gate was not where whoever starts the gate reads it. | Fixed: a box in the plan's list for the pull request that runs the gate, and a sentence in the assistants' shared instructions. |
| F-3 | Low | The correction on the `[0.3.15]` note could be read as "going back is fine for a memory store". It said "binary" where the run used the memory classes, and "version 20" where that release shipped 19. | Fixed: reworded, and it says going back is still not supported. |
| F-4 | Low | "No build has refused", in the correction on the `[0.3.12]` note, goes stale once the fix lands. | Fixed: "No release up to v0.3.16". |
| F-5 | Low | The issue passed its split point, at 2 914 words. | Fixed: this log. |
| F-6 | Low | The plan is over its word cap on an allowlist entry whose stated reason covers the trust score's lines only. | Fixed as far as a comment can: the entry's comment names these lines and says no ruling covers them yet. |
| F-7 | Low | The box's last clause did not say which agent the gate shows refusing. | Fixed: a persona, on a store marked newer. |
| F-8 | Low | The pull request's title said the store "is refused". | Fixed: "is to be refused". |
| F-9 | Info | "True from the next release on" holds only if the fix ships in v0.4.0. | Fixed: "once the fix has shipped". |
| F-10 | Info | Sentences above the note read as current and were not. ISSUE-0293 had no pointer to the point left undecided about it. | Fixed: the section on other documents moved here, three sentences say they were ruled on, and ISSUE-0293's log has a note. |

The reviewer's own run, repeated by a second reader: the memory classes
of `v0.3.14` opened a store at version 19 and one at version 20 with no
error, the store's version unchanged and its `user_version` 0.

Not checked by anyone: the Go refusal as a run (it was read), writes by
an older build on a newer store, and the published release pages.
