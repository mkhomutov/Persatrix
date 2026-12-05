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
the runtime names both columns in its queries, and the migration runner
refuses no store that is newer than its build.  On a migrated store such
a build does not start when its configuration names a peer (``table
relationships has no column named trust_score``, from the seed).  With no
peer configured it starts and loses its relationship memory: every read
and write of it but the identity read fails on the missing column, which
the runtime logs as a warning before it carries on.

**Why a plain drop and not a rebuild.**  Migrations v4, v11 and v12
rebuilt this table (a new table, a copy, a rename) because each changed
its primary key, which no ``ALTER TABLE`` can do.  Neither column here is
in the key, in an index, a view or a constraint, so SQLite's own ``ALTER
TABLE ... DROP COLUMN`` applies.  It leaves the other columns'
definitions, the row ids and the four indexes as they are, whatever shape
a store's table has, where a rebuild would have to spell the table out
again and would lose anything it did not name.  SQLite reads the whole
schema again after the drop and fails the statement if an index or a view
still names the column, so a store it cannot drop from is left as it was.

**Migrations 14 and 17 cannot be replayed after it.**  Each names the two
columns, as stores of their time had them: 17 in a read it always makes,
14 in the row it writes for a contact note that has no relationship row.
The runner replays a migration only when the version list has lost its
record, and a crash cannot lose the record of 14 or 17 on a store that
has reached 21: only an edit of ``schema_version`` can.  They are left as
shipped.

**The SQLite it needs.**  ``DROP COLUMN`` arrived in SQLite 3.35.0, and
3.35.5 fixed defects in it that could corrupt the file.  The runtime
already needs 3.35 (the agent-state upsert uses ``RETURNING``), so the
migration asks for 3.35.5 and refuses an older library before it changes
anything, rather than fail on a syntax error or risk the file.

Idempotency / partial-restore safety: one ``PRAGMA table_info`` read says
which of the two columns the table still has.  It makes a second run a
no-op, lets a run finish a drop that stopped after one column, and passes
over a store with no ``relationships`` table, for which it returns no
column at all.  Both drops share one transaction, so a failure of the
second undoes the first.
"""

from __future__ import annotations

import sqlite3

import aiosqlite

#: The two columns, in the order they are dropped.  Trusted literals, never
#: user input, so the f-string below is safe (same contract as v7/v11).
_RETIRED_COLUMNS: tuple[str, ...] = ("trust_score", "notes")

#: The first SQLite whose ``DROP COLUMN`` is free of the defects that could
#: corrupt the database file (its 3.35.5 release notes).
_DROP_COLUMN_FLOOR: tuple[int, int, int] = (3, 35, 5)


async def _apply_migration_21(db: aiosqlite.Connection) -> None:
    """ISSUE-0291: drop ``relationships.trust_score`` and
    ``relationships.notes``.

    No other column, row, index or table is touched (see module
    docstring).  Raises ``RuntimeError`` on a SQLite older than 3.35.5 when
    there is a column to drop.  Single tail ``db.commit()``; the
    ``schema_version`` row is written by ``_apply_migrations`` after this
    returns.
    """
    # A partial-restore baseline with no ``relationships`` table reads as a
    # table with no columns here, so it has nothing to drop.
    cursor = await db.execute("PRAGMA table_info(relationships)")
    existing = {row[1] for row in await cursor.fetchall()}
    to_drop = [name for name in _RETIRED_COLUMNS if name in existing]
    if to_drop and sqlite3.sqlite_version_info < _DROP_COLUMN_FLOOR:
        floor = ".".join(str(part) for part in _DROP_COLUMN_FLOOR)
        raise RuntimeError(
            "Memory store migration 21 drops the retired trust score's "
            f"columns, which needs SQLite {floor} or newer; this Python "
            f"runs SQLite {sqlite3.sqlite_version}. The store is unchanged."
        )

    if to_drop and not db.in_transaction:
        # ``ALTER TABLE`` opens no transaction of its own here, so without
        # this each drop would commit by itself.  A run that follows an
        # earlier migration in the same start is already inside one.
        await db.execute("BEGIN IMMEDIATE")
    for name in to_drop:
        await db.execute(f"ALTER TABLE relationships DROP COLUMN {name}")

    await db.commit()
