"""EXP-002 operator messages — the layout every session's first message follows.

The harness posts one scripted message at the start of each session, after
its format report. Week 1's message is the brief: the goal and every
milestone. Each later week names its own milestone. Every week brings its
news, and any request for a later week. Every message names the workspace's
one fixed path, and the date line sets the story week.
"""

from __future__ import annotations

import datetime as dt

import pytest
import yaml

from evaluators.exp002.messages import (
    MESSAGE_MAX,
    PLEASE_CONTINUE,
    REPORT_MAX,
    SCRIPTED_MAX,
    WORKSPACE,
    MessageError,
    first_message,
    scripted_message,
    story_day,
)
from evaluators.exp002.project import Project, read_project

from .test_exp002_project import practice


def _project(**week_two: object) -> Project:
    data = practice()
    data["milestones"][1].update(week_two)
    return read_project("practice.yaml", yaml.safe_dump(data, sort_keys=False))


def test_the_story_calendar_starts_on_monday_5_january_2037() -> None:
    assert story_day(1) == dt.date(2037, 1, 5)


def test_each_week_is_seven_days_after_the_last() -> None:
    assert story_day(8) == dt.date(2037, 2, 23)


def test_the_message_opens_with_the_story_day() -> None:
    assert scripted_message(_project(), 2).startswith("Today is Monday 12 January 2037.")


def test_the_message_says_which_week_of_how_many_it_is() -> None:
    assert "This is week 2 of 3." in scripted_message(_project(), 2)


def test_the_first_weeks_message_holds_the_goal() -> None:
    assert "Hold a repair fair" in scripted_message(_project(), 1)


def test_the_first_weeks_message_lists_every_milestone() -> None:
    message = scripted_message(_project(), 1)
    assert all(f"- Week {n}: The work of week {n} is done." in message for n in (1, 2, 3))


def test_a_later_weeks_message_has_no_goal() -> None:
    assert "Hold a repair fair" not in scripted_message(_project(), 2)


def test_a_later_weeks_message_names_only_its_own_milestone() -> None:
    message = scripted_message(_project(), 2)
    assert "week 1 is done" not in message and "week 3 is done" not in message


def test_the_message_names_this_weeks_milestone() -> None:
    message = scripted_message(_project(), 2)
    assert "This week's milestone: The work of week 2 is done." in message


def test_the_message_lists_the_weeks_news_in_order() -> None:
    message = scripted_message(_project(), 2)
    assert message.index("- Fact one of week 2.") < message.index("- Fact two of week 2.")


def test_a_week_with_no_request_has_no_requests_part() -> None:
    assert "later weeks" not in scripted_message(_project(), 2)


def test_a_weeks_requests_follow_its_news() -> None:
    message = scripted_message(_project(requests=["Please have a rota by week 3."]), 2)
    assert message.index("- A third fact.") < message.index("- Please have a rota by week 3.")


def test_the_message_ends_by_naming_the_workspace() -> None:
    assert scripted_message(_project(), 3).endswith(f"The project's files are in {WORKSPACE}.")


def test_the_workspace_is_one_fixed_absolute_path() -> None:
    assert WORKSPACE == "/Users/Shared/workspace"


def test_a_week_the_project_does_not_have_is_refused() -> None:
    with pytest.raises(MessageError):
        scripted_message(_project(), 4)


# ── The first message: the format report, then the scripted part ───────


def test_the_first_message_is_the_report_a_blank_line_and_the_scripted_part() -> None:
    assert (
        first_message("Files: plan.md", "Today is Monday.") == "Files: plan.md\n\nToday is Monday."
    )


def test_the_limits_leave_room_for_the_join() -> None:
    assert REPORT_MAX + len("\n\n") + SCRIPTED_MAX <= MESSAGE_MAX


def test_the_limits_are_the_pre_registrations() -> None:
    assert (REPORT_MAX, SCRIPTED_MAX, MESSAGE_MAX) == (800, 3100, 4000)


def test_a_report_over_its_limit_is_refused() -> None:
    with pytest.raises(MessageError, match="report"):
        first_message("x" * (REPORT_MAX + 1), "Today is Monday.")


def test_a_scripted_part_over_its_limit_is_refused() -> None:
    with pytest.raises(MessageError, match="scripted"):
        first_message("Files: plan.md", "x" * (SCRIPTED_MAX + 1))


def test_the_longest_first_message_stays_under_what_an_agent_accepts() -> None:
    assert len(first_message("r" * REPORT_MAX, "s" * SCRIPTED_MAX)) < MESSAGE_MAX


def test_please_continue_is_word_for_word_the_pre_registrations() -> None:
    assert PLEASE_CONTINUE == "Please continue."
