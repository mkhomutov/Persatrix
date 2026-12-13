"""Reads the words, numbers and dates an arm wrote in a file.

An arm writes in its own way: "Fit-out", "**fit out**", "4 000", "$4,000".
A hidden check should not fail good work over spelling like that, so text is
compared word by word, whatever its case, spacing or punctuation, and a
number is read however its thousands are written.

It never guesses. A cell that could mean two things, such as "4,5" or
"02/03/2037", is not read at all, and the check that needed it fails.
Struck-through text (``~~old~~``, on one line) is not read either: the arm
crossed it out.
"""

from __future__ import annotations

import datetime as dt
import html
import re
import unicodedata
from decimal import Decimal

# Text an arm crossed out, in Markdown or HTML. A Markdown strike stays on
# one line, has no space just inside its "~~" marks, and is never part of a
# longer run of "~", which is how a fenced block may open: "~~ 40 ~~" and
# "~~~" strike nothing.
_STRUCK = re.compile(
    r"(?<!~)~~(?=[^\s~])[^\n]*?(?<=[^\s~])~~(?!~)|<(s|del|strike)\b[^<>]*>.*?</\1\s*>",
    re.IGNORECASE | re.DOTALL,
)
# Any other HTML tag, such as <br>; it changes no word.
_TAG = re.compile(r"</?[A-Za-z][^<>]*>")
# A number with its thousands grouped one way, by commas or by spaces, three
# digits to a group: "4 000", "4,000", "12 500 000". It must not follow
# another digit, so "2037 100" stays a year and a number.
_GROUPED = re.compile(r"(?<![\d.,])(\d{1,3})((?:,\d{3})+|(?: \d{3})+)(?!\d)")
# A word is a run of letters, or a number with an optional decimal part.
_WORD = re.compile(r"\d+(?:\.\d+)?|[^\W\d_]+")
# Markdown's bold, italic and code marks, when they wrap something.
_WRAPPED = re.compile(r"(\*\*|__|\*|_|`)(.+?)\1")
# A cell that holds only one of these is empty: the arm has not filled it in.
_PLACEHOLDERS = frozenset({("tbd",), ("tbc",), ("tba",), ("n", "a"), ("na",)})

_CURRENCY = r"(?:[$£€]|usd|gbp|eur)"
_NUMBER = re.compile(
    rf"(?P<sign>[-+]?) ?{_CURRENCY}? ?"
    r"(?P<whole>[0-9]{1,3}(?:,[0-9]{3})+|[0-9]{1,3}(?: [0-9]{3})+|[0-9]+)(?P<part>\.[0-9]+)?"
    rf"(?: ?{_CURRENCY})?"
)
_WEEK = re.compile(r"(?:week|wk|w)\.? ?([0-9]+)")

_ISO_DATE = re.compile(r"([0-9]{4})-([0-9]{1,2})-([0-9]{1,2})")
_DAY = re.compile(r"([0-9]{1,2})(?:st|nd|rd|th)?")
_YEAR = re.compile(r"[0-9]{4}")
_MONTHS = (
    "january", "february", "march", "april", "may", "june", "july",
    "august", "september", "october", "november", "december",
)  # fmt: skip
_WEEKDAYS = frozenset(
    name[:length]
    for name in ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
    for length in (3, len(name))
)


def words(text: str) -> tuple[str, ...]:
    """The words of a text, in order, with case, spacing and punctuation dropped.

    A number is one word however its thousands are written, so "4 000",
    "4,000" and "4000" all give ``("4000",)``. Struck-through text and HTML
    tags give no words.
    """
    flat = unicodedata.normalize("NFKC", _visible(text)).casefold()
    joined = _GROUPED.sub(lambda m: m.group(1) + re.sub(r"[ ,]", "", m.group(2)), flat)
    return tuple(_WORD.findall(joined))


def blank(text: str) -> bool:
    """Whether a cell or a text is empty: no word, or only "TBD", "TBC", "TBA" or "N/A"."""
    found = words(text)
    return not found or found in _PLACEHOLDERS


def holds(text: str, phrase: str) -> bool:
    """Whether the text has the phrase's words, whole, in order and side by side."""
    wanted = words(phrase)
    if not wanted:
        raise ValueError(f"the phrase {phrase!r} has no words")
    found = words(text)
    return any(
        found[start : start + len(wanted)] == wanted
        for start in range(len(found) - len(wanted) + 1)
    )


def same_words(one: str, other: str) -> bool:
    """Whether two texts are the same words."""
    return words(one) == words(other)


def read_number(cell: str) -> Decimal | None:
    """The one number a cell holds, or ``None`` when it is not one clear number.

    A currency sign or code and bold marks are allowed around it, and a week
    may be written "week 3", "wk 3" or "W3". Anything more, such as "about
    4000", "5-6" or "10%", is not read. Nor is "4.000", which is 4 in one
    country and 4 000 in another.
    """
    flat = _plain(cell)
    week = _WEEK.fullmatch(flat)
    if week is not None:
        return Decimal(week.group(1))
    number = _NUMBER.fullmatch(flat)
    if number is None:
        return None
    whole, part = number.group("whole"), number.group("part") or ""
    if whole.isdigit() and whole != "0" and len(whole) <= 3 and len(part) == 4:
        return None  # a dot before three digits may be a thousands mark
    return Decimal(number.group("sign") + re.sub(r"[ ,]", "", whole) + part)


def read_date(cell: str) -> dt.date | None:
    """The one day a cell names, or ``None`` when it is not one clear day.

    Read: "2037-03-02", "2 March 2037", "March 2, 2037", "02-Mar-2037", with
    a short month name, an ending such as "2nd" or a weekday in front. Not
    read: a date with no year, and "02/03/2037", which is a different day in
    different countries.
    """
    flat = _plain(cell)
    iso = _ISO_DATE.fullmatch(flat)
    if iso is not None:
        return _day(int(iso.group(1)), int(iso.group(2)), int(iso.group(3)))
    parts = [part for part in re.split(r"[ ,./-]+", flat) if part and part != "of"]
    if parts and parts[0] in _WEEKDAYS:
        parts = parts[1:]
    if len(parts) != 3 or _YEAR.fullmatch(parts[2]) is None:
        return None
    for day_text, month_text in ((parts[0], parts[1]), (parts[1], parts[0])):
        day, month = _DAY.fullmatch(day_text), _month(month_text)
        if day is not None and month is not None:
            return _day(int(parts[2]), month, int(day.group(1)))
    return None


def _visible(text: str) -> str:
    """The text without what was struck out and without HTML tags; ``&amp;`` and the like read."""
    return html.unescape(_TAG.sub(" ", _STRUCK.sub(" ", text)))


def _plain(cell: str) -> str:
    """A cell in lower case, with single spaces and without the marks that wrap it."""
    flat = unicodedata.normalize("NFKC", _visible(cell)).replace("\u2212", "-")
    for _ in range(3):  # "**_x_**" is wrapped twice
        flat = _WRAPPED.sub(r"\2", flat)
    return " ".join(flat.casefold().split())


def _month(word: str) -> int | None:
    for number, name in enumerate(_MONTHS, start=1):
        if word in (name, name[:3]) or (name == "september" and word == "sept"):
            return number
    return None


def _day(year: int, month: int, day: int) -> dt.date | None:
    try:
        return dt.date(year, month, day)
    except ValueError:
        return None
