"""A memory store marked newer than its build, for the tests of the
refusal at open (ISSUE-0292).

The store is made as a persona that has been in use leaves it, and then
marked ahead by one more row in its version list, which is all a later
build's migration leaves for an older build to see.

That store is made by the code under test, so it already holds whatever
an open adds when it is missing.  ``a_store_nothing_here_made`` is the
other kind: a file this code never opened, on which anything an open
adds before it refuses shows.

A private module sibling to the test files, like
``_migration_test_helpers.py``.
"""

from __future__ import annotations

import logging
import shutil
import sqlite3
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

from agents.memory.commitments import CommitmentStore
from agents.memory.episodic import EpisodicMemory
from agents.memory.facts import FactStore
from agents.memory.migrations import MIGRATIONS
from agents.memory.relationship import RelationshipMemory

__all__ = [
    "AGENT",
    "LATEST",
    "TIERS",
    "TIER_NAMES",
    "a_copy_not_in_wal_mode",
    "a_copy_with_writes_still_waiting",
    "a_store_in_use",
    "a_store_nothing_here_made",
    "database_threads",
    "database_threads_left",
    "everything_in",
    "mark_ahead",
    "names_both_versions",
    "refusal",
    "what_it_holds",
]

AGENT = "ember-owl"
# The last version in this build's list of migrations.
LATEST = MIGRATIONS[-1][0]

# The four tiers that run the migrations when they open.  A persona opens
# the first three; nothing in a deployment opens the commitments tier yet.
TIERS: list[Callable[[str], Any]] = [
    lambda path: EpisodicMemory(agent_id=AGENT, db_path=path),
    lambda path: RelationshipMemory(agent_id=AGENT, db_path=path),
    lambda path: FactStore(AGENT, path),
    lambda path: CommitmentStore(AGENT, path),
]
TIER_NAMES = ["episodic", "relationship", "facts", "commitments"]


def refusal(store_version: int, build_version: int) -> str:
    """The whole text of the refusal, as a pattern for ``pytest.raises``."""
    return (
        rf"^memory store is at schema version {store_version}, newer than this "
        rf"build supports \({build_version}\); downgrade unsupported$"
    )


async def a_store_in_use(path: Path) -> None:
    """A store at the build's last version, as a persona that has been in
    use leaves it: the full-text tables are there, and it holds an
    episode, a note and a relationship."""
    episodic = EpisodicMemory(agent_id=AGENT, db_path=str(path))
    await episodic.initialize()
    db = episodic._ensure_db()
    await db.execute(
        "INSERT INTO episodes (id, agent_id, summary, created_at) "
        "VALUES ('e-1', ?, 'Talked about the release with iron-fox', 1.0)",
        (AGENT,),
    )
    await db.execute(
        "INSERT INTO notes (id, agent_id, topic, content, created_at, updated_at) "
        "VALUES ('n-1', ?, 'release', 'The tag waits for the gate', 1.0, 1.0)",
        (AGENT,),
    )
    await db.execute(
        "INSERT INTO relationships "
        "(participant_id, other_participant_id, interaction_count) "
        "VALUES (?, 'iron-fox', 3)",
        (AGENT,),
    )
    await db.commit()
    await episodic.close()


def mark_ahead(path: Path, version: int) -> None:
    """Record *version* in the store's version list, as a later build's
    migration would, with a connection of the test's own."""
    connection = sqlite3.connect(path)
    try:
        connection.execute(
            "INSERT INTO schema_version VALUES (?, 1.0, ?)",
            (version, "a migration this build does not have"),
        )
        connection.commit()
    finally:
        connection.close()


def a_store_nothing_here_made(path: Path, version: int) -> None:
    """A store that the code under test never opened, at *version*.

    It holds the version list and nothing else, and is made with a
    connection of the test's own, in the mode an agent's store is kept in
    (a write-ahead log) and closed cleanly.  A store that an open made
    already has every table and index an open creates when it is
    missing, so a second open that created one before it refused would
    change nothing there.  On this one it shows.
    """
    connection = sqlite3.connect(path)
    try:
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute(
            "CREATE TABLE schema_version "
            "(version INTEGER PRIMARY KEY, applied_at REAL NOT NULL, description TEXT)"
        )
        connection.execute(
            "INSERT INTO schema_version VALUES (?, 1.0, ?)",
            (version, "a migration this build does not have"),
        )
        connection.commit()
    finally:
        connection.close()


