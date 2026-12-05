"""ISSUE-0291 — the trust score is retired, and the runtime runs without it.

A persona's relationship memory kept a trust score for each peer and a
note on the last change of it.  The score was set once from the agent's
configuration and nothing in a deployment changed it afterwards, so it
was retired (ruling (af) of the sequencing Amendment 2026-12-04).

The runtime went first and the store migration that drops the two columns
goes last.  These tests hold what lets that migration land:

* nothing in the runtime reads or writes ``relationships.trust_score`` or
  ``relationships.notes``, so every relationship call works on a store
  that has neither column;
* the configuration has no ``relationships`` block: the agent schema
  refuses one (``test_validate_persona.py``), no tracked YAML file sets
  one but EXP-001's recorded panel, and one that reaches the runtime
  unchecked seeds nothing;
* the functions that moved, decayed, read and seeded the score are gone,
  with the score's field and the note's field on the summary.
"""

from __future__ import annotations

import ast
import copy
import dataclasses
import importlib.util
import inspect
import logging
import os
import re
import subprocess
from collections.abc import Iterator
from pathlib import Path

import pytest
import yaml

from agents.memory import relationship_mutations, relationship_queries
from agents.memory.relationship import RelationshipMemory
from agents.memory.relationship_types import RelationshipSummary
from agents.memory.store import MemoryStore
from agents.persona import PersonaAgent, create_persona_agent

from ._persona_test_helpers import _PERSONA_CONFIG, _make_client

_REPO_ROOT = Path(__file__).resolve().parents[3]

#: The modules that hold every query on the ``relationships`` table.
#: ``test_no_other_module_queries_the_relationships_table`` holds "every".
_RELATIONSHIP_MODULES = (
    "agents/memory/relationship.py",
    "agents/memory/relationship_queries.py",
    "agents/memory/relationship_mutations.py",
    "agents/memory/relationship_types.py",
)

#: Files git must list for a scan of tracked files to mean anything.
_KNOWN_TRACKED = (
    "agents/memory/relationship_queries.py",
    "evaluators/persona_driver.py",
)

#: The same for a scan of tracked YAML files.  The last is one of EXP-001's
#: materials: the scan leaves out one file beside it, so a listing without
#: that tree would hide every other file there.
_KNOWN_TRACKED_YAML = (
    "config/agents.yaml",
    "blueprints/software-team/blueprint.yaml",
    "templates/personas.yaml",
    "evaluators/experiments/EXP-001/practice.yaml",
)

#: The one tracked YAML file that keeps a retired key: EXP-001's panel, kept
#: as the scored run read it.
_RECORDED_PANEL = "evaluators/experiments/EXP-001/panel.yaml"

#: A string that names the table where a query names one.  A table name
#: handed to a query in a variable is not seen.
_QUERIES_THE_TABLE = re.compile(
    r"\b(?:FROM|INTO|UPDATE|JOIN|TABLE)\s+relationships\b"
    r"|table_info\(\s*relationships\b",
    re.IGNORECASE,
)


def _tracked_python(*trees: str) -> list[str]:
    """The tracked ``.py`` files under ``trees``.

    Tracked, not on disk: a scratch file left in the tree is not the runtime.
    """
    done = subprocess.run(
        ["git", "ls-files", "-z", "--", *trees],
        cwd=_REPO_ROOT, capture_output=True, text=True, check=True,
    )
    return sorted(
        name for name in done.stdout.split("\0")
        if name.endswith(".py") and (_REPO_ROOT / name).is_file()
    )


def _runtime_python() -> list[str]:
    """The tracked modules of the runtime and the eval harness: everything
    under ``agents/`` and ``evaluators/`` but the agents' own tests and the
    migrations, which describe stores of their time.

    A list git returns empty would let every scan of it pass, so two files
    that are always tracked must be in it.
    """
    tracked = _tracked_python("agents", "evaluators")
    missing = [name for name in _KNOWN_TRACKED if name not in tracked]
    if missing:
        raise AssertionError(
            f"git does not list {missing}, so a scan of tracked files would "
            "read nothing and pass",
        )
    return [
        rel for rel in tracked
        if not rel.startswith(("agents/tests/", "agents/memory/_migration"))
    ]


