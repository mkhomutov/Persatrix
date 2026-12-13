"""Reads the words, numbers and dates an arm wrote in a file.

An arm writes in its own way: "Fit-out", "**fit out**", "4 000", "$4,000".
A hidden check should not fail good work over spelling like that, so text is
compared word by word, whatever its case, spacing or punctuation, and a
number is read however its thousands are written.

It never guesses. A cell that could mean two things, such as "4,5" or
"02/03/2037", is not read at all, and the check that needed it fails.
"""

from __future__ import annotations

import datetime as dt
import re
import unicodedata
from decimal import Decimal

# A space or comma between a digit and a group of exactly three digits:
# the gap inside "4 000" and "4,000".
_THOUSANDS_GAP = re.compile(r"(?<=\d)[ ,](?=\d{3}(?!\d))")
# A word is a run of letters, or a number with an optional decimal part.
_WORD = re.compile(r"\d+(?:\.\d+)?|[^\W\d_]+")

# Markdown's marks for bold, italic and code, which change no meaning.
_DRESSING = str.maketrans("", "", "*_`")
_CURRENCY = r"(?:[$£€]|usd|gbp|eur)"
_NUMBER = re.compile(
    rf"(?P<sign>[-+]?) ?{_CURRENCY}? ?"
    r"(?P<whole>[0-9]{1,3}(?:[ ,][0-9]{3})+|[0-9]+)(?P<part>\.[0-9]+)?"
    rf" ?(?:{_CURRENCY}|%)?"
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
    "4,000" and "4000" all give ``("4000",)``.
    """
    flat = unicodedata.normalize("NFKC", text).casefold()
    return tuple(_WORD.findall(_THOUSANDS_GAP.sub("", flat)))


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
    """Whether two texts are the same words: how a heading or a column is matched."""
    return words(one) == words(other)


def read_number(cell: str) -> Decimal | None:
    """The one number a cell holds, or ``None`` when it is not one clear number.

    A currency sign, a percent sign and bold marks are allowed around it, and
    a week may be written "week 3", "wk 3" or "W3". Anything more, such as
    "about 4000" or "5-6", is not read.
    """
    flat = _plain(cell)
    week = _WEEK.fullmatch(flat)
    if week is not None:
        return Decimal(week.group(1))
    number = _NUMBER.fullmatch(flat)
    if number is None:
        return None
    digits = re.sub(r"[ ,]", "", number.group("whole"))
    return Decimal(number.group("sign") + digits + (number.group("part") or ""))


def read_date(cell: str) -> dt.date | None:
    """The one day a cell names, or ``None`` when it is not one clear day.

    Read: "2037-03-02", "2 March 2037", "March 2, 2037", with a short month
    name, an ending such as "2nd" or a weekday in front. Not read: a date
    with no year, and "02/03/2037", which is a different day in different
    countries.
    """
    flat = _plain(cell)
    iso = _ISO_DATE.fullmatch(flat)
    if iso is not None:
        return _day(int(iso.group(1)), int(iso.group(2)), int(iso.group(3)))
    parts = [part for part in re.split(r"[ ,.]+", flat) if part and part != "of"]
    if parts and parts[0] in _WEEKDAYS:
        parts = parts[1:]
    if len(parts) != 3 or _YEAR.fullmatch(parts[2]) is None:
        return None
    for day_text, month_text in ((parts[0], parts[1]), (parts[1], parts[0])):
        day, month = _DAY.fullmatch(day_text), _month(month_text)
        if day is not None and month is not None:
            return _day(int(parts[2]), month, int(day.group(1)))
    return None


def _plain(cell: str) -> str:
    """A cell in lower case, with single spaces and without Markdown's marks."""
    flat = unicodedata.normalize("NFKC", cell).translate(_DRESSING).replace("\u2212", "-")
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
