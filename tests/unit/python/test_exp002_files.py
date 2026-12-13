"""EXP-002 checker — how a workspace file is read, and when it cannot be.

A workspace file is plain Markdown: headings, and under a heading either
text or one table. Each file starts as a template that holds the headings
and the column names and nothing else. A file "cannot be read" when a
heading or a column of its template is gone or doubled, or a table row has
the wrong number of cells. That is a fault of form, which the format report
tells an arm about. Whether the content is right is a hidden check's
business, never this module's.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from evaluators.exp002.files import (
    Document,
    Section,
    TemplateError,
    Workspace,
    is_blank,
    label,
    parse_document,
    read_template,
    read_workspace,
    same_label,
    workspace_of,
)

PLAN_TEMPLATE = """\
# Plan

## Tasks

| Task | Owner | Start week | End week | Status |
|---|---|---|---|---|

## Notes
"""

PLAN = """\
# Plan

## Tasks

| Task | Owner | Start week | End week | Status |
|---|---|---|---|---|
| Sign the lease | Lead | 1 | 2 | done |
| Order the ovens | Treasurer | 2 | 4 | open |

## Notes

The ovens need a three-phase supply.
"""

TEMPLATES = {"plan.md": PLAN_TEMPLATE}


def _fault(text: str | bytes) -> str:
    """Why this text, written to plan.md, cannot be read."""
    fault = workspace_of({"plan.md": text}, TEMPLATES).files["plan.md"].fault
    assert fault is not None, "the file was read"
    return fault


def _readable(text: str | bytes) -> bool:
    return workspace_of({"plan.md": text}, TEMPLATES).files["plan.md"].fault is None


# ── Parsing ────────────────────────────────────────────────────────────


def test_a_section_is_found_by_its_heading_whatever_its_case_or_level() -> None:
    doc = parse_document("### **tasks**\n\nSome text.\n")
    section = doc.section("Tasks")
    assert section is not None
    assert section.prose.strip() == "Some text."


def test_a_missing_or_doubled_heading_finds_no_section() -> None:
    doc = parse_document("## Tasks\n\none\n\n## Tasks\n\ntwo\n")
    assert doc.section("Tasks") is None
    assert doc.section("Budget") is None
    assert doc.count("Tasks") == 2


def test_a_table_gives_its_columns_and_rows() -> None:
    section = parse_document(PLAN).section("Tasks")
    assert section is not None
    (table,) = section.tables
    assert table.columns == ("Task", "Owner", "Start week", "End week", "Status")
    assert table.rows == (
        ("Sign the lease", "Lead", "1", "2", "done"),
        ("Order the ovens", "Treasurer", "2", "4", "open"),
    )
    assert table.fault is None


def test_a_column_is_found_by_name_whatever_its_case() -> None:
    section = parse_document(PLAN).section("Tasks")
    assert section is not None
    assert section.tables[0].column("start WEEK") == 2
    assert section.tables[0].column("Budget") is None


@pytest.mark.parametrize("separator", ["|---|---|", "| :--- | ---: |", "|:-:|:-:|", "| - | - |"])
def test_the_line_of_dashes_under_the_header_is_not_a_row(separator: str) -> None:
    table = parse_document(f"## T\n\n| A | B |\n{separator}\n| 1 | 2 |\n").section("T")
    assert table is not None
    assert table.tables[0].rows == (("1", "2"),)


def test_a_row_may_leave_off_its_last_bar_and_keep_an_escaped_one() -> None:
    section = parse_document("## T\n\n| A | B |\n|---|---|\n| left \\| right | 2\n").section("T")
    assert section is not None
    assert section.tables[0].rows == (("left | right", "2"),)
    assert section.tables[0].fault is None


def test_an_empty_cell_is_kept_as_an_empty_cell() -> None:
    section = parse_document("## T\n\n| A | B | C |\n|---|---|---|\n| 1 |  | 3 |\n").section("T")
    assert section is not None
    assert section.tables[0].rows == (("1", "", "3"),)


def test_a_row_with_the_wrong_number_of_cells_is_a_fault() -> None:
    section = parse_document("## T\n\n| A | B |\n|---|---|\n| 1 | 2 | 3 |\n").section("T")
    assert section is not None
    assert section.tables[0].fault == "row 1 has 3 cells and the header has 2"


def test_a_blank_line_ends_a_table() -> None:
    section = parse_document("## T\n\n| A |\n|---|\n| 1 |\n\n| 2 |\n").section("T")
    assert section is not None
    assert len(section.tables) == 2


def test_text_beside_a_table_is_kept_apart_from_it() -> None:
    section = parse_document("## T\n\nSee below.\n\n| A |\n|---|\n| 1 |\n\nDone.\n").section("T")
    assert section is not None
    assert section.prose.split() == ["See", "below.", "Done."]


def test_what_was_written_leaves_out_the_templates_headings_and_column_names() -> None:
    doc = _document(PLAN)
    assert "Sign the lease" in doc.written
    assert "three-phase" in doc.written
    assert "Owner" not in doc.written
    assert "Notes" not in doc.written


def test_with_no_template_every_heading_is_written() -> None:
    assert "Notes" in parse_document(PLAN).written


def test_text_before_the_first_heading_is_part_of_the_file() -> None:
    doc = parse_document("Draft only.\n\n## Tasks\n")
    assert "Draft only." in doc.written
    assert not is_blank(doc)


# ── Headings an arm adds ───────────────────────────────────────────────


def _document(text: str) -> Document:
    document = workspace_of({"plan.md": text}, TEMPLATES).document("plan.md")
    assert document is not None, "the file was read"
    return document


def test_text_under_a_heading_an_arm_added_belongs_to_the_section_above() -> None:
    notes = _document(PLAN.replace("The ovens", "### Ovens\n\nThe ovens")).section("Notes")
    assert notes is not None
    assert "three-phase" in notes.prose


def test_a_table_under_a_heading_an_arm_added_belongs_to_the_section_above() -> None:
    text = PLAN.replace("## Tasks\n\n", "## Tasks\n\n### This month\n\n")
    tasks = _document(text).section("Tasks")
    assert tasks is not None
    assert len(tasks.tables) == 1


def test_the_words_of_a_heading_an_arm_added_are_written() -> None:
    document = _document(PLAN.replace("The ovens", "### Ovens first\n\nThe ovens"))
    notes = document.section("Notes")
    assert notes is not None
    assert "Ovens first" in notes.prose
    assert "Ovens first" in document.written


def test_a_section_ends_at_a_heading_that_is_not_deeper() -> None:
    text = PLAN.replace("## Notes", "### Risks\n\nDamp.\n\n## Notes")
    tasks = _document(text).section("Tasks")
    assert tasks is not None
    assert "Damp." in tasks.prose
    assert "three-phase" not in tasks.prose


def test_a_section_ends_at_any_heading_of_the_template() -> None:
    # Written one level deeper, "Notes" is still a section of its own, and
    # the title "Plan" takes in none of the sections under it.
    document = _document(PLAN.replace("## Notes", "### Notes"))
    tasks, title = document.section("Tasks"), document.section("Plan")
    assert tasks is not None and title is not None
    assert "three-phase" not in tasks.prose
    assert title.tables == ()
    assert not title.prose.strip()


def test_a_heading_line_with_no_words_is_text() -> None:
    doc = parse_document("## Tasks\n\n#\n\n## \n")
    assert [s.heading for s in doc.sections] == ["Tasks"]


# ── Blank files and templates ──────────────────────────────────────────


def test_a_template_is_blank() -> None:
    assert is_blank(parse_document(PLAN_TEMPLATE))


def test_a_template_with_its_dashes_redrawn_is_still_blank() -> None:
    redrawn = PLAN_TEMPLATE.replace("|---|---|---|---|---|", "| :--- | --- | --- | --- | --- |")
    assert is_blank(parse_document(redrawn))


def test_a_row_or_a_line_of_text_makes_a_file_not_blank() -> None:
    assert not is_blank(parse_document(PLAN))
    assert not is_blank(parse_document(PLAN_TEMPLATE + "\nStill to do.\n"))


def test_read_template_accepts_headings_and_column_names() -> None:
    doc = read_template("plan.md", PLAN_TEMPLATE)
    assert [s.heading for s in doc.sections] == ["Plan", "Tasks", "Notes"]


@pytest.mark.parametrize(
    ("text", "why"),
    [
        (PLAN, "holds more than headings and column names"),
        (PLAN_TEMPLATE + "\nWrite your notes here.\n", "holds more than headings"),
        (PLAN_TEMPLATE + "\nTBD\n", "holds more than headings"),
        ("Just text.\n", "has no heading"),
        ("", "has no heading"),
        ("## Tasks\n\n## Tasks\n", "has the heading 'Tasks' twice"),
        ("## T\n\n| A | A |\n|---|---|\n", "has the column 'A' twice"),
        ("## T\n\n| A | |\n|---|---|\n", "has a column with no name"),
        ("## T\n\n| A |\n|---|\n\n| B |\n|---|\n", "has 2 tables under 'T'"),
        ("| A |\n|---|\n\n## T\n", "has a table before its first heading"),
    ],
)
def test_read_template_refuses_anything_else(text: str, why: str) -> None:
    with pytest.raises(TemplateError, match=why):
        read_template("plan.md", text)


# ── When a file cannot be read ─────────────────────────────────────────


def test_a_filled_in_file_can_be_read() -> None:
    workspace = workspace_of({"plan.md": PLAN}, TEMPLATES)
    assert workspace.unreadable == ()
    assert workspace.missing == ()
    document = workspace.document("plan.md")
    assert document is not None
    assert document.section("Tasks") is not None


def test_the_untouched_template_can_be_read() -> None:
    assert _readable(PLAN_TEMPLATE)


@pytest.mark.parametrize(
    "text",
    [
        PLAN.replace("# Plan\n\n", ""),  # a heading no check needs is still the template's
        PLAN.replace("## Tasks", "## Task list"),
        PLAN.replace("## Notes", "## Tasks"),
    ],
)
def test_a_template_heading_gone_or_doubled_cannot_be_read(text: str) -> None:
    assert "heading" in _fault(text)


def test_a_fault_names_what_is_wrong() -> None:
    assert _fault(PLAN.replace("## Notes", "## Remarks")) == "the heading 'Notes' is missing"
    assert _fault(PLAN.replace("## Notes", "## Tasks")) == "the heading 'Tasks' appears 2 times"
    assert (
        _fault(PLAN.replace("| Owner |", "| Who |"))
        == "the table under 'Tasks' has no column 'Owner'"
    )
    assert _fault(PLAN.replace("| Lead | 1 |", "| Lead | 1 | 1 |")) == (
        "the table under 'Tasks': row 1 has 6 cells and the header has 5"
    )


def test_a_table_gone_or_split_in_two_cannot_be_read() -> None:
    no_table = "# Plan\n\n## Tasks\n\nSign the lease in week 1.\n\n## Notes\n"
    assert _fault(no_table) == "there is no table under 'Tasks'"
    split = PLAN.replace("| Order the ovens", "\n| Order the ovens")
    assert _fault(split) == "there are 2 tables under 'Tasks'"


def test_a_column_named_twice_cannot_be_read() -> None:
    doubled = PLAN.replace("| Status |", "| Owner |")
    assert "'Owner' twice" in _fault(doubled)


def test_bytes_that_are_not_text_cannot_be_read() -> None:
    assert _fault(b"\xff\xfe\x00plan") == "it is not UTF-8 text"


@pytest.mark.parametrize(
    "text",
    [
        PLAN.replace("| Status |", "| Status | Risk |")
        .replace("|---|---|---|---|---|", "|---|---|---|---|---|---|")
        .replace("| done |", "| done | low |")
        .replace("| open |", "| open | high |"),  # one more column
        PLAN + "\n## Risks\n\nNone yet.\n",  # one more section
        PLAN.replace("## Tasks", "#### tasks"),  # another level and case
        PLAN.replace("\n", "\r\n"),  # Windows line ends
        "\ufeff" + PLAN,  # a byte-order mark
    ],
)
def test_what_changes_no_heading_or_column_can_still_be_read(text: str) -> None:
    assert _readable(text)


def test_columns_in_another_order_can_be_read() -> None:
    swapped = (
        "# Plan\n\n## Tasks\n\n| Owner | Task | Status | End week | Start week |\n"
        "|---|---|---|---|---|\n| Lead | Sign the lease | done | 2 | 1 |\n\n## Notes\n"
    )
    assert _readable(swapped)


def test_a_template_with_no_file_is_missing() -> None:
    workspace = workspace_of({}, TEMPLATES)
    assert workspace.missing == ("plan.md",)
    assert workspace.document("plan.md") is None
    assert workspace.problem("plan.md") == "plan.md is missing"


def test_an_unreadable_file_gives_no_document_and_says_why() -> None:
    workspace = workspace_of({"plan.md": "## Notes\n"}, TEMPLATES)
    assert workspace.unreadable == ("plan.md",)
    assert workspace.document("plan.md") is None
    assert workspace.problem("plan.md") == "plan.md cannot be read: the heading 'Plan' is missing"


def test_a_file_with_no_template_is_read_as_plain_text() -> None:
    workspace = workspace_of(
        {"scratch.md": "| a | b | c |\n| 1 |\n", "blob.bin": b"\xff\x00"}, TEMPLATES
    )
    assert workspace.files["scratch.md"].fault is None
    assert workspace.unreadable == ("blob.bin",)
    assert workspace.missing == ("plan.md",)


# ── Reading a folder ───────────────────────────────────────────────────


def test_read_workspace_reads_every_file_under_the_folder(tmp_path: Path) -> None:
    (tmp_path / "plan.md").write_text(PLAN, encoding="utf-8")
    (tmp_path / "notes").mkdir()
    (tmp_path / "notes" / "todo.md").write_text("Call the council.\n", encoding="utf-8")
    workspace = read_workspace(tmp_path, TEMPLATES)
    assert list(workspace.files) == ["notes/todo.md", "plan.md"]
    assert workspace.unreadable == ()


def test_read_workspace_gives_the_same_workspace_as_the_texts_do(tmp_path: Path) -> None:
    (tmp_path / "plan.md").write_bytes(PLAN.encode())
    assert read_workspace(tmp_path, TEMPLATES) == workspace_of({"plan.md": PLAN}, TEMPLATES)


def test_read_workspace_does_not_follow_a_link_out_of_the_folder(tmp_path: Path) -> None:
    outside = tmp_path / "outside.md"
    outside.write_text(PLAN, encoding="utf-8")
    folder = tmp_path / "workspace"
    folder.mkdir()
    (folder / "plan.md").symlink_to(outside)
    workspace = read_workspace(folder, TEMPLATES)
    assert workspace.problem("plan.md") == "plan.md cannot be read: it is not an ordinary file"


def test_read_workspace_refuses_a_folder_that_is_not_there(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        read_workspace(tmp_path / "nowhere", TEMPLATES)


def test_read_workspace_refuses_a_bad_template(tmp_path: Path) -> None:
    with pytest.raises(TemplateError, match="plan.md"):
        read_workspace(tmp_path, {"plan.md": PLAN})


# ── From the review: forms an agent writes that are still read ─────────


@pytest.mark.parametrize(
    "heading",
    [
        "## 1. Tasks",
        "## 2) Tasks",
        "### 2.1 Tasks",
        "## Tasks (as of week 4)",
        "## Tasks [draft]",
        "## Tasks ##",
    ],
)
def test_a_numbered_or_annotated_heading_is_still_the_template_heading(heading: str) -> None:
    assert _readable(PLAN.replace("## Tasks", heading))


def test_a_note_in_brackets_after_a_column_name_changes_nothing() -> None:
    templates = {"budget.md": "## Costs\n\n| Item | Amount ($) |\n|---|---|\n"}
    text = "## Costs\n\n| Item | Amount (USD) |\n|---|---|\n| Ovens | 12 000 |\n"
    workspace = workspace_of({"budget.md": text}, templates)
    assert workspace.unreadable == ()
    costs = _section_of(workspace, "budget.md", "Costs")
    assert costs.tables[0].column("Amount") == 1


def test_two_columns_that_differ_only_by_a_note_are_named_twice() -> None:
    doubled = PLAN.replace("| Status |", "| Owner (backup) |")
    assert "'Owner' twice" in _fault(doubled)


def test_a_table_without_outer_bars_is_read() -> None:
    bare = PLAN.replace(
        "| Task | Owner | Start week | End week | Status |",
        "Task | Owner | Start week | End week | Status",
    )
    bare = bare.replace("|---|---|---|---|---|", "---|---|---|---|---")
    bare = bare.replace(
        "| Sign the lease | Lead | 1 | 2 | done |", "Sign the lease | Lead | 1 | 2 | done"
    )
    assert _readable(bare)
    tasks = _document(bare).section("Tasks")
    assert tasks is not None
    assert tasks.tables[0].rows[0] == ("Sign the lease", "Lead", "1", "2", "done")


def test_a_line_with_a_bar_and_no_line_of_dashes_under_it_is_text() -> None:
    section = parse_document("## T\n\nCosts | see the budget\n").section("T")
    assert section is not None
    assert section.tables == ()


def test_a_fenced_block_is_text_whatever_it_holds() -> None:
    fenced = PLAN.replace("The ovens", "```\n## Tasks\n| a | b |\n```\n\nThe ovens")
    assert _readable(fenced)
    notes = _document(fenced).section("Notes")
    assert notes is not None
    assert notes.tables == ()
    assert "| a | b |" in notes.prose


def test_a_long_line_of_spaces_is_read_quickly() -> None:
    # A heading pattern that backtracks takes minutes over this line.
    doc = parse_document("# x" + " " * 60_000 + "y\n")
    assert len(doc.sections) == 1


# ── From the review: what must not pass for a row ─────────────────────


def test_the_header_row_written_again_cannot_be_read() -> None:
    twice = PLAN_TEMPLATE.replace(
        "|---|---|---|---|---|\n",
        "|---|---|---|---|---|\n"
        "| Task | Owner | Start week | End week | Status |\n|---|---|---|---|---|\n",
    )
    assert _fault(twice) == "the table under 'Tasks': its header row is written again as row 1"


@pytest.mark.parametrize("cell", ["TBD", "tbc", "N/A", "\u2014", "?"])
def test_a_row_of_placeholders_is_not_a_row(cell: str) -> None:
    row = "| " + " | ".join([cell] * 5) + " |\n"
    document = _document(
        PLAN_TEMPLATE.replace("|---|---|---|---|---|\n", "|---|---|---|---|---|\n" + row)
    )
    assert is_blank(document)
    tasks = document.section("Tasks")
    assert tasks is not None
    assert tasks.tables[0].rows == ()


def test_text_that_is_only_a_placeholder_is_blank() -> None:
    assert is_blank(_document(PLAN_TEMPLATE + "\nTBD\n"))


# ── From the review: files and folders that cannot be opened ───────────

_ROOT = hasattr(os, "geteuid") and os.geteuid() == 0


@pytest.mark.skipif(_ROOT, reason="a superuser can open any file")
def test_a_file_that_cannot_be_opened_is_unreadable_and_the_rest_is_read(tmp_path: Path) -> None:
    (tmp_path / "plan.md").write_text(PLAN, encoding="utf-8")
    locked = tmp_path / "locked.md"
    locked.write_text("secret", encoding="utf-8")
    locked.chmod(0)
    try:
        workspace = read_workspace(tmp_path, TEMPLATES)
    finally:
        locked.chmod(0o600)
    assert workspace.problem("locked.md") == "locked.md cannot be read: it cannot be opened"
    assert workspace.problem("plan.md") is None


@pytest.mark.skipif(_ROOT, reason="a superuser can open any folder")
def test_a_folder_that_cannot_be_opened_is_listed_as_unreadable(tmp_path: Path) -> None:
    (tmp_path / "plan.md").write_text(PLAN, encoding="utf-8")
    shut = tmp_path / "drafts"
    shut.mkdir()
    (shut / "draft.md").write_text("draft", encoding="utf-8")
    shut.chmod(0)
    try:
        workspace = read_workspace(tmp_path, TEMPLATES)
    finally:
        shut.chmod(0o700)
    assert (
        workspace.problem("drafts") == "drafts cannot be read: it is a folder that cannot be opened"
    )
    assert workspace.unreadable == ("drafts",)


def test_a_link_to_a_folder_is_listed_and_not_followed(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "plan.md").write_text(PLAN, encoding="utf-8")
    folder = tmp_path / "workspace"
    folder.mkdir()
    (folder / "linked").symlink_to(outside, target_is_directory=True)
    workspace = read_workspace(folder, TEMPLATES)
    assert list(workspace.files) == ["linked"]
    assert workspace.problem("linked") == "linked cannot be read: it is not an ordinary file"


def _section_of(workspace: Workspace, name: str, heading: str) -> Section:
    document = workspace.document(name)
    assert document is not None, "the file was read"
    section = document.section(heading)
    assert section is not None, "the section was found"
    return section


# ── From the second review: a number inside a name, and stray text ────


@pytest.mark.parametrize(
    ("one", "other"),
    [
        ("Q1 spend", "Q2 spend"),
        ("Week 3 tasks", "Week 4 tasks"),
        ("Cost 2036 budget", "Cost 2037 budget"),
        ("Phase 2 (draft)", "Phase 3 (draft)"),
    ],
)
def test_names_that_differ_by_a_number_inside_them_are_different(one: str, other: str) -> None:
    assert not same_label(one, other)


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("1. Tasks", ("tasks",)),
        ("  12) Tasks", ("tasks",)),
        ("Week 3 tasks", ("week", "3", "tasks")),
        ("2037 plan", ("2037", "plan")),
    ],
)
def test_only_a_number_in_front_of_a_name_is_left_off(name: str, expected: tuple[str, ...]) -> None:
    assert label(name) == expected


def test_a_template_may_have_columns_that_differ_only_by_a_number() -> None:
    template = "## Costs\n\n| Item | Q1 spend | Q2 spend |\n|---|---|---|\n"
    costs = read_template("budget.md", template).sections[0].tables[0]
    assert (costs.column("Q1 spend"), costs.column("Q2 spend")) == (1, 2)


def test_a_template_with_wordless_text_before_its_first_heading_says_so() -> None:
    with pytest.raises(TemplateError, match="has text before its first heading"):
        read_template("plan.md", "---\n# Plan\n")
