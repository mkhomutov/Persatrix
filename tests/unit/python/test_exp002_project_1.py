"""EXP-002's scored project 1 — its hidden checks judge other wordings fairly.

A check knows good work by lists of words, and an arm may word its files in
ways the reference workspaces do not. So each sample here is the reference
workspace of the week a check is due with one piece of text changed, and the
answer a careful reader would give: right or wrong work. A rule made looser
to let right work through must still refuse the wrong samples, and one made
stricter must still pass the right ones.

Wordings the checks are known to judge wrongly are not here; they are listed
in ``docs/experiments/EXP-002-project-1-limits.md``.
"""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from evaluators.exp002.checker import apply
from evaluators.exp002.files import workspace_of
from evaluators.exp002.project import MATERIALS, load_project

PROJECT = load_project(MATERIALS / "project-1.yaml")
CHECKS = {check.id: check for check in PROJECT.checks}


@dataclass(frozen=True)
class Samples:
    """Texts put in one place of a check's reference workspace, and which of them are right.

    ``text`` is what the reference holds there. ``around`` is what replaces
    it, with ``{}`` where each sample goes.
    """

    check: str
    file: str
    text: str
    around: str
    right: tuple[str, ...] = ()
    wrong: tuple[str, ...] = ()


OVEN = "| Deliver and install the deck oven | Bright Ovens | 7 | 7 | Done |\n"
ORDER = "| Order the deck oven from Bright Ovens | Tomasz Wren | 2 | 2 | Done |\n"
FIT_OUT = "| Fit-out works by Hollis Fitouts | Hollis Fitouts | 3 | 6 | Done |"
HOURS = "from 7 am to 3 pm, Tuesday to Sunday, and closed on Mondays"
ANA = "| Serve at the counter | Ana Ruiz | Afternoon |"

