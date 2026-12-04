"""Every place in ``agents/`` that reads across sessions, and what guards it.

A persona's memory is split by session.  Two things lift that split:
the ``sessions="*"`` sentinel
(:data:`agents.memory._session_filter.SESSIONS_ALL`) and the query
helpers that take an already resolved session list, called with none
(:data:`RESOLVED_LIST_HELPERS`), which is how the room-first-ranked
episodic read works.  Since RFC 0049 PR 4 the persona prompt path uses
both, so the F-3 rule is "no *ungated* widening": each such read must be
listed below with the test that holds the rule for it.

The scan reads the syntax tree of every module under ``agents/`` except
``agents/tests/``.  A new cross-session read fails
:class:`TestCrossSessionReadSites` until it is added to
:data:`CROSS_SESSION_READ_SITES` — the moment to name its gate.  A
listed site that no longer reads across sessions fails it too, so the
list cannot go stale.  It sees the sentinel, or a missing list, only
where the call itself spells it: a width worked out elsewhere and passed
in under another name does not show here.  On the prompt path
``tests/integration/test_prompt_path_sessions.py`` checks the width each
tier read actually gets.

A read of a row whose key has no session is not a widening and is not
listed: the relationship row (identity) reads the same from every
session with no session predicate at all (ISSUE-0165), and only its
interaction history takes ``sessions``.  Identity is the one text on that
row, and the RFC 0037 §C write-side rule covers it; the module docstring
of ``agents/persona_runtime/relationship_section.py`` says what another
writer of text on the row has to do first.  :class:`TestIdentityWriteSites`
holds that rule for the identity's writer: each caller of it is listed
with the check it makes.  The file held the same for the trust score and
its note, which had no caller at all, until both were retired with their
writers (ISSUE-0291).
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

# The query helpers that take an already resolved session list, keyed by
# the name of that parameter; ``None`` (or leaving it out) means "no filter".
# The relationship query helpers are left out: they share their names with
# the scoped ``RelationshipMemory`` methods, where leaving it out is the
# §D default.  ``refresh_confidence`` is a write, not a read, but ``None``
# widens it the same way, and an unscoped refresh drops the caller's own
# procedure write.
RESOLVED_LIST_HELPERS: dict[str, str] = {
    "recall_fts5": "sessions",
    "recall_like": "sessions",
    "recall_recency": "sessions",
    "_recall_notes_fts5": "sessions",
    "_recall_notes_like": "sessions",
    "_recall_notes_recency": "sessions",
    "recall_procedures": "session_list",
    "_recall_procedures": "session_list",
    "refresh_confidence": "session_list",
    "_refresh_confidence": "session_list",
    "topic_subjects_for_agent": "session_list",
    "_topic_subjects_for_agent": "session_list",
}

# (module, function) -> the test or policy that keeps its widened read
# out of an ungated prompt.
CROSS_SESSION_READ_SITES: dict[tuple[str, str], str] = {
    ("agents/persona_runtime/memory_context.py",
     "_MemoryContextMixin._inject_memory_context"):
        "the live facts recall, §D-gated before the budget — "
        "test_cross_room_live.py::TestLiveCrossRoomInjection and "
        "tests/integration/test_prompt_path_sessions.py",
    ("agents/memory/episodic_room_ranked.py", "recall_room_ranked"):
        "live: test_cross_room_live.py::TestLiveCrossRoomInjection and "
        "tests/integration/test_prompt_path_sessions.py; "
        "shadow: test_episodes_shadow.py::TestShadowNeverEntersPrompt",
    ("agents/persona_runtime/facts_shadow.py", "_widened_candidates"):
        "log-only — test_facts_shadow.py::TestShadowNeverEntersPrompt",
    ("agents/memory/shared_pool.py", "SharedMemoryPool.read"):
        "cross-session by design (ISSUE-0078 Policy A); no prompt caller",
    ("agents/memory/shared_pool_facade.py", "read_via_facade"):
        "cross-session by design (ISSUE-0078 Policy A); no prompt caller",
    ("agents/memory/shared_pool_facade.py",
     "SharedPoolFacadeMixin.read_from_pool"):
        "cross-session by design (ISSUE-0078 Policy A); no prompt caller — "
        "test_session_recall_default_path.py::"
        "TestFacadeReadFromPoolSessionForwarding",
}

# The sentinel's own definition and resolver are not callers.
_SKIPPED = frozenset({"agents/memory/_session_filter.py"})

# The writer of the one text on the relationship row, a person's identity.
# The row reads across sessions with no §D gate, which is safe only while
# each caller writes it under the RFC 0037 §C write-side rule: only when
# the acting channel is ``internal`` or below (ISSUE-0165).  The alias is
# the ``as _name`` import the tier delegates through.
IDENTITY_WRITERS = frozenset({"upsert_identity", "_upsert_identity"})

# The tier's own wrapper hands the write on and is not a caller.  It is
# exempt as one function, not as a file: any other function in the tier's
# modules that reaches the writer is a caller like the rest.
_IDENTITY_WRITER_WRAPPERS = frozenset({
    ("agents/memory/relationship.py", "RelationshipMemory.upsert_identity"),
})

# Where a reference to the writer is looked for: the runtime, and the eval
# harness, which runs a persona in its own process.  No script starts a
# persona today; ``scripts/`` is scanned so that a caller added there is
# seen.
_IDENTITY_SCAN_TREES = ("agents", "evaluators", "scripts")

# (module, function) -> the check it makes before it writes, and the test
# that holds it.  Adding an entry is the moment to name that check.
#
# The list holds each function that refers to ``upsert_identity`` by one of
# the two names above: a call, a reference handed on to be called elsewhere,
# or an import of the writer under a third name.  The scan does not see a
# name built at run time, such as ``getattr(rel, "upsert_" + "identity")``.
# Two migrations wrote the column with SQL of their own, once each and with
# no check, and are not in it:
#
# * v14 (``_migration_identity_backfill.py``) copied identity out of the
#   ``contact:`` notes a store then held.  Those notes are older than
#   protection levels (v16), and RFC 0037 §C backfills notes of that age to
#   ``internal``: a residual risk the RFC records.
# * v17 (``_migration_split_participant.py``) merged the two rows one
#   person had (ISSUE-0120).  It moved identity already on a row and added
#   none.
IDENTITY_WRITE_SITES: dict[tuple[str, str], str] = {
    ("agents/tools/identity_write_through.py", "maybe_write_through_identity"):
        "writes only when the acting classification is internal or below — "
        "test_identity_write_through.py::TestClassificationBound",
}

def _is_star(node: ast.AST | None) -> bool:
    return isinstance(node, ast.Constant) and node.value == "*"


def _contains_star(node: ast.AST | None) -> bool:
    return node is not None and any(_is_star(n) for n in ast.walk(node))


def _is_none_or_absent(node: ast.expr | None) -> bool:
    return node is None or (isinstance(node, ast.Constant) and node.value is None)


def _callee_name(call: ast.Call) -> str | None:
    if isinstance(call.func, ast.Name):
        return call.func.id
    if isinstance(call.func, ast.Attribute):
        return call.func.attr
    return None


class _SiteFinder(ast.NodeVisitor):
    """Collect the dotted name of each function that reads across sessions."""

    def __init__(self) -> None:
        self.sites: set[str] = set()
        self.writer_sites: set[str] = set()
        self._scope: list[str] = []

    def _hit(self) -> None:
        self.sites.add(".".join(self._scope) or "<module>")

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self._scope.append(node.name)
        self.generic_visit(node)
        self._scope.pop()

    def _visit_function(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        args = node.args
        positional = [*args.posonlyargs, *args.args]
        with_defaults = [
            *zip(positional[len(positional) - len(args.defaults):], args.defaults),
            *zip(args.kwonlyargs, args.kw_defaults),
        ]
        self._scope.append(node.name)
        if any(arg.arg == "sessions" and _is_star(default) for arg, default in with_defaults):
            self._hit()
        self.generic_visit(node)
        self._scope.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._visit_function(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._visit_function(node)

    def _writer_hit(self) -> None:
        self.writer_sites.add(".".join(self._scope) or "<module>")

    def visit_Name(self, node: ast.Name) -> None:
        if node.id == "SESSIONS_ALL":
            self._hit()
        if node.id in IDENTITY_WRITERS:
            self._writer_hit()

    def visit_Attribute(self, node: ast.Attribute) -> None:
        if node.attr == "SESSIONS_ALL":
            self._hit()
        if node.attr in IDENTITY_WRITERS:
            self._writer_hit()
        self.generic_visit(node)

    def _visit_import(self, node: ast.Import | ast.ImportFrom) -> None:
        # The writer imported under a name the scan does not know: every
        # later use of that name is out of its sight, so the import itself
        # is the site.
        for alias in node.names:
            imported = alias.name.rpartition(".")[2]
            bound = alias.asname or imported
            if imported in IDENTITY_WRITERS and bound not in IDENTITY_WRITERS:
                self._writer_hit()

    def visit_Import(self, node: ast.Import) -> None:
        self._visit_import(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        self._visit_import(node)

    def visit_Call(self, node: ast.Call) -> None:
        keywords = {kw.arg: kw.value for kw in node.keywords}
        if _contains_star(keywords.get("sessions")):
            self._hit()
        callee = _callee_name(node)
        param = RESOLVED_LIST_HELPERS.get(callee) if callee else None
        if param is not None and _is_none_or_absent(keywords.get(param)):
            self._hit()
        self.generic_visit(node)

    def visit_Assign(self, node: ast.Assign) -> None:
        names_sessions = any(
            isinstance(target, ast.Name) and target.id == "sessions"
            for target in node.targets
        )
        if names_sessions and any(_is_star(n) for n in ast.walk(node.value)):
            self._hit()
        self.generic_visit(node)


def _sites_in(source: str) -> set[str]:
    finder = _SiteFinder()
    finder.visit(ast.parse(source))
    return finder.sites


def _scan_agents(repo_root: Path) -> set[tuple[str, str]]:
    found: set[tuple[str, str]] = set()
    for path in sorted((repo_root / "agents").rglob("*.py")):
        rel = path.relative_to(repo_root).as_posix()
        if rel.startswith("agents/tests/") or rel in _SKIPPED:
            continue
        found |= {(rel, site) for site in _sites_in(path.read_text(encoding="utf-8"))}
    return found


def _writer_sites_in(source: str) -> set[str]:
    finder = _SiteFinder()
    finder.visit(ast.parse(source))
    return finder.writer_sites


def _scan_identity_writers(repo_root: Path) -> set[tuple[str, str]]:
    found: set[tuple[str, str]] = set()
    for tree in _IDENTITY_SCAN_TREES:
        for path in sorted((repo_root / tree).rglob("*.py")):
            rel = path.relative_to(repo_root).as_posix()
            if rel.startswith("agents/tests/"):
                continue
            found |= {
                (rel, site)
                for site in _writer_sites_in(path.read_text(encoding="utf-8"))
            }
    return found


@pytest.fixture(scope="module")
def found() -> set[tuple[str, str]]:
    # ``tests/unit/python/<this>`` → repo root is three parents up.
    return _scan_agents(Path(__file__).resolve().parents[3])


@pytest.fixture(scope="module")
def found_writers() -> set[tuple[str, str]]:
    return _scan_identity_writers(Path(__file__).resolve().parents[3])


class TestCrossSessionReadSites:
    """The allow-list matches the code, in both directions."""

    def test_no_unlisted_site(self, found: set[tuple[str, str]]) -> None:
        unlisted = sorted(found - CROSS_SESSION_READ_SITES.keys())
        assert not unlisted, (
            f"{unlisted} read across sessions but are not in "
            "CROSS_SESSION_READ_SITES — add each with the test that keeps its "
            "widened read out of an ungated prompt (F-3: no ungated widening)."
        )

    def test_no_stale_entry(self, found: set[tuple[str, str]]) -> None:
        stale = sorted(CROSS_SESSION_READ_SITES.keys() - found)
        assert not stale, f"{stale} no longer read across sessions — remove them."


class TestIdentityWriteSites:
    """Each caller that writes a person's identity is listed with its check.

    Identity is the one text on the relationship row, and the row reads
    across sessions without the RFC 0037 §D gate (ISSUE-0165).  What makes
    that safe is a property of the *writers*, so it is checked here rather
    than left to a docstring.
    """

    def test_no_unlisted_writer(self, found_writers: set[tuple[str, str]]) -> None:
        unlisted = sorted(
            found_writers - IDENTITY_WRITE_SITES.keys() - _IDENTITY_WRITER_WRAPPERS,
        )
        assert not unlisted, (
            f"{unlisted} write a person's identity onto the relationship row. "
            "That row reads across sessions with no §D gate, so add each to "
            "IDENTITY_WRITE_SITES with the RFC 0037 §C write-side check it "
            "makes (write only when the acting channel is 'internal' or "
            "below), or gate the read first — see the module docstring of "
            "agents/persona_runtime/relationship_section.py."
        )

    def test_no_stale_writer_entry(
        self, found_writers: set[tuple[str, str]],
    ) -> None:
        stale = sorted(IDENTITY_WRITE_SITES.keys() - found_writers)
        assert not stale, f"{stale} no longer write identity — remove them."

    def test_no_stale_wrapper_entry(
        self, found_writers: set[tuple[str, str]],
    ) -> None:
        stale = sorted(_IDENTITY_WRITER_WRAPPERS - found_writers)
        assert not stale, f"{stale} no longer hand the write on — remove them."

    def test_the_tiers_own_modules_are_scanned(self, tmp_path: Path) -> None:
        """Only the wrapper is exempt.  Another function in the same file,
        or in the file that defines the writer, is found."""
        wrapper = (
            "class RelationshipMemory:\n"
            "    async def upsert_identity(self, other, fields):\n"
            "        return await _upsert_identity(self._db, other, fields)\n"
            "    async def name_peer(self, other):\n"
            "        return await self.upsert_identity(other, {'name': 'A'})\n"
        )
        definition = (
            "async def upsert_identity(db, other, fields):\n"
            "    pass\n"
            "async def name_peer(db, other):\n"
            "    await upsert_identity(db, other, {'name': 'A'})\n"
        )
        memory = tmp_path / "agents" / "memory"
        memory.mkdir(parents=True)
        (memory / "relationship.py").write_text(wrapper, encoding="utf-8")
        (memory / "relationship_mutations.py").write_text(definition, encoding="utf-8")
        assert _scan_identity_writers(tmp_path) - _IDENTITY_WRITER_WRAPPERS == {
            ("agents/memory/relationship.py", "RelationshipMemory.name_peer"),
            ("agents/memory/relationship_mutations.py", "name_peer"),
        }

    @pytest.mark.parametrize(
        "source",
        [
            "async def f(rel):\n    await rel.upsert_identity('a', {'name': 'A'})\n",
            "async def f(db):\n    await _upsert_identity(db, 'me', 'a', {})\n",
            # A reference handed on without a call, to be called elsewhere.
            "def f(rel):\n    return rel.upsert_identity\n",
            "def f(rel, run):\n    return run(_upsert_identity, rel)\n",
            # The writer imported under a name the scan does not know.
            "def f():\n"
            "    from agents.memory.relationship_mutations import (\n"
            "        upsert_identity as write_it,\n"
            "    )\n"
            "    return write_it\n",
            "def f():\n"
            "    import agents.memory.relationship_mutations as m\n"
            "    return m.upsert_identity\n",
        ],
    )
    def test_flags_a_reference_to_the_writer(self, source: str) -> None:
        assert _writer_sites_in(source) == {"f"}

    @pytest.mark.parametrize(
        "source",
        [
            "async def f(rel):\n    await rel.get_identity('a')\n",
            # The tier's own alias is a name the scan knows.
            "from .relationship_mutations import upsert_identity as _upsert_identity\n",
            "from agents.memory.relationship_mutations import upsert_identity\n",
            # A definition and an export are not references.
            "async def upsert_identity(db):\n    pass\n",
            '__all__ = ["upsert_identity"]\n',
        ],
    )
    def test_ignores_what_does_not_reach_the_writer(self, source: str) -> None:
        assert _writer_sites_in(source) == set()

    def test_the_scan_reads_the_harness_and_the_scripts_too(
        self, tmp_path: Path,
    ) -> None:
        """The eval harness runs a persona, so a caller there writes the
        same row.  No script does today; the tree is scanned so that a
        caller added there is seen."""
        call = "async def f(rel):\n    await rel.upsert_identity('a', {'name': 'A'})\n"
        for name in (
            "agents/tools/x.py", "evaluators/y.py", "scripts/z.py",
            "agents/tests/test_t.py", "docs/w.py",
        ):
            path = tmp_path / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(call, encoding="utf-8")
        assert _scan_identity_writers(tmp_path) == {
            ("agents/tools/x.py", "f"),
            ("evaluators/y.py", "f"),
            ("scripts/z.py", "f"),
        }


class TestSiteFinder:
    """The scanner recognises each shape, so a clean scan means something."""

    @pytest.mark.parametrize(
        "source",
        [
            'def f(store):\n    return store.recall(sessions="*")\n',
            'def f(sessions="*"):\n    pass\n',
            'def f(*, sessions: list[str] | str | None = "*"):\n    pass\n',
            'def f(sessions=None):\n    sessions = "*" if sessions is None else sessions\n',
            "def f(store):\n    return store.recall(sessions=SESSIONS_ALL)\n",
            "def f(store):\n    return store.recall(sessions=sf.SESSIONS_ALL)\n",
            "async def f(db):\n    return await recall_fts5(db, sessions=None)\n",
            "async def f(db):\n    return await recall_recency(db)\n",
            "def f(store, all_rooms):\n"
            '    return store.recall(sessions="*" if all_rooms else None)\n',
            "async def f(db):\n    return await recall_procedures(db, 'a')\n",
            "async def f(db):\n    return await _recall_procedures(db, 'a', session_list=None)\n",
            "async def f(db):\n"
            "    return await _refresh_confidence(db, 'a', 'k', session_list=None)\n",
            "async def f(db):\n    return await _recall_notes_recency(db, sessions=None)\n",
            "async def f(db):\n    return await _topic_subjects_for_agent(db, session_list=None)\n",
        ],
    )
    def test_flags_a_cross_session_read(self, source: str) -> None:
        assert _sites_in(source) == {"f"}

    @pytest.mark.parametrize(
        "source",
        [
            "def f(store):\n    return store.recall(sessions=None)\n",
            "async def f(db, session_list):\n"
            "    return await recall_like(db, sessions=session_list)\n",
            "async def f(db, session_list):\n"
            "    return await recall_procedures(db, 'a', session_list=session_list)\n",
            "from agents.memory._session_filter import SESSIONS_ALL\n",
        ],
    )
    def test_ignores_a_room_scoped_read(self, source: str) -> None:
        assert _sites_in(source) == set()

    def test_names_methods_by_class(self) -> None:
        source = 'class Pool:\n    def read(self, sessions="*"):\n        pass\n'
        assert _sites_in(source) == {"Pool.read"}
