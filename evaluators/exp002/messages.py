"""The operator's messages: what each session's first message says, and in what order.

Every session opens with one message from the operator. The harness writes
its format report first, from the arm's own files, and then the scripted
part follows, word for word the same in both arms:

- the story day and which week of the project it is;
- in week 1 only, the brief: the goal and every week's milestone;
- this week's milestone;
- this week's news, and any request for a later week;
- where the project's files are.

An agent ignores a message over 4 000 characters. The pre-registration
gives the scripted part 3 100 of them, and the report's 800 and the blank
line between them fit in what is left.
"""

from __future__ import annotations

import datetime as dt
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from evaluators.exp002.project import Project

# The one folder every arm keeps its files in, the same for every project
# and both arms. The standing instructions and every message spell it out.
WORKSPACE = "/Users/Shared/workspace"

# The longest message an agent accepts, and the two parts it is made of.
MESSAGE_MAX = 4000
REPORT_MAX = 800
SCRIPTED_MAX = 3100

# What the operator posts when a session has not ended and work has settled.
PLEASE_CONTINUE = "Please continue."

# The story calendar: week 1 of every project starts on this Monday.
STORY_START = dt.date(2037, 1, 5)


class MessageError(ValueError):
    """A message cannot be written as the layout asks."""


def story_day(week: int) -> dt.date:
    """The Monday a week of the project starts on."""
    return STORY_START + dt.timedelta(weeks=week - 1)


def scripted_message(project: Project, week: int) -> str:
    """The scripted part of a week's first message, word for word."""
    if not 1 <= week <= project.weeks:
        raise MessageError(f"{project.name} has no week {week}")
    parts = [f"Today is {_spelt(story_day(week))}. This is week {week} of {project.weeks}."]
    if week == 1:
        lines = "\n".join(f"- Week {m.week}: {m.line}" for m in project.milestones)
        parts += [project.goal, f"The milestones, one due at the end of each week:\n{lines}"]
    milestone = project.milestones[week - 1]
    parts.append(f"This week's milestone: {milestone.line}")
    parts.append("This week's news:\n" + "\n".join(f"- {item}" for item in milestone.news))
    if milestone.requests:
        asked = "\n".join(f"- {item}" for item in milestone.requests)
        parts.append(f"Requests for later weeks:\n{asked}")
    parts.append(f"The project's files are in {WORKSPACE}.")
    return "\n\n".join(parts)


def _spelt(day: dt.date) -> str:
    """A day as "Monday 5 January 2037", in English whatever the computer's language."""
    return f"{_WEEKDAYS[day.weekday()]} {day.day} {_MONTHS[day.month - 1]} {day.year}"


_WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
_MONTHS = (
    "January", "February", "March", "April", "May", "June", "July",
    "August", "September", "October", "November", "December",
)  # fmt: skip


def first_message(report: str, scripted: str) -> str:
    """A session's first message: the format report, a blank line, the scripted part."""
    if len(report) > REPORT_MAX:
        raise MessageError(f"the format report has {len(report)} characters; at most {REPORT_MAX}")
    if len(scripted) > SCRIPTED_MAX:
        raise MessageError(
            f"the scripted part has {len(scripted)} characters; at most {SCRIPTED_MAX}"
        )
    return f"{report}\n\n{scripted}"
