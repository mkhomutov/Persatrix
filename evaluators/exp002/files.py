"""Reads a workspace: each file as headings, text and tables.

A workspace is the folder an arm keeps a project's work in. Every file in
it is plain Markdown. A heading starts a section, and a section holds text,
a table, or both. Before the first session each file is a **template**: its
headings and its tables' column names, and nothing else.

This module also says when a file **cannot be read**. That is a fault of
form only: a heading or a column of the file's template is gone or doubled,
a table is gone or split in two, a row has the wrong number of cells, or the
file is not text. Whether what a file says is right is never judged here.
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import Path

from evaluators.exp002.cells import same_words, words

# The mark some editors put at the very start of a text file.
_BYTE_ORDER_MARK = chr(0xFEFF)
# A Markdown heading: up to three spaces, one to six "#", a space, then the
# words, with any closing "#" marks left off.
_HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.*?)(?:[ \t]+#+)?[ \t]*$")
# A bar that divides two cells: one with no backslash in front of it.
_BAR = re.compile(r"(?<!\\)\|")
# A cell of the line of dashes under a table's header, such as "---" or ":--:".
_DASHES = re.compile(r":?-+:?")


class TemplateError(ValueError):
    """A template holds more than headings and column names, or is malformed."""


@dataclass(frozen=True)
class Table:
    """One table: its column names, its rows, and what is wrong with its form."""

    columns: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]
    fault: str | None = None

    def column(self, name: str) -> int | None:
        """Where the column of that name is, or ``None`` if it is absent or doubled."""
        places = [i for i, column in enumerate(self.columns) if same_words(column, name)]
        return places[0] if len(places) == 1 else None


@dataclass(frozen=True)
class Section:
    """A heading and what stands under it.

    ``heading`` is empty, and ``level`` 0, for text that comes before a
    file's first heading; ``level`` is otherwise the number of ``#`` marks.
    ``prose`` is every line that is not part of a table.
    """

    heading: str
    level: int
    prose: str
    tables: tuple[Table, ...]

    @property
    def pieces(self) -> tuple[str, ...]:
        """What was written here: the text, then each cell of each row.

        Column names are left out, since a template has those. Each cell is
        a piece of its own, so that no phrase is found half in one cell and
        half in the next.
        """
        cells = tuple(cell for table in self.tables for row in table.rows for cell in row)
        return (self.prose, *cells)


@dataclass(frozen=True)
class Document:
    """A file's text, cut at every heading, in the order it was written.

    ``stops`` are the headings of the file's template, if it has one. Their
    words are the template's and never count as written; every other
    heading's words are the arm's own and do.
    """

    sections: tuple[Section, ...]
    stops: tuple[str, ...] = ()

    def count(self, heading: str) -> int:
        """How many headings in the file read like this one."""
        return sum(1 for s in self.sections if s.heading and same_words(s.heading, heading))

    def section(self, heading: str) -> Section | None:
        """A heading with everything under it, or ``None`` if it is absent or doubled.

        Deeper headings an arm added, such as ``### Draft`` under
        ``## Press note``, belong to the section, and their words are part
        of its text. It ends at the next heading that is not deeper, and at
        any heading of the template, so that a template's title never takes
        in the whole file.
        """
        places = [
            place
            for place, section in enumerate(self.sections)
            if section.heading and same_words(section.heading, heading)
        ]
        if len(places) != 1:
            return None
        top = self.sections[places[0]]
        under: list[Section] = []
        for later in self.sections[places[0] + 1 :]:
            if later.level <= top.level or self._stop(later.heading):
                break
            under.append(later)
        if not under:
            return top
        prose = "\n".join([top.prose, *(f"{s.heading}\n{s.prose}" for s in under)])
        tables = tuple(table for section in (top, *under) for table in section.tables)
        return Section(top.heading, top.level, prose, tables)

    @property
    def pieces(self) -> tuple[str, ...]:
        """Everything written in the file, piece by piece."""
        pieces: list[str] = []
        for section in self.sections:
            own, *cells = section.pieces
            if section.heading and not self._stop(section.heading):
                own = f"{section.heading}\n{own}"
            pieces.extend([own, *cells])
        return tuple(pieces)

    @property
    def written(self) -> str:
        """Everything written in the file, the template's headings and columns left out."""
        return "\n".join(self.pieces)

    def _stop(self, heading: str) -> bool:
        return any(same_words(heading, stop) for stop in self.stops)