def a_copy_not_in_wal_mode(store: Path, copy: Path) -> None:
    """A copy of *store* as SQLite's ``VACUUM INTO`` writes one: whole,
    and not in the write-ahead-log mode an agent keeps its store in."""
    connection = sqlite3.connect(store)
    try:
        connection.execute("VACUUM INTO ?", (str(copy),))
    finally:
        connection.close()
    check = sqlite3.connect(copy)
    try:
        assert check.execute("PRAGMA journal_mode").fetchone() == ("delete",)
    finally:
        check.close()


def a_copy_with_writes_still_waiting(store: Path, copy: Path, version: int) -> None:
    """A copy of *store* taken while a later build had it open: *version*
    is recorded, and only in the ``-wal`` file beside the copy."""
    connection = sqlite3.connect(store)
    try:
        connection.execute("PRAGMA wal_autocheckpoint=0")
        connection.execute(
            "INSERT INTO schema_version VALUES (?, 1.0, ?)",
            (version, "a migration this build does not have"),
        )
        connection.commit()
        shutil.copy(store, copy)
        shutil.copy(store.with_name(store.name + "-wal"), copy.with_name(copy.name + "-wal"))
    finally:
        connection.close()
    assert _has_pending_writes(copy)


def what_it_holds(path: Path) -> dict[str, Any]:
    """What a store holds, whatever state its file is in: the schema,
    the version list, SQLite's own version number and every row."""
    connection = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        return {
            "schema": connection.execute(
                "SELECT type, name, tbl_name, sql FROM sqlite_master ORDER BY name",
            ).fetchall(),
            "versions": connection.execute(
                "SELECT version, applied_at, description FROM schema_version ORDER BY version",
            ).fetchall(),
            "user_version": connection.execute("PRAGMA user_version").fetchone(),
            "rows": list(connection.iterdump()),
        }
    finally:
        connection.close()


def everything_in(path: Path) -> dict[str, Any]:
    """All there is to compare in a closed store.

    The file's bytes are the strict half: a store that was only read has
    the same bytes afterwards.  The rest says what changed when the bytes
    differ: the schema, the version list and every row.
    """
    assert not _has_pending_writes(path), "the store was not closed cleanly"
    return {"bytes": path.read_bytes(), **what_it_holds(path)}


def _has_pending_writes(path: Path) -> bool:
    """True when writes still wait in the file SQLite keeps beside a store
    that is open, or was not closed (its ``-wal`` file)."""
    wal = path.with_name(path.name + "-wal")
    return wal.exists() and wal.stat().st_size > 0


def database_threads() -> set[threading.Thread]:
    """The threads of the database connections that are open.

    Each connection runs one thread, and in an agent process that thread
    is not a daemon: the process cannot end while one is alive.  The
    tests' shared setup makes them daemons, so that a connection a test
    leaks cannot hang the test run, and a check for threads that are not
    daemons would pass here whatever was left open.  So the threads are
    told by the function they run.  ``TestTheThreadCheck`` shows the
    check sees an open connection.
    """
    return {
        t for t in threading.enumerate() if t.is_alive() and "_connection_worker_thread" in t.name
    }


def database_threads_left(
    since: set[threading.Thread],
    wait: float = 2.0,
) -> set[threading.Thread]:
    """The database threads still alive that were not there at *since*.

    Each new one is given up to *wait* seconds to end.  A connection's
    ``close`` returns when its thread has answered, and the thread ends
    a moment after that, so a look taken at once can catch a thread
    that is on its way out.  CI caught one.  A connection that is still
    open has a thread that waits for work and does not end, so the wait
    hides nothing.
    """
    new = database_threads() - since
    for thread in new:
        thread.join(timeout=wait)
    return {thread for thread in new if thread.is_alive()}


def names_both_versions(record: logging.LogRecord, store: int, build: int) -> bool:
    """True when the logged line carries the refusal, in words.

    An agent's log line does not print the error's text or where it was
    raised.  It prints the error as Python shows an object, its ``repr``
    (ISSUE-0279), so that is what must hold the sentence: an error shown
    as two bare numbers would name the versions to nobody.
    """
    if record.exc_info is None or record.exc_info[1] is None:
        return False
    sentence = (
        f"memory store is at schema version {store}, newer than this "
        f"build supports ({build}); downgrade unsupported"
    )
    return sentence in repr(record.exc_info[1])
