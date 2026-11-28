"""The three button callbacks of the Kage Study Planner.

Each callback is thin: check the state, call the plan class, format the output.
Each one returns a tuple of values in a fixed order, one value per Gradio output.
"""

import logging
import tempfile
from pathlib import Path

import gradio as gr
import pandas as pd

from planner import charts, formatting, validation
from planner.models import SmartStudyPlan
from planner.validation import PlanInputError

logger = logging.getLogger("kage")

UNEXPECTED_MESSAGE = (
    "Something went wrong while building your plan. Your subjects are safe — please try again."
)


def status_ok(message: str) -> dict:
    """Return a Status box update for a success message."""
    return gr.update(value=message, elem_classes=["status", "status-ok"])


def status_error(message: str) -> dict:
    """Return a Status box update for an error message (shown with the error style)."""
    return gr.update(value=message, elem_classes=["status", "status-error"])


def unchanged(count: int) -> tuple:
    """Return 'leave this output as it is' for a number of outputs."""
    return (gr.skip(),) * count


def subjects_outputs(plan: SmartStudyPlan) -> tuple:
    """Return (empty-state note, Subjects table). The note shows only when there are no subjects."""
    table = formatting.subjects_table(plan.subjects, plan.start_date)
    has_subjects = len(plan.subjects) > 0
    return (gr.update(visible=not has_subjects), gr.update(value=table, visible=has_subjects))


def cleared_plan_outputs() -> tuple:
    """Return values that empty the plan area and show the 'plan will appear here' note.

    Order: placeholder note, results area, summary, chart, daily schedule, download.
    """
    return (gr.update(visible=True), gr.update(visible=False), "", None, None, None)


def save_csv(schedule: pd.DataFrame) -> str:
    """Write the daily schedule to study_plan.csv in a new temporary folder.

    Input: the schedule. Returns: the path of the file, for the Download output.
    """
    folder = tempfile.mkdtemp(prefix="kage_")
    path = Path(folder) / "study_plan.csv"
    schedule.round(2).to_csv(path, date_format="%Y-%m-%d")
    return str(path)


def start_plan(hours_text: str, start_text: str) -> tuple:
    """Start plan button: check the two boxes and create a new, empty plan.

    Inputs: hours per day and start date, as typed.
    Returns 10 values: status, plan, subjects note, subjects table, then the 6 plan outputs.
    On an error only the status changes, so an existing plan is kept.
    """
    try:
        plan = SmartStudyPlan(hours_text, start_text)
    except PlanInputError as error:
        return (status_error(str(error)),) + unchanged(9)
    except Exception:
        logger.exception("Unexpected error in start_plan")
        return (status_error(UNEXPECTED_MESSAGE),) + unchanged(9)
    message = formatting.plan_started_message(plan.hours_per_day, plan.start_date)
    return (status_ok(message), plan) + subjects_outputs(plan) + cleared_plan_outputs()


def add_subject(plan, name: str, exam_text: str, difficulty: int) -> tuple:
    """Add subject button: check one subject and add it to the plan.

    Inputs: the plan from the app's state, then subject name, exam date and difficulty.
    Returns 12 values: status, plan, subjects note, subjects table, subject box,
    exam date box, then the 6 plan outputs.
    On an error only the status changes: the subjects and the typed inputs are kept.
    """
    try:
        validation.require_plan(plan)
        subject = plan.add_subject(name, exam_text, difficulty)
    except PlanInputError as error:
        return (status_error(str(error)),) + unchanged(11)
    except Exception:
        logger.exception("Unexpected error in add_subject")
        return (status_error(UNEXPECTED_MESSAGE),) + unchanged(11)
    message = formatting.subject_added_message(subject)
    # The two empty strings clear the Subject and Exam date boxes for the next subject.
    return (status_ok(message), plan) + subjects_outputs(plan) + ("", "") + cleared_plan_outputs()


def build_plan(plan) -> tuple:
    """Build my plan button: make the schedule, totals, chart and CSV file.

    Input: the plan from the app's state.
    Returns 7 values: status, placeholder note, results area, summary, chart,
    daily schedule, download. On an error the plan outputs are cleared.
    """
    try:
        validation.require_plan(plan)
        schedule = plan.build_schedule()
        totals = plan.totals(schedule)
        summary = formatting.summary_markdown(schedule, totals)
        figure = charts.plot_plan(schedule, plan.subjects)
        table = formatting.schedule_table(schedule)
        csv_path = save_csv(schedule)
    except PlanInputError as error:
        return (status_error(str(error)),) + cleared_plan_outputs()
    except Exception:
        logger.exception("Unexpected error in build_plan")
        return (status_error(UNEXPECTED_MESSAGE),) + cleared_plan_outputs()
    message = formatting.plan_ready_message(schedule)
    shown = (gr.update(visible=False), gr.update(visible=True))
    return (status_ok(message),) + shown + (summary, figure, table, csv_path)
