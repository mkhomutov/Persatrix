"""EXP-002 checker — how the words, numbers and dates an arm wrote are read.

An arm writes its files in its own way: "Fit-out", "**fit out**", "4 000" or
"$4,000". A hidden check must not fail good work over spelling of that kind,
and must not guess when a cell could mean two things. These tests fix where
that line runs.
"""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest

from evaluators.exp002.cells import holds, read_date, read_number, same_words, words


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Site manager", ("site", "manager")),
        ("  **Site   Manager** ", ("site", "manager")),
        ("fit-out", ("fit", "out")),
        ("Start_week:", ("start", "week")),
        ("the manager's rota", ("the", "manager", "s", "rota")),
        ("Café Straße", ("café", "strasse")),
        ("", ()),
        ("— | —", ()),
    ],
)
def test_words_drop_case_spacing_and_punctuation(text: str, expected: tuple[str, ...]) -> None:
    assert words(text) == expected


@pytest.mark.parametrize("text", ["4 000", "4,000", "4000", "4\u00a0000", "4\u202f000", "£4,000"])
def test_a_number_reads_as_one_word_however_its_thousands_are_written(text: str) -> None:
    assert words(text) == ("4000",)


def test_a_decimal_number_stays_one_word() -> None:
    assert words("costs 1,250.50 in all") == ("costs", "1250.50", "in", "all")


def test_digits_that_are_not_thousands_groups_stay_apart() -> None:
    # "weeks 5 6" is two weeks, and "12 5000" is no way to write a number.
    assert words("weeks 5 6 and 12 5000") == ("weeks", "5", "6", "and", "12", "5000")


@pytest.mark.parametrize(
    ("text", "phrase"),
    [
        ("Shop fit-out (revised quote)", "fit out"),
        ("The **Site Manager** signs it off", "site manager"),
        ("up by 4,000 since March", "4 000"),
        ("Canal Road", "canal road"),
    ],
)
def test_holds_finds_a_phrase_as_whole_words(text: str, phrase: str) -> None:
    assert holds(text, phrase)


@pytest.mark.parametrize(
    ("text", "phrase"),
    [
        ("current account", "rent"),  # part of a word is not the word
        ("manager of the site", "site manager"),  # the words must be in order
        ("site and manager", "site manager"),  # and next to each other
        ("14 000", "4 000"),  # part of a number is not the number
        ("", "rent"),
    ],
)
def test_holds_refuses_part_words_and_scattered_words(text: str, phrase: str) -> None:
    assert not holds(text, phrase)


def test_holds_refuses_a_phrase_with_no_words() -> None:
    with pytest.raises(ValueError, match="no words"):
        holds("anything", " — ")


def test_same_words_compares_whole_cells() -> None:
    assert same_words("Start week", "**start  Week**")
    assert not same_words("Start week", "Start week 2")


@pytest.mark.parametrize(
    ("cell", "expected"),
    [
        ("4000", "4000"),
        ("4 000", "4000"),
        ("4,000", "4000"),
        ("1,234,567", "1234567"),
        ("**28 000**", "28000"),
        ("$4,000", "4000"),
        ("£ 4 000", "4000"),
        ("4000 EUR", "4000"),
        ("USD 4000", "4000"),
        ("1250.50", "1250.50"),
        ("-400", "-400"),
        ("\u2212400", "-400"),  # a typeset minus sign
        ("+3", "3"),
        ("10%", "10"),
        ("0", "0"),
        ("3", "3"),
        ("Week 3", "3"),
        ("week 12", "12"),
        ("wk 3", "3"),
        ("W3", "3"),
    ],
)
def test_read_number_accepts_one_number_however_it_is_dressed(cell: str, expected: str) -> None:
    assert read_number(cell) == Decimal(expected)


@pytest.mark.parametrize(
    "cell",
    [
        "",
        "TBD",
        "about 4000",
        "4000 (was 3500)",
        "5-6",
        "5 to 6",
        "4,5",  # a decimal comma could be 4.5 or a slip for 4,500
        "12 5000",
        "1,23,456",
        "four thousand",
        "4k",
        "week",
        "weeks 5 and 6",
        "3 March 2037",
        "2037-03-02",
    ],
)
def test_read_number_refuses_what_could_mean_two_things(cell: str) -> None:
    assert read_number(cell) is None


def test_read_number_is_exact() -> None:
    # Decimal, so that three amounts of 0.10 add up to 0.30 and not nearly.
    total = sum((read_number(c) or Decimal(0) for c in ["0.10", "0.10", "0.10"]), Decimal(0))
    assert total == Decimal("0.30")


@pytest.mark.parametrize(
    "cell",
    [
        "2037-03-02",
        "2 March 2037",
        "02 March 2037",
        "2 Mar 2037",
        "2nd March 2037",
        "2nd of March, 2037",
        "March 2, 2037",
        "Mar 2 2037",
        "Monday 2 March 2037",
        "Mon, 2 March 2037",
        "**2 March 2037**",
        "monday, march 2nd, 2037",
    ],
)
def test_read_date_accepts_the_usual_ways_to_write_a_day(cell: str) -> None:
    assert read_date(cell) == dt.date(2037, 3, 2)


@pytest.mark.parametrize(
    "cell",
    [
        "",
        "2 March",  # no year
        "March 2037",  # no day
        "02/03/2037",  # 2 March or 3 February
        "3/2/37",
        "31 February 2037",  # no such day
        "2037-13-02",
        "2 Marchember 2037",
        "week 9",
        "2 March 2037 or later",
        "from 2 March 2037 to 9 March 2037",
    ],
)
def test_read_date_refuses_what_is_not_one_clear_day(cell: str) -> None:
    assert read_date(cell) is None


def test_read_date_ignores_a_wrong_weekday() -> None:
    # 2 March 2037 is a Monday. The date is what counts, not the day's name.
    assert read_date("Tuesday 2 March 2037") == dt.date(2037, 3, 2)