@dataclass(frozen=True)
class WorkspaceFile:
    """One file of a workspace: what it holds, or why it cannot be read."""

    name: str
    document: Document | None
    fault: str | None


@dataclass(frozen=True)
class Workspace:
    """Every file found in a workspace folder, read against the templates."""

    files: dict[str, WorkspaceFile]
    templates: dict[str, Document]

    @property
    def unreadable(self) -> tuple[str, ...]:
        """The files that cannot be read, in name order."""
        return tuple(name for name, file in self.files.items() if file.fault is not None)

    @property
    def missing(self) -> tuple[str, ...]:
        """The templates whose file is gone, in name order."""
        return tuple(sorted(name for name in self.templates if name not in self.files))

    def document(self, name: str) -> Document | None:
        """What the file holds, or ``None`` if it is missing or cannot be read."""
        file = self.files.get(name)
        return file.document if file is not None else None

    def problem(self, name: str) -> str | None:
        """Why the file cannot be used, in words, or ``None`` if it can."""
        file = self.files.get(name)
        if file is None:
            return f"{name} is missing"
        if file.fault is not None:
            return f"{name} cannot be read: {file.fault}"
        return None


def parse_document(text: str, stops: tuple[str, ...] = ()) -> Document:
    """Cut a file's text at its headings. Any text can be cut, so this never fails."""
    text = text.removeprefix(_BYTE_ORDER_MARK).replace("\r\n", "\n").replace("\r", "\n")
    sections: list[Section] = []
    heading, level = "", 0
    body: list[str] = []
    for line in text.split("\n"):
        found = _HEADING.match(line)
        if found is None or not words(found.group(2)):
            body.append(line)
            continue
        sections.append(_section(heading, level, body))
        heading, level, body = found.group(2), len(found.group(1)), []
    sections.append(_section(heading, level, body))
    first = sections[0]
    if not first.tables and not first.prose.strip():
        sections = sections[1:]  # nothing came before the first heading
    return Document(tuple(sections), stops)


def is_blank(document: Document) -> bool:
    """Whether no row and no line of text has been written. Headings are not counted."""
    return not any(words(piece) for section in document.sections for piece in section.pieces)


def read_template(name: str, text: str) -> Document:
    """Read a template, refusing one that holds more than headings and column names.

    A template reaches an arm as a file, and an instruction may never reach
    an arm that way, so a template may carry no sentence of its own.
    """
    document = parse_document(text)
    fault = _template_fault(document)
    if fault is not None:
        raise TemplateError(f"{name}: the template {fault}")
    return replace(document, stops=tuple(section.heading for section in document.sections))


def workspace_of(files: Mapping[str, str | bytes], templates: Mapping[str, str]) -> Workspace:
    """A workspace from its files' contents, by name: what tests and callers hand over."""
    read = {name: read_template(name, text) for name, text in sorted(templates.items())}
    return Workspace(
        files={name: _file(name, raw, read.get(name)) for name, raw in sorted(files.items())},
        templates=read,
    )


def read_workspace(folder: Path, templates: Mapping[str, str]) -> Workspace:
    """Read every file under a workspace folder.

    A file is named by its path below the folder, with forward slashes. A
    link is never followed, so nothing outside the folder is read; it is
    listed as a file that cannot be read.
    """
    read = {name: read_template(name, text) for name, text in sorted(templates.items())}
    if not folder.is_dir():
        raise FileNotFoundError(f"no workspace folder at {folder}")
    found: dict[str, bytes | None] = {}
    for parent, folders, names in os.walk(folder, followlinks=False):
        folders.sort()
        for entry in sorted(names) + [f for f in folders if (Path(parent) / f).is_symlink()]:
            path = Path(parent) / entry
            ordinary = path.is_file() and not path.is_symlink()
            found[path.relative_to(folder).as_posix()] = path.read_bytes() if ordinary else None
    return Workspace(
        files={name: _file(name, found[name], read.get(name)) for name in sorted(found)},
        templates=read,
    )