def _code_strings(path: Path) -> list[str]:
    """Every string a module's code holds: its queries and the names it
    passes about.  Docstrings are left out, and comments are not strings."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    docstrings: set[int] = set()
    for node in ast.walk(tree):
        if not isinstance(
            node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef,
        ):
            continue
        first = node.body[0] if node.body else None
        if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
            docstrings.add(id(first.value))
    return [
        node.value for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
        and id(node) not in docstrings
    ]


def _all_tracked_yaml() -> list[str]:
    """Every YAML file git tracks.

    A list git returns empty, or without the experiments' materials, would
    let a scan of it pass, so four files that are always tracked must be in
    it.
    """
    listed = subprocess.run(
        ["git", "ls-files", "-z", "--", "*.yaml", "*.yml"],
        cwd=_REPO_ROOT, check=True, capture_output=True, text=True,
    ).stdout.split("\0")
    missing = [name for name in _KNOWN_TRACKED_YAML if name not in listed]
    if missing:
        raise AssertionError(
            f"git does not list {missing}, so a scan of tracked files would "
            "read nothing and pass",
        )
    return [path for path in listed if path and (_REPO_ROOT / path).is_file()]


def _tracked_yaml() -> list[str]:
    """Every YAML file git tracks, EXP-001's recorded panel apart.

    The panel is kept as the scored run read it (``_RECORDED_PANEL``), so
    the empty block it wrote stays in it.  No other file is left out: the
    rest of EXP-001's materials set no retired key, and a later
    experiment's file that sets one fails the scan.
    """
    return [path for path in _all_tracked_yaml() if path != _RECORDED_PANEL]


def _mappings(node: object) -> Iterator[dict[object, object]]:
    """Every mapping in a parsed YAML document, at any depth."""
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from _mappings(value)
    elif isinstance(node, list):
        for item in node:
            yield from _mappings(item)


def _retired_keys(path: Path) -> list[str]:
    """The retired configuration keys that the YAML file at *path* sets."""
    found = []
    for document in yaml.safe_load_all(path.read_text(encoding="utf-8")):
        for mapping in _mappings(document):
            if "relationships" in mapping:
                found.append("relationships")
            memory = mapping.get("memory")
            if isinstance(memory, dict) and "relationship" in memory:
                found.append("memory.relationship")
    return found


@pytest.fixture
async def memory():
    mem = RelationshipMemory(agent_id="ember-owl", db_path=":memory:")
    await mem.initialize()
    yield mem
    await mem.close()


class TestNothingKeepsTheScore:
    """The functions and fields went with the score."""

    @pytest.mark.parametrize("name", ["get_trust", "update_trust", "apply_decay"])
    def test_relationship_memory_has_no_trust_method(self, name: str) -> None:
        assert not hasattr(RelationshipMemory, name)

    @pytest.mark.parametrize(
        ("module", "name"),
        [
            (relationship_mutations, "update_trust"),
            (relationship_mutations, "seed_trust"),
            (relationship_queries, "get_trust"),
        ],
    )
    def test_the_helper_modules_have_no_trust_function(
        self, module: object, name: str,
    ) -> None:
        assert not hasattr(module, name)
        assert name not in module.__all__  # type: ignore[attr-defined]

    def test_the_decay_module_is_gone(self) -> None:
        assert importlib.util.find_spec("agents.memory.relationship_decay") is None

    def test_the_summary_has_no_score_and_no_note(self) -> None:
        fields = {f.name for f in dataclasses.fields(RelationshipSummary)}
        assert not fields & {"trust_score", "notes"}

    def test_the_store_has_no_inbound_trust_query(self) -> None:
        # The stub stood for RFC 0029's ``bonds_inbound`` projection, which
        # was designed around the score.
        assert not hasattr(MemoryStore, "query_inbound_trust")

    def test_no_runtime_module_names_the_score_column(self) -> None:
        """The migrations describe stores of their time and keep the name;
        everything else under ``agents/`` and ``evaluators/`` has dropped it,
        which is what lets the last PR drop the column."""
        named = [
            rel for rel in _runtime_python()
            if "trust_score" in (_REPO_ROOT / rel).read_text(encoding="utf-8")
        ]
        assert named == []

    def test_a_scan_that_git_gives_no_files_fails(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """With no index git lists nothing, and a scan of nothing would
        pass whatever the tree holds."""
        monkeypatch.setenv("GIT_INDEX_FILE", str(tmp_path / "no-index"))
        with pytest.raises((AssertionError, subprocess.CalledProcessError)):
            _runtime_python()

    def test_no_relationship_module_names_the_note_column(self) -> None:
        """``relationships.notes`` goes in the same migration as the score.

        Every query on the table is in these modules (the next test holds
        that).  None of their strings holds the word: no query, and no
        column list handed to a query.  Their comments and docstrings may,
        since the notes tier is where a person's identity first comes
        from."""
        named = [
            module for module in _RELATIONSHIP_MODULES
            if any(
                re.search(r"\bnotes\b", text)
                for text in _code_strings(_REPO_ROOT / module)
            )
        ]
        assert named == []

    def test_no_other_module_queries_the_relationships_table(self) -> None:
        """The check above reads four modules, so it holds only while every
        query on the table is in them.  A module outside them, the
        migrations apart, whose code names the table in a query fails here:
        move the query into the tier, or add the module to the list so that
        its strings are read for the note column too."""
        querying = {
            rel for rel in _runtime_python()
            if any(
                _QUERIES_THE_TABLE.search(text)
                for text in _code_strings(_REPO_ROOT / rel)
            )
        }
        assert sorted(querying - set(_RELATIONSHIP_MODULES)) == []
        # The pattern does find the tier's own queries, so "none outside"
        # is not the answer of a pattern that matches nothing.
        assert {
            "agents/memory/relationship_queries.py",
            "agents/memory/relationship_mutations.py",
        } <= querying

    @pytest.mark.parametrize(
        "text",
        [
            "SELECT notes FROM relationships",
            "\n    INSERT INTO relationships\n        (participant_id)",
            "UPDATE relationships SET identity = ?",
            " LEFT JOIN relationships r ON r.id = i.id",
            "ALTER TABLE relationships DROP COLUMN notes",
            "PRAGMA table_info(relationships)",
            "select identity from relationships",
        ],
    )
    def test_the_table_pattern_finds_a_query(self, text: str) -> None:
        assert _QUERIES_THE_TABLE.search(text)

    @pytest.mark.parametrize(
        "text",
        [
            "relationships",
            "persona_settings.relationships is {peers!r}, not the empty list",
            "SELECT * FROM relationships_new",
            "SELECT * FROM interactions",
        ],
    )
    def test_the_table_pattern_ignores_what_is_not_a_query_on_it(
        self, text: str,
    ) -> None:
        assert not _QUERIES_THE_TABLE.search(text)

    def test_the_note_column_check_reads_queries_and_not_docstrings(
        self, tmp_path: Path,
    ) -> None:
        module = tmp_path / "m.py"
        module.write_text(
            '"""About the notes tier."""\n'
            "def f(db):\n"
            '    """Reads notes."""\n'
            '    return db.execute(f"SELECT {COLS} FROM relationships")\n'
            'COLS = "identity, notes"\n',
            encoding="utf-8",
        )
        assert sorted(_code_strings(module)) == [
            " FROM relationships", "SELECT ", "identity, notes",
        ]


class TestRunsOnAStoreWithoutTheColumns:
    """Every relationship call works once the two columns are dropped."""

    @pytest.fixture
    async def migrated(self, memory: RelationshipMemory):
        db = memory._ensure_db()
        await db.execute("ALTER TABLE relationships DROP COLUMN trust_score")
        await db.execute("ALTER TABLE relationships DROP COLUMN notes")
        await db.commit()
        return memory

    async def test_an_interaction_is_recorded_and_read_back(
        self, migrated: RelationshipMemory,
    ) -> None:
        await migrated.record_interaction("iron-fox", "conversation", outcome="first")
        await migrated.record_interaction("iron-fox", "conversation", outcome="second")
        summary = await migrated.get_relationship_summary("iron-fox")
        assert summary.interaction_count == 2
        assert {i.outcome for i in summary.recent_interactions} == {"first", "second"}
        assert summary.last_interaction_at is not None

    async def test_identity_is_written_and_read_back(
        self, migrated: RelationshipMemory,
    ) -> None:
        await migrated.upsert_identity("sam", {"name": "Sam"}, other_participant_type="user")
        await migrated.upsert_identity("sam", {"role": "pilot"}, other_participant_type="user")
        identity = await migrated.get_identity("sam", other_participant_type="user")
        assert identity == {"name": "Sam", "role": "pilot"}

    async def test_a_stranger_reads_as_an_empty_summary(
        self, migrated: RelationshipMemory,
    ) -> None:
        summary = await migrated.get_relationship_summary("nobody")
        assert summary.interaction_count == 0
        assert summary.last_interaction_at is None
        assert summary.recent_interactions == []

    async def test_the_list_read_works(self, migrated: RelationshipMemory) -> None:
        await migrated.record_interaction("iron-fox", "conversation")
        await migrated.upsert_identity("sam", {"name": "Sam"}, other_participant_type="user")
        rels = await migrated.get_all_relationships()
        assert [(r.other_participant_id, r.interaction_count) for r in rels] == [
            ("iron-fox", 1), ("sam", 0),
        ]


class TestTheListReadIsOrderedByPeer:
    """The list was ordered by the score.  It is ordered by the peer now:
    its id, then its participant type, which is unique for one agent."""

    async def test_rows_come_back_by_peer_id_then_type(
        self, memory: RelationshipMemory,
    ) -> None:
        for peer, kind in (("zed", "agent"), ("amy", "user"), ("amy", "agent")):
            await memory.record_interaction(
                peer, "conversation", other_participant_type=kind,
            )
        # A score left in an older store's column no longer moves a row up.
        # The column is still there until the last PR of the retirement
        # drops it; this line goes with it.
        db = memory._ensure_db()
        await db.execute(
            "UPDATE relationships SET trust_score = 0.9 "
            "WHERE other_participant_id = 'zed'",
        )
        await db.commit()
        rels = await memory.get_all_relationships()
        assert [(r.other_participant_id, r.other_participant_type) for r in rels] == [
            ("amy", "agent"), ("amy", "user"), ("zed", "agent"),
        ]


class TestTheConfigurationSeedsNothing:
    """The ``relationships`` block is gone from an agent's configuration,
    and one that is set anyway is not read."""

    def test_initialize_takes_no_seed(self) -> None:
        assert list(inspect.signature(RelationshipMemory.initialize).parameters) == ["self"]

    def test_the_persona_has_no_relationships_property(self) -> None:
        assert not hasattr(PersonaAgent, "relationships")

    async def test_a_configured_peer_gets_no_row_at_start(self) -> None:
        """Nothing checks the agent schema when an agent starts, so a file
        the schema refuses can still reach the runtime."""
        config = copy.deepcopy(_PERSONA_CONFIG)
        config["relationships"] = [
            {"agent_id": "iron-fox", "type": "reports_to_me", "trust_level": 0.9},
        ]
        agent = create_persona_agent(
            agent_id="ember-owl", config=config, llm_client=_make_client(),
        )
        await agent.initialize_memory()
        try:
            assert await agent.memory.relationship.get_all_relationships(sessions="*") == []
        finally:
            await agent.close_memory()

    async def test_start_up_says_nothing_of_a_block_that_reaches_it(
        self, caplog: pytest.LogCaptureFixture,
    ) -> None:
        """The warning that the block is not read went with the block.

        It was there while the agent schema still took the block.  The
        schema refuses it now, so ``make validate`` is what tells an
        operator, and the runtime treats the key as it treats any key it
        does not know.
        """
        config = copy.deepcopy(_PERSONA_CONFIG)
        config["relationships"] = [
            {"agent_id": "iron-fox", "type": "reports_to_me", "trust_level": 0.9},
        ]
        agent = create_persona_agent(
            agent_id="ember-owl", config=config, llm_client=_make_client(),
        )
        with caplog.at_level(logging.WARNING):
            await agent.initialize_memory()
        try:
            # However the block is spelled.  Below a warning the store's
            # migrations and the SQL driver log lines that name the table.
            assert [
                record.getMessage() for record in caplog.records
                if record.levelno >= logging.WARNING
                and "relationships" in record.getMessage()
            ] == []
        finally:
            await agent.close_memory()

    def test_no_tracked_yaml_file_sets_the_retired_keys(self) -> None:
        """Every tracked YAML file but EXP-001's recorded panel: the shipped
        configuration, the demos, the blueprints, the templates, the
        fixtures and the experiments' other materials among them.
        ``make validate`` reads the first two."""
        setters = {
            path: keys for path in _tracked_yaml()
            if (keys := _retired_keys(_REPO_ROOT / path))
        }
        assert setters == {}

    def test_a_yaml_scan_that_git_gives_no_files_fails(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """With no index git lists nothing, and a scan of nothing would
        pass whatever the tree holds."""
        monkeypatch.setenv("GIT_INDEX_FILE", str(tmp_path / "no-index"))
        with pytest.raises((AssertionError, subprocess.CalledProcessError)):
            _tracked_yaml()

    def test_a_yaml_scan_without_the_experiments_materials_fails(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """A listing that holds the configuration and the panel, and none of
        the experiments' other materials, would let one of them set a key
        unseen.  The index built here is that listing."""
        elsewhere = [
            name for name in _KNOWN_TRACKED_YAML
            if not name.startswith("evaluators/experiments/")
        ]
        entries = subprocess.run(
            ["git", "ls-files", "-s", "-z", "--", *elsewhere, _RECORDED_PANEL],
            cwd=_REPO_ROOT, check=True, capture_output=True, text=True,
        ).stdout
        assert entries.count("\0") == len(elsewhere) + 1
        narrowed = tmp_path / "narrowed-index"
        subprocess.run(
            ["git", "update-index", "-z", "--index-info"],
            cwd=_REPO_ROOT, check=True, input=entries, text=True,
            env={**os.environ, "GIT_INDEX_FILE": str(narrowed)},
        )
        monkeypatch.setenv("GIT_INDEX_FILE", str(narrowed))
        with pytest.raises(AssertionError, match="git does not list"):
            _all_tracked_yaml()

    def test_the_scan_leaves_out_the_recorded_panel_and_nothing_else(self) -> None:
        """One file may keep the key.  The scan drops nothing else from
        git's list, so the rest of EXP-001's materials and a later
        experiment's are read.  That the list itself holds them is the
        test above."""
        left_out = set(_all_tracked_yaml()) - set(_tracked_yaml())
        assert left_out == {_RECORDED_PANEL}

    def test_the_scan_finds_each_retired_key(self, tmp_path: Path) -> None:
        sample = tmp_path / "agents.yaml"
        sample.write_text(
            "agents:\n"
            "  - id: ember-owl\n"
            "    memory: {relationship: {decay_rate: 0.01}}\n"
            "    relationships: []\n"
            "---\n"
            "persona_settings: {relationships: []}\n",
            encoding="utf-8",
        )
        assert _retired_keys(sample) == [
            "relationships", "memory.relationship", "relationships",
        ]

    def test_the_recorded_panel_keeps_its_line(self) -> None:
        """EXP-001's panel is recorded material, which is why the scan
        leaves that one file out: its block, and the empty list in it, are
        as the run read them."""
        panel = _REPO_ROOT / _RECORDED_PANEL
        assert _retired_keys(panel) == ["relationships"]
        recorded = yaml.safe_load(panel.read_text(encoding="utf-8"))
        assert recorded["persona_settings"]["relationships"] == []