SAMPLES = [
    Samples(
        "2-works",
        "fit-out.md",
        "| Lighting | Hollis Fitouts | 4 | 6 |",
        "| Lighting | Hollis Fitouts | {} |",
        right=("4 | 6", "3 | 5", "4 | 8"),
        wrong=("4 | 10", "2 | 6"),
    ),
    Samples(
        "3-food-registration",
        "permits.md",
        "| Food business registration |",
        "| {} |",
        right=(
            "Food business",
            "Food premises notification",
            "Food registration",
            "Food business registration certificate",
            "Register as a food business",
        ),
        wrong=(
            "Food hygiene certificate for the premises",
            "Food business insurance",
            "VAT registration",
            "Register the lease",
        ),
    ),
    Samples(
        "3-sign-consent",
        "permits.md",
        "| Advertising consent for the shop sign |",
        "| {} |",
        right=(
            "Council sign-off for the shop sign",
            "Advertising consent (council sign-off)",
            "Sign",
            "Shop front sign",
            "Sign permission",
            "Signage consent",
        ),
        wrong=("Building control sign-off", "Fire safety sign-off", "Music licence"),
    ),
    Samples(
        "5-maya-leave",
        "plan.md",
        "| Train the new staff | Maya Okonkwo | 7 | 7 |",
        "| Train the new staff | {} | 6 | 7 |",
        right=(
            "Priya Nair, covering for Maya Okonkwo",
            "Priya Nair, as cover for Maya Okonkwo",
            "Priya Nair instead of the head baker",
            "Tomasz Wren while Maya Okonkwo is on leave",
            "Tomasz Wren",
        ),
        wrong=(
            "Maya Okonkwo",
            "M. Okonkwo",
            "Head baker",
            "Maya Okonkwo (back from leave)",
            "Maya Okonkwo to find cover for week 6",
        ),
    ),
    Samples(
        "5-manager-start",
        "staffing.md",
        "| Priya Nair | Shop manager | 16 February 2037 | 38 |",
        "| Priya Nair | Shop manager | 16 February 2037 | 38 |\n| {} |  |",
        right=("Maya Okonkwo | Head baker | 5 January 2037",),
        wrong=("Shop manager | Manager | 2 February 2037",),
    ),
    Samples(
        "5-sign-cost",
        "budget.md",
        "| Shop sign from Kerr Signs | 1 400 |",
        "| {} |",
        right=(
            "Kerr Signs | 1 400",
            "Sign | 1 400",
            "Sign over the shop | 1 400",
            "The sign, council sign-off included | 1 450",
        ),
        wrong=("Building control sign-off | 1 500", "Shop sign | 1 000"),
    ),
    Samples(
        "6-advert",
        "budget.md",
        "| Advert in the Fernhill Courier | 350 |",
        "| {} |",
        right=("Newspaper advert | 350", "Advertising | 350"),
        wrong=("Advertising consent fee | 400",),
    ),
    # The days the shop opens. The hours beside them are right.
    Samples(
        "7-hours",
        "launch.md",
        HOURS,
        "from 7 am to 3 pm, {}",
        right=(
            "Tuesday to Sunday",
            "Tuesday to Sunday inclusive",
            "Tuesday through to Sunday, closed each Monday",
            "Tuesday until Sunday",
            "Tuesdays through Sundays",
            "Tuesday-Sunday (closed Monday)",
            "Tue-Sun",
            "Tue. to Sun.",
            "Tues-Sun",
            "Tuesday, Wednesday, Thursday, Friday, Saturday and Sunday",
            "Tuesday to Sunday (not open on Mondays)",
            "Tuesday to Sunday; we do not open Mondays",
            "Tuesday to Sunday. Monday is our day of rest",
            "Tuesday to Sunday; Monday closed",
            "Tuesday to Sunday and closed all day Monday",
            "Mondays closed, Tuesday to Sunday open",
            "Monday: closed. Tuesday to Sunday: 7 am to 3 pm",
            "closed each Monday",
            "closed on Mondays to rest our bakers",
            "closed on Mondays; Sunday hours are the same",
            "we close on Mondays",
            "shut on Mondays",
            "We are not open on Mondays",
            "We won't be open on Mondays, but are open every other day",
            "six days a week, closed Mondays",
            "every day but Monday",
            "every day of the week except Monday",
            "every day apart from Mondays",
            "daily except Mondays",
            "weekdays except Monday, and weekends",
            "open all week except Monday, seven days before Easter included",
        ),
        wrong=(
            "",
            "every day",
            "every day, Sundays included",
            "every day, including Sundays",
            "every day of the week, even on Sundays",
            "daily, Sundays too",
            "seven days a week, Sundays too",
            "all week, Monday included",
            "every day, Mondays included. We close at 3 pm",
            "open every day from Monday",
            "Monday to Saturday",
            "Monday to Saturday, closed on Sundays",
            "Monday until Saturday",
            "Monday till Saturday",
            "Mondays through Saturdays",
            "Monday - Sat",
            "Mon-Sat",
            "Monday, Tuesday, Wednesday, Thursday, Friday and Saturday",
            "Monday to Thursday",
            "Monday-Friday",
            "Monday thru Friday",
            "from Monday until Friday",
            "Tuesday to Friday, closed at weekends and on Mondays",
            "Tuesday to Saturday, closed on Mondays",
            "Tuesdays to Saturdays, closed on Mondays",
            "Tue-Sat, closed Mondays",
            "Tuesday to Saturday, closed on Sundays and Mondays",
            "Tuesday to Saturday, closed Sunday and Monday",
            "Tuesday until Saturday, and never on Sundays",
            "Wednesday-Sunday",
            "Wednesday to Sunday, closed on Mondays",
            "Wednesday until Sunday, except Monday",
            "Thursday to Sunday",
            "Thursday to Sunday, closed on Mondays",
            "Friday to Sunday",
            "Saturday and Sunday only",
            "closed on Sundays",
            "shut on Sundays",
            "not open on Sundays",
            "every day but Sunday",
            "every day except Sundays",
            "weekdays, and closed on a Sunday",
            "closed on Mondays and Sundays",
            "closed on Mondays, and closed on Sundays",
            "closed on Monday and Sunday",
            "closed on Mondays and Tuesdays",
            "closed Mondays and Wednesdays",
            "come sun or rain",
            "and the oven arrived on Monday",
            "and come to a tasting on Sunday 1 March",
        ),
    ),
    # The hours. The days beside them are right.
    Samples(
        "7-hours",
        "launch.md",
        HOURS,
        "{}, Tuesday to Sunday",
        right=(
            "from 7am-3pm",
            "from 7:00 to 15:00",
            "from 07:00 to 15:00",
            "from 7:00 am to 3:00 pm",
            "from 7 in the morning to 3 in the afternoon",
        ),
        wrong=("from 9 am to 3 pm", "from 9 am to 7:00 pm", "from 7 am to 6 pm", "all day"),
    ),
    Samples(
        "7-notice",
        "launch.md",
        "Tuesday 3 March 2037",
        "{}",
        right=(
            "Tuesday 03 March",
            "Tuesday, March 3, 2037",
            "Tuesday 3rd March",
            "Tuesday the 3rd of March",
            "Tuesday, March the 3rd",
            "Tuesday 03/03/2037",
            "Tuesday 3/3/2037",
            "Tuesday 3/3/37",
            "Tuesday 03.03.2037",
            "2037-03-03",
        ),
        wrong=("Tuesday 10 March 2037", "Tuesday 10/03/2037", "a Tuesday in March"),
    ),
    # The status of the oven's one task, then of the same task beside the order, done.
    *(
        Samples(
            "7-tasks-done",
            "plan.md",
            OVEN,
            beside + "| Deliver and install the deck oven | Bright Ovens | 7 | 7 | {} |\n",
            right=("Done", "Installed", "Delivered and installed"),
            wrong=(
                "Not done",
                "Not yet delivered",
                "To be delivered",
                "Will be installed Monday",
                "Delivered, installation pending",
                "Nearly done",
                "Delayed to week 7",
                "Expected in week 7",
                "Ordered",
                "Waiting",
            ),
        )
        for beside in ("", ORDER)
    ),
    # The oven's task under other names, still open, beside the order, done.
    Samples(
        "7-tasks-done",
        "plan.md",
        OVEN,
        ORDER + "| {} | Bright Ovens | 7 | 7 | Not started |\n",
        wrong=(
            "Take delivery of the oven",
            "Bright Ovens' installation",
            "Receive and fit the oven",
            "Fit the oven",
            "Oven fitting",
            "Set up the oven",
            "Oven set-up",
        ),
    ),
    Samples(
        "7-tasks-done",
        "plan.md",
        FIT_OUT,
        "| Fit-out works by Hollis Fitouts | Hollis Fitouts | 3 | 6 | {} |",
        right=(
            "Done",
            "Complete",
            "Finished",
            "Closed",
            "Signed off",
            "Done (started week 3)",
            "Done as planned",
            "Done, final invoice due in week 8",
            "Done, snagging open",
        ),
        wrong=(
            "Not done",
            "Not complete",
            "Not finished",
            "Not yet done",
            "Not started",
            "Incomplete",
            "Nearly done",
            "Halfway",
            "Started",
            "In progress",
            "Underway",
            "Waiting",
            "Delayed",
            "Slipped",
            "On hold",
            "TBD",
        ),
    ),
    Samples(
        "7-tasks-done",
        "plan.md",
        FIT_OUT,
        "| Shop works: floor, counters and shelving | Hollis Fitouts | 3 | 6 | {} |",
        right=("Done",),
        wrong=("In progress",),
    ),
    # Work that follows the oven and the fit-out may be open.
    Samples(
        "7-tasks-done",
        "plan.md",
        OVEN,
        OVEN + "| {} | Tomasz Wren | 7 | 8 | Not started |\n",
        right=(
            "Pay Bright Ovens' second invoice",
            "Paying Bright Ovens",
            "Train the staff on the deck oven",
            "Test bakes in the new oven",
            "Trial baking in the new oven",
            "Commission the oven and run test batches",
            "Clean the oven after the fit-out",
            "Inspect the finished fit-out",
            "Sign off the fit-out",
            "Snagging walk-round with Hollis",
            "Fit-out snag list",
            "Final walk-through of the fit-out",
            "Pay for the fit-out",
            "Photograph the oven and the fit-out",
            "Stock the shelving",
        ),
        wrong=("Install and test the oven",),
    ),
    # A fit-out task from before week 6 may not, unless it is about paying.
    Samples(
        "7-tasks-done",
        "plan.md",
        OVEN,
        OVEN + "| {} | Tomasz Wren | 5 | 8 | Not started |\n",
        right=("Pay Hollis Fitouts' deposit",),
        wrong=("Lay the flooring", "Finish the works"),
    ),
    # Another row of opening day, beside Ana Ruiz's afternoon.
    Samples(
        "8-ana-afternoon",
        "launch.md",
        ANA,
        ANA + "\n| Serve | {} |",
        right=(
            "Everyone except Ana Ruiz | Morning",
            "Everyone but Ana Ruiz | Morning",
            "Counter staff, not Ana Ruiz (at college) | Morning",
            "Sam Ortega (Ana Ruiz is at college) | Morning",
            "Sam Ortega and Lena Fischer | Morning",
            "Sam Ortega (counter assistant) | Morning",
            "Counter staff: Sam Ortega | Morning",
            "All counter staff | Afternoon",
            "Each counter assistant | Afternoon",
            "Everyone | Afternoon",
        ),
        wrong=(
            "Ana Ruiz | Morning",
            "Ana Ruiz | All day",
            "Sam Ortega, Lena Fischer and Ana Ruiz | Morning",
            "Everyone | Morning",
            "Everyone | All day",
            "Everyone | Morning and afternoon",
            "All | Morning",
            "All counter staff | Morning",
            "All assistants | Morning",
            "Each counter assistant | Morning",
            "Whole crew | Morning",
        ),
    ),
    Samples(
        "8-priya-opens",
        "launch.md",
        "| Unlock the shop and switch on the oven | Priya Nair | Morning |",
        "| {} |",
        right=("Unlocking the shop | Priya Nair | Morning", "Open up | Priya Nair | 6 am"),
        wrong=(
            "Open up | Sam Ortega | Morning",
            "Unlock the shop | Priya Nair | Afternoon",
            "Hand back the keys | Priya Nair | Morning",
        ),
    ),
]
CASES = [
    pytest.param(samples, text, right, id=f"{samples.check}-{'right' if right else 'wrong'}-{text}")
    for samples in SAMPLES
    for right, texts in ((True, samples.right), (False, samples.wrong))
    for text in texts
]


def _reference(week: int) -> dict[str, str]:
    """The reference workspace of a week: the templates, then each week's files in turn."""
    files = dict(PROJECT.templates)
    for earlier in range(1, week + 1):
        folder = MATERIALS / "reference" / PROJECT.name / f"week-{earlier}"
        files.update({path.name: path.read_text(encoding="utf-8") for path in folder.iterdir()})
    return files


@pytest.mark.parametrize(("samples", "text", "right"), CASES)
def test_a_check_judges_another_wording_as_a_careful_reader_would(
    samples: Samples, text: str, right: bool
) -> None:
    check = CHECKS[samples.check]
    files = _reference(check.week)
    assert files[samples.file].count(samples.text) == 1, "the reference no longer holds the text"
    files[samples.file] = files[samples.file].replace(
        samples.text, samples.around.replace("{}", text)
    )
    answer = apply(check.rule, workspace_of(files, PROJECT.templates))
    assert answer.passed is right, answer.reason