def _file(name: str, raw: str | bytes | None, template: Document | None) -> WorkspaceFile:
    """One file, read against its template when it has one."""
    if raw is None:
        return WorkspaceFile(name, None, "it is not an ordinary file")
    if isinstance(raw, bytes):
        try:
            raw = raw.decode("utf-8")
        except UnicodeDecodeError:
            return WorkspaceFile(name, None, "it is not UTF-8 text")
    if template is None:
        return WorkspaceFile(name, parse_document(raw), None)
    document = parse_document(raw, template.stops)
    fault = _fault_against(document, template)
    return WorkspaceFile(name, None if fault else document, fault)


def _fault_against(document: Document, template: Document) -> str | None:
    """The first way a file departs from its template's form, or ``None``."""
    for wanted in template.sections:
        count = document.count(wanted.heading)
        if count == 0:
            return f"the heading {wanted.heading!r} is missing"
        if count > 1:
            return f"the heading {wanted.heading!r} appears {count} times"
        if not wanted.tables:
            continue
        section = document.section(wanted.heading)
        assert section is not None  # counted once, just above
        if not section.tables:
            return f"there is no table under {wanted.heading!r}"
        if len(section.tables) > 1:
            return f"there are {len(section.tables)} tables under {wanted.heading!r}"
        table = section.tables[0]
        if table.fault is not None:
            return f"the table under {wanted.heading!r}: {table.fault}"
        for column in wanted.tables[0].columns:
            held = sum(1 for own in table.columns if same_words(own, column))
            if held != 1:
                problem = f"no column {column!r}" if held == 0 else f"the column {column!r} twice"
                return f"the table under {wanted.heading!r} has {problem}"
    return None


def _template_fault(document: Document) -> str | None:
    """Why a text cannot serve as a template, or ``None`` if it can."""
    if not any(section.heading for section in document.sections):
        return "has no heading"
    if not is_blank(document):
        return "holds more than headings and column names"
    for section in document.sections:
        if not section.heading:
            return "has a table before its first heading"
        if document.count(section.heading) > 1:
            return f"has the heading {section.heading!r} twice"
        if len(section.tables) > 1:
            return f"has {len(section.tables)} tables under {section.heading!r}"
        for table in section.tables:
            if table.fault is not None:
                return f"has a table under {section.heading!r} that cannot be read: {table.fault}"
            for column in table.columns:
                if not words(column):
                    return "has a column with no name"
                if table.column(column) is None:
                    return f"has the column {column!r} twice"
    return None


def _section(heading: str, level: int, body: list[str]) -> Section:
    """Sort the lines under a heading into text and tables."""
    prose: list[str] = []
    tables: list[Table] = []
    block: list[str] = []
    for line in [*body, ""]:
        if line.lstrip().startswith("|"):
            block.append(line)
            continue
        if block:
            tables.append(_table(block))
            block = []
        prose.append(line)
    return Section(heading, level, "\n".join(prose), tuple(tables))


def _table(block: list[str]) -> Table:
    """Read a run of table lines: the header, then the rows that hold something."""
    lines = [_cells(line) for line in block]
    lines = [cells for cells in lines if not (cells and all(_DASHES.fullmatch(c) for c in cells))]
    if not lines:
        return Table((), (), "it has no header row")
    columns, rows = lines[0], [row for row in lines[1:] if any(words(cell) for cell in row)]
    for number, row in enumerate(rows, start=1):
        if len(row) != len(columns):
            fault = f"row {number} has {len(row)} cells and the header has {len(columns)}"
            return Table(columns, tuple(rows), fault)
    return Table(columns, tuple(rows))


def _cells(line: str) -> tuple[str, ...]:
    """The cells of one table line, without its outer bars."""
    parts = _BAR.split(line.strip()[1:])
    if parts and not parts[-1].strip():
        parts = parts[:-1]  # what follows the closing bar
    return tuple(part.replace("\\|", "|").strip() for part in parts)
