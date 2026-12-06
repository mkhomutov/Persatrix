# ISSUE-0291 — the trust score's retirement, PR by PR (record)

**Companion to**: [ISSUE-0291](ISSUE-0291-trust-score-is-seeded-and-stored-and-the-runtime-never-changes-it.md)
**Covers**: what each PR of the retirement removed and settled, what it left for the next, and what a revert of the first one leaves in a store
**Order**: the runtime with the eval driver, the configuration, the documents, then the store migration, which closes the issue

Split out of [ISSUE-0291](ISSUE-0291-trust-score-is-seeded-and-stored-and-the-runtime-never-changes-it.md)
on 2026-12-05, when the configuration PR's note would have taken the issue
past its 3 000-word limit. Splitting rather than trimming follows the
precedent of [ISSUE-0180](ISSUE-0180-design-record.md). The issue keeps the
evidence, the fix list and the two notes that say what was ruled. This file
holds what each PR did with them, and each later PR of the retirement
writes its note here.

The first two notes are moved whole, as they stood in the issue's Notes. In
the first, "the four points left open above" are the issue's
[Open for the first PR to settle](ISSUE-0291-trust-score-is-seeded-and-stored-and-the-runtime-never-changes-it.md#proposed-fix--investigation-path),
"the Context" is the issue's, and the items are those of its fix list. The
third note was written with the configuration PR, the fourth with the
documents PR and the fifth with the migration PR; none of the three has
stood anywhere else.

A PR that reverts the retirement reads the second note first, then the end
of the fifth: since the migration, reverting commits is not enough.

---

## Notes

> 2026-12-04, the first PR — it took the score out of the runtime
> (item 1) and settled the four points left open above. The Context
> describes the tree before it; `agents/memory/relationship_decay.py` is
> deleted.
>
> - **The note** goes with the score. Its field on the relationship
>   record and the prompt's `Notes:` line are removed. `update_trust` was
>   the only writer, and a new writer would be a new feature that needs
>   its own rule on who may read the note. The `relationships.notes`
>   column goes in the migration that drops `trust_score`.
> - **The `relationships` block** is no longer read. Starting an agent
>   seeds nothing, and `PersonaAgent.relationships` is removed. Until the
>   configuration PR (item 2) the block still passes `make validate` and
>   does nothing. A persona whose configuration sets it logs one
>   warning that says so, each time it starts. The eval driver starts
>   a persona from the shipped file for each recipe it runs, so a
>   replay of the goldens prints the warning once per recipe. An agent
>   that is not a persona logs nothing: its block was never read. That
>   PR removes the warning with the block. It removes the whole block
>   from the schema and the shipped file, not `trust_level` alone, and
>   stops EXP-001's harness writing the empty block into the config it
>   builds (`evaluators/exp001/deployment.py`). The harness's
>   `panel.yaml` is recorded material and keeps its line.
> - **`query_inbound_trust`** is removed, and
>   [RFC 0029](../rfcs/0029-personal-society-storage-split.md) carries a
>   dated note that its `bonds_inbound` projection needs a new design.
>   The schema's `memory.relationship` object goes with `decay_rate` in
>   the configuration PR.
> - **The prompt.** In the one case that showed the line, the prompt
>   before and after differs by `Trust: 0.90` and nothing else. The six
>   goldens replay, and no request hash moved.
>
> Item 4 landed with it, since the eval driver called what item 1
> removes. The driver seeds nothing now, and its end state holds
> `persona:<id>:relationship.interactions.<peer>`, the number of
> interactions recorded with a peer. `EVAL-MEMORY-001` checks that
> count. `EVAL-WORKING-001`'s check is removed: its one interaction
> never closes, so nothing is recorded. The five seeds are removed.
>
> The test that pinned "no caller" went with the functions. In its
> place `test_cross_session_read_sites.py` lists each caller that
> writes a person's identity, the one text left on the row, with the
> check it makes before it writes.
>
> Still open: items 2, 3 and 5. `test_validate_persona.py` checks the
> two schema keys and goes with item 2. With the functions gone, item
> 5's documents are false where they were misleading: the snippets in
> `MT-MEMORY-002` call methods that no longer exist. Also for item 5,
> beyond its list:
>
> - `MT-EPOCH-001`, and the PR plans of RFCs 0016 and 0044.
> - `MT-SESSION-001` and `MT-MEMORY-MULTIUSER-001`. Each names a row
>   seeded from the configuration, and speaks of a peer's trust. No
>   start-up writes such a row now.
> - [ISSUE-0197](ISSUE-0197-zero-row-write-keeps-the-memory-write-lock.md),
>   which names the deleted decay module.
> - The old eval key, `trust.scores.<peer>`. Two tests of the eval
>   engine (`test_eval_runner.py`, `test_eval_set_loader.py`) and RFCs
>   0042 and 0044 use it as an example. The engine does not read it.
>
> The first PR carries a changelog entry and an Upgrade Notes row of
> its own, for what an operator can see: the two prompt lines, the
> block that is no longer read and its warning, the removed methods
> and the eval key. The configuration PR still adds its own entry, and
> changes that row where it says `make validate` accepts the block.
>
> 2026-12-04, what a revert of the first PR leaves — found in that
> PR's review. A revert brings the seed back, and the seed never
> writes over a row that exists (`INSERT OR IGNORE`). While the seed is
> off, a peer's row is first written without a score and takes the
> column's default, 0.5. After a revert the seed skips that row for
> good, so the peer never gets the score its configuration gives it.
> A row written before the first PR merged keeps its score, since
> nothing writes the column in between.
>
> - **Which rows.** A seed names an agent, and the seed only ever
>   wrote under the principal and epoch the agent starts under. A
>   principal or epoch set for one request never had a seeded row,
>   so a revert changes nothing for it. With the seed off, an agent's
>   row is first written when a direct message closes whose caller
>   declared itself an agent under that id, or when that peer's
>   identity is stored. Two cases leave a seeded peer's row under
>   that principal and epoch at 0.5. One is a store, or a principal
>   or epoch the agent starts under, that is first used while the
>   seed is off. The other is an entry added to the configuration,
>   or first given a `trust_level`, while the seed is off: before,
>   the next start would have seeded it ahead of any direct message.
> - **What it changes.** After a revert, that peer's prompt has no
>   `Trust:` line where it would have shown the seeded score, in the
>   one case that shows the line at all.
> - **What a revert also does.** Its description names these rows, and
>   says which of two things it does: set each to its seed, or leave
>   it at 0.5. They cannot be told from a row the seed always skipped,
>   one whose seed was added to the configuration after the row
>   existed, so setting them changes those rows too.
>
> 2026-12-05, the configuration PR — item 2. The agent schema has no
> `relationships` block and no `memory.relationship`, so `make validate`
> refuses a file that sets either, whatever its value. The shipped
> file's three blocks are removed. A test holds that no tracked YAML
> file sets one, EXP-001's recorded `panel.yaml` apart.
>
> - **`memory.relationship`** goes whole, as the first PR's note said:
>   left empty, it would be one more key that validates and does nothing.
> - **The warning** is removed. Nothing checks the schema when an agent
>   starts, so an agent started on a file that still sets a key ignores
>   it and says nothing. The Upgrade Notes say to run `make validate`.
> - **EXP-001's harness** writes no block. It refuses a panel whose
>   block is not the empty list, which it could only drop. Its
>   [record](../experiments/EXP-001-harness-choices-meetings.md#notes)
>   has a dated note, and no frozen row changed. The pre-registration
>   allows no harness change after the first scored meeting, so, by the
>   maintainer's ruling of 2026-12-05, EXP-001's result names this one
>   among
>   [what changed](../experiments/EXP-001-result-changes.md#1-what-changed-after-the-pre-registration-merged).
> - **The changelog.** The first PR's entry and its Upgrade Notes row no
>   longer say that start-up warns, and the row no longer says that
>   `make validate` accepts the block. A row of its own says what an
>   operator removes.
>
> The v0.4.0 plan's Upgrade Notes carry the removed keys, as the
> issue's note of 2026-12-04 assigns. Still open: item 5, then item 3.
> Until item 5, the persona agents guide's example entry shows the
> block and its text names `decay_rate`; a file copied from the example
> fails `make validate`.
>
> 2026-12-05, the documents PR — item 5. The documents that say how
> things work today no longer describe a trust score.
>
> - **The glossary** keeps its Trust Level entry, marked retired.
>   Three records link to it (the strategy review, the sequencing
>   amendment and EXP-002's pre-registration), and a record is not
>   rewritten. No living document uses the term except to say what was
>   retired. The Memory, Bonds and Authority Axis entries no longer
>   describe a score.
> - **The persona agents guide.** Its example entry has no
>   `relationships` block, so a file copied from it passes
>   `make validate` again. With the sessions, auth, epochs and channels
>   guides and the memory architecture diagram, it now says what
>   relationship memory holds: whom a persona has dealt with, when and
>   how often, and who each person is.
> - **Observability.** The two relationship spans are still emitted, by
>   the read and the write of a peer's identity. `trust.new`,
>   `delta.kind` and `delta.value` leave the tables: nothing sets them.
> - **The ROADMAP's six lines and the README's two.** Nothing else in
>   the README changed, as ruling (af) requires.
> - **The manual tests.** `MT-MEMORY-002` is deprecated: everything it
>   tested is removed. `MT-CHAT-004` and `MT-EPOCH-001` each gain a
>   version whose steps no longer read the score. `MT-SESSION-001` and
>   `MT-SESSION-003` each gain a version for their wording; no step of
>   either ever read it. `MT-EPOCH-001`'s first step now says its two
>   storage checks run once the interaction has closed, a gap older
>   than this change. `MT-CHAT-003` and `MT-MEMORY-MULTIUSER-001` have
>   a few words corrected and keep their version and date: the second
>   is at 2 998 words, so a version note there needs a split first. The
>   manual tests' index has two rows changed. None was run again, and
>   every recorded result stays as written.
> - **One phrase** in the open-core reserved seams document, which
>   listed "relationship/trust" among the tiers that exist.
> - **Dated notes, not rewrites**, on RFCs 0042 and 0044 for the old
>   eval key, on
>   [ISSUE-0197](ISSUE-0197-zero-row-write-keeps-the-memory-write-lock.md)
>   and
>   [ISSUE-0237](ISSUE-0237-a-memory-write-of-several-statements-is-not-atomic.md)
>   for the removed functions they name, and under the Relationship
>   heading of the memory scope axes note. That note is a draft of
>   2026-05-30 that later releases have amended and two guides link
>   to, so it says the score is retired; its text stays.
>
> Of what the first PR's note gave this step beyond the fix list:
> `MT-EPOCH-001`, `MT-SESSION-001`, `MT-MEMORY-MULTIUSER-001` and
> ISSUE-0197 are done as above. The PR plans of RFCs 0016 and 0044 are
> left: they describe PRs that have merged.
>
> Left as written, each a design or a record of its date: the two
> specs, RFC 0005 and the other RFCs with their PR plans, the two
> roadmap notes on memory quality and storage, resolved issues,
> execution reports, the sequencing amendments, the strategy documents
> and the changelog. The two tests of the eval engine keep
> `trust.scores.alice`: the engine matches a state key as a string, and
> a test is not a document.
>
> Still open: item 3, the migration that drops
> `relationships.trust_score` and `relationships.notes` and closes the
> issue. No step of a manual test still in use selects either column,
> so none breaks on a migrated store.
>
> 2026-12-06, the migration PR — item 3, the last. Memory migration 21
> (`agents/memory/_migration_trust_columns.py`) drops
> `relationships.trust_score` and `relationships.notes` and moves no
> other data. It runs by itself the first time an agent opens its store.
> The retirement is finished, so the tag rule of ruling (af) holds no
> release back.
>
> - **A plain drop, not a rebuild.** It uses SQLite's own
>   `ALTER TABLE ... DROP COLUMN`, with both drops in one transaction.
>   Neither column is in the key, an index, a view or a constraint. The
>   drop keeps the other columns, the row ids and the four indexes as
>   they are, whatever shape a store's table has. A rebuild would spell
>   the table out again and lose anything it did not name.
> - **What it refuses.** A SQLite older than 3.35.5, before it drops
>   anything: `DROP COLUMN` arrived in 3.35.0, and 3.35.5 fixed defects
>   in it that could corrupt the file. The runtime already needs 3.35.
>   SQLite itself refuses the drop on a store where someone has added an
>   index that names either column, or a view or a trigger anywhere in
>   the store that reads one. That store keeps both columns, and a
>   persona's agent does not start on it until the index, view or
>   trigger is gone.
> - **Proof on stores.** Three persona stores written by the last build
>   before the first PR, from its shipped configuration, were migrated
>   as copies. Every relationship row kept its row id and, in each
>   surviving column, its value and storage type. Every other table and
>   schema object was unchanged, and the integrity check was clean. A
>   development store left at version 15 by a July build passed the same
>   comparison in one start.
> - **An older build on a migrated store.** v0.3.16 and the last build
>   before the first PR were each run on one. Nothing refuses the store.
>   With a `relationships` block in its configuration the persona cannot
>   open its memory: the seed raises `table relationships has no column
>   named trust_score`. The later build then stops the process; v0.3.16
>   keeps it up, and that persona takes no events. Without the block it
>   starts and loses its relationship memory: every read and write but
>   the identity read fails, and the runtime logs a warning and carries
>   on. A failed record of an interaction leaves nothing on v0.3.16, and
>   on the later build the interaction's row with no count. On v0.3.16
>   the failed write also keeps the store's write lock
>   ([ISSUE-0197](ISSUE-0197-zero-row-write-keeps-the-memory-write-lock.md),
>   fixed since), so every later memory write fails until a restart. The
>   changelog's Upgrade Notes and the v0.4.0 plan's Upgrade Note 1 say
>   so.
> - **Migrations 14 and 17 cannot be replayed after it.** Each names the
>   two columns, as stores of their time had them. The runner starts
>   again from the highest version on record, so it replays one of them
>   only when `schema_version` has lost every row from that version up,
>   and on a store at 21 only an edit by hand can do that. Such a start
>   worked before this migration. It now fails on the missing column at
>   every attempt. From 15, 16 or 17 it changes no data. From 14 or
>   earlier it runs migration 14's backfill again first: that commits,
>   or fails where a contact note has no relationship row. They stay as
>   shipped, as item 3 says. The alternative is a guard in each that
>   skips a store without the columns.
> - **The tests.** Twenty-three existing tests in nine files met the
>   change. Thirteen ran an earlier migration, or replayed the registry,
>   on a store at the latest version. They now build the store as the
>   build of that migration's time left it, with the registry capped at
>   that version (`tests/unit/python/_migration_test_helpers.py`). Two
>   pinned the number of migrations. The other eight wrote or read a
>   dropped column in their own SQL.
>
> **A revert from here.** Reverting the four PRs' commits brings back
> code that reads two columns a migrated store no longer has, and
> removing migration 21 from the registry does not undo it on a store
> that has run it. A revert needs a new migration, numbered after 21,
> that adds both columns again. Every row then reads the default, 0.5,
> with no note: the old scores and notes come back only from a backup
> taken before the upgrade. The seed skips a row that exists, as the
> second note says, so that migration also has to say whether it sets
> each configured peer's row to its seed.
