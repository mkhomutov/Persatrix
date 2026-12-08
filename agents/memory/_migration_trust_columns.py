"""ISSUE-0291 migration v21 — the retired trust score's two columns leave
``relationships``.

A persona's relationship memory kept a trust score for each peer
(``trust_score``) and a note on the last change of it (``notes``).  The
score was set once from the agent's configuration and nothing in a
deployment changed it, so it was retired: the runtime stopped reading and
writing both columns first, and this migration drops them.  It is the
retirement's last step, and the one store migration that ruling (af) of
the sequencing Amendment 2026-12-04 names.  It moves no other data.

**It cannot be undone.**  The scores and the notes are deleted, and no
migration brings them back.  An agent build from before the score left
the runtime names both columns in its queries, and its migration runner
refuses no store that is newer than its build: that refusal came after
this migration (ISSUE-0292).  On a migrated store such
a build cannot open the memory of a persona whose configuration names a
peer: the seed raises ``table relationships has no column named
trust_score``.  The last build before the retirement then stops the
process; v0.3.16 keeps the process up and leaves that persona out, so it
takes no events.  With no peer configured the persona starts and loses
its relationship memory: every read and write of it but the identity
read fails on the missing column, which the runtime logs as a warning
before it carries on.

**Why a plain drop and not a rebuild.**  Migrations v4, v11 and v12
rebuilt this table (a new table, a copy, a rename) because each changed
its primary key, which no ``ALTER TABLE`` can do.  Neither column here is
in the key, in an index, a view, a trigger or a constraint, so SQLite's
own ``ALTER TABLE ... DROP COLUMN`` applies.  It leaves the other
columns' definitions, the row ids and the four indexes as they are,
whatever shape a store's table has, where a rebuild would have to spell
the table out again and would lose anything it did not name.  SQLite
reads the whole schema again after the drop and fails the statement if an
index still names the column, or if a view or a trigger anywhere in the
store reads it, so a store it cannot drop from keeps both columns.  A
trigger that only writes the column does not stop the drop, and fails
when it next fires.

**Migrations 14 and 17 cannot be replayed after it.**  Each names the two
columns, as stores of their time had them: 17 in a read it always makes,
14 in the row it writes for a contact note that has no relationship row.
The runner starts again from the highest version on record, so it
replays 14 or 17 only on a store whose version list has lost every record
from that version up.  A crash cannot do that to a store that has reached
21: only an edit of ``schema_version`` can.  Such a start fails on the
missing column, at every attempt.  From 15, 16 or 17 it changes no data.
From 14 or earlier it first runs migration 14's backfill again, which
merges each contact note onto its person's relationship row and commits,
and it records the versions up to 15 again before 17 fails; where a
contact note has no such row, 14 itself fails and nothing is written.
The two migrations are left as shipped.

**The SQLite it needs.**  ``DROP COLUMN`` arrived in SQLite 3.35.0, and
3.35.5 fixed defects in it that could corrupt the file.  The runtime
already needs 3.35 (the agent-state upsert uses ``RETURNING``), so the
migration asks for 3.35.5 and refuses an older library before it drops
anything, rather than fail on a syntax error or risk the file.  What an
earlier migration of the same start did stays: a v0.3.16 store, which is
at version 19, has gained migration 20's table by then.

Idempotency / partial-restore safety: one ``PRAGMA table_info`` read says
which of the two columns the table still has.  It makes a second run a
no-op, lets a run finish a drop that stopped after one column, and passes
over a store with no ``relationships`` table, for which it returns no
column at all.  Both drops share one transaction, so a failure of the
second undoes the first.  The read is made again once that transaction
holds the write lock, so a second agent process that starts on the same
store file in the same moment drops only what the first has left, which
is nothing.  One of the two runs of the migrations still fails, as it
does for any migration: the runner records each version once, and the
slower run fails on that record (``UNIQUE constraint failed:
schema_version.version``).  What its process does then depends on whose
connection lost.  With the shipped configuration it is the shared
pool's: the process logs ``Failed to initialise shared pool``, drops the
pool and runs on without it until it is restarted.  Where the persona's
own connection loses, its memory does not open and the process stops.
The store is whole either way.
"""

from __future__ import annotations

import sqlite3

import aiosqlite

#: The two columns, in the order they are dropped.  Trusted literals, never
#: user input, so the f-string below is safe (same contract as v7/v11).
_RETIRED_COLUMNS: tuple[str, ...] = ("trust_score", "notes")

#: SQLite 3.35.5 fixed defects in the new ``DROP COLUMN`` that could
#: corrupt the database file (its release notes), so no older one is
#: trusted with the drop.
_DROP_COLUMN_FLOOR: tuple[int, int, int] = (3, 35, 5)


async def _apply_migration_21(db: aiosqlite.Connection) -> None:
    """ISSUE-0291: drop ``relationships.trust_score`` and
    ``relationships.notes``.

    No other column, row, index or table is touched (see module
    docstring).  Raises ``RuntimeError`` on a SQLite older than 3.35.5 when
    there is a column to drop, before it drops one.  Single tail
    ``db.commit()``; the
    ``schema_version`` row is written by ``_apply_migrations`` after this
    returns.
    """
    to_drop = await _columns_left(db)
    if to_drop and sqlite3.sqlite_version_info < _DROP_COLUMN_FLOOR:
        floor = ".".join(str(part) for part in _DROP_COLUMN_FLOOR)
        raise RuntimeError(
            "Memory store migration 21 drops the retired trust score's "
            f"columns, which needs SQLite {floor} or newer; this Python "
            f"runs SQLite {sqlite3.sqlite_version}. No column was dropped."
        )

    if to_drop and not db.in_transaction:
        # ``ALTER TABLE`` opens no transaction of its own here, so without
        # this each drop would commit by itself.  A run that follows an
        # earlier migration in the same start is already inside one, and
        # holds the write lock through the version row the runner wrote.
        await db.execute("BEGIN IMMEDIATE")
        # Another agent process that shares the store file may have
        # dropped the columns while this one waited for the lock, so the
        # list read before the wait is read again under it.
        to_drop = await _columns_left(db)
    for name in to_drop:
        await db.execute(f"ALTER TABLE relationships DROP COLUMN {name}")

    await db.commit()


async def _columns_left(db: aiosqlite.Connection) -> list[str]:
    """Which of the two columns ``relationships`` still has.

    A partial-restore baseline with no ``relationships`` table reads as a
    table with no columns, so it has nothing to drop.
    """
    cursor = await db.execute("PRAGMA table_info(relationships)")
    existing = {row[1] for row in await cursor.fetchall()}
    return [name for name in _RETIRED_COLUMNS if name in existing]
