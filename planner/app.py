"""The three button callbacks of the Kage Study Planner.

Each callback is thin: check the state, call the plan class, format the output.
Each one returns a tuple of values in a fixed order, one value per Gradio output.
"""

import logging
import tempfile
from pathlib import Path

import gradio as gr
import pandas as pd

from planner import calendar_file, charts, formatting, landing, pages, sessions, theme, validation
from planner.feedback import status_error, status_ok, unchanged
from planner.models import SmartStudyPlan, equal_split_totals
from planner.validation import PlanInputError

logger = logging.getLogger("kage")

UNEXPECTED_MESSAGE = (
    "Something went wrong while building your plan. Your subjects are safe. Please try again."
)

APP_TITLE = "Kage Study Planner"
# The toggle is plain HTML; static/app.js makes it work (system setting by default, choice saved).
HEADER_HTML = """
<header class="kage-header">
  <div class="topbar">
    <span class="brand">Kage</span>
    <button type="button" class="theme-toggle" aria-label="Switch to dark mode" aria-pressed="false">
      <svg class="icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75"
           stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <circle cx="12" cy="12" r="4"/>
        <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/>
      </svg>
      <svg class="icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75"
           stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>
      </svg>
    </button>
  </div>
</header>
"""
PLANNER_TITLE_HTML = '<h1 class="page-title">Plan your exams</h1>'
HOW_IT_WORKS = """
## How your time is shared

1. **Harder subjects get more time.** Each subject's share of the day follows its difficulty (1 to 5).
2. **The next exam gets a boost.** In the last 7 days before an exam, that subject counts 1.5 times.
3. **A subject stops the day before its exam.** Its time then goes to the subjects that are left.

Every day adds up to the hours you entered, so nothing is lost or added.

## Try this example

| Step | Type | Click |
|---|---|---|
| 1 | Hours `4`, start date `2026-12-01` | Start plan |
| 2 | `Maths`, `2026-12-05`, difficulty 4 | Add subject |
| 3 | `Physics`, `2026-12-11`, difficulty 2 | Add subject |
| 4 | | Build my plan |

You should see Maths 11.67 h, Physics 28.33 h and a total of 40.00 h.
"""
NO_SUBJECTS_NOTE = (
    "No subjects yet. Add your first exam, for example *Physics, 2026-12-11, difficulty 3*."
)
PLAN_NOTE_HTML = """
<div class="plan-note-inner">
  <p class="plan-note-title">Your plan will appear here.</p>
  <p>Start by telling us how many hours a day you can study.</p>
</div>
"""
CHART_CAPTION = (
    "Each bar is one day. Taller sections are where most of your time goes. "
    "Dashed lines mark exam days."
)
# On a phone the plan is below the inputs, so the page scrolls to it after building.
SHOW_PLAN_JS = """
() => {
  const results = document.getElementById("results");
  const built = results && results.offsetParent !== null;
  const target = document.getElementById(built ? "summary" : "status");
  const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (target && window.innerWidth < 820) {
    target.scrollIntoView({behavior: calm ? "auto" : "smooth", block: "start"});
  }
}
"""
# After Start plan or Add subject, make sure the Status message is on screen.
SHOW_STATUS_JS = """
() => {
  const status = document.getElementById("status");
  if (!status) { return; }
  const box = status.getBoundingClientRect();
  const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (box.top < 0 || box.bottom > window.innerHeight) {
    status.scrollIntoView({behavior: calm ? "auto" : "smooth", block: "center"});
  }
}
"""


def subjects_outputs(plan: SmartStudyPlan) -> tuple:
    """Return (empty-state note, Subjects table). The note shows only when there are no subjects."""
    table = formatting.subjects_table(plan.subjects, plan.start_date)
    has_subjects = len(plan.subjects) > 0
    return (gr.update(visible=not has_subjects), gr.update(value=table, visible=has_subjects))


def cleared_plan_outputs() -> tuple:
    """Return values that empty the plan area and show the 'plan will appear here' note.

    Order: placeholder note, results area, summary, chart, daily schedule, download,
    comparison, timetable, calendar file.
    """
    note = gr.update(visible=True, elem_classes=["plan-note"])
    return (note, gr.update(visible=False), "", None, None, None, "", None, None)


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
    Returns 13 values: status, plan, subjects note, subjects table, then the 9 plan outputs.
    On an error only the status changes, so an existing plan is kept.
    """
    try:
        plan = SmartStudyPlan(hours_text, start_text)
    except PlanInputError as error:
        return (status_error(str(error)),) + unchanged(12)
    except Exception:
        logger.exception("Unexpected error in start_plan")
        return (status_error(UNEXPECTED_MESSAGE),) + unchanged(12)
    message = formatting.plan_started_message(plan.hours_per_day, plan.start_date)
    return (status_ok(message), plan) + subjects_outputs(plan) + cleared_plan_outputs()


def add_subject(plan, name: str, exam_text: str, difficulty: int) -> tuple:
    """Add subject button: check one subject and add it to the plan.

    Inputs: the plan from the app's state, then subject name, exam date and difficulty.
    Returns 15 values: status, plan, subjects note, subjects table, subject box,
    exam date box, then the 9 plan outputs.
    On an error only the status changes: the subjects and the typed inputs are kept.
    """
    try:
        validation.require_plan(plan)
        subject = plan.add_subject(name, exam_text, difficulty)
    except PlanInputError as error:
        return (status_error(str(error)),) + unchanged(14)
    except Exception:
        logger.exception("Unexpected error in add_subject")
        return (status_error(UNEXPECTED_MESSAGE),) + unchanged(14)
    message = formatting.subject_added_message(subject)
    # The two empty strings clear the Subject and Exam date boxes for the next subject.
    return (status_ok(message), plan) + subjects_outputs(plan) + ("", "") + cleared_plan_outputs()


def timetable_outputs(plan, schedule, start_time_text: str, method: str) -> tuple:
    """Make the day-one timetable and the calendar file for the whole plan.

    Inputs: the plan, its schedule, the start time as typed and the study method.
    Returns: (timetable update, path of the calendar file).
    """
    start_time = validation.parse_clock_time(start_time_text, sessions.DEFAULT_START_TIME)
    validation.check_method(method, list(sessions.METHODS))
    all_days = sessions.plan_sessions(schedule, plan.subjects, start_time, method)
    first_day = formatting.format_date(plan.start_date)
    timetable = gr.update(value=sessions.sessions_table(all_days[0]),
                          label=f"Timetable for {first_day}")
    events = sessions.plan_events(all_days, method)
    return (timetable, calendar_file.save_calendar(events, "study_plan.ics"))


def build_plan(plan, start_time_text: str = "", method: str = sessions.DEFAULT_METHOD) -> tuple:
    """Build my plan button: make the schedule, totals, chart, timetable and files.

    Inputs: the plan from the app's state, the start time as typed, the study method.
    Returns 10 values: status, placeholder note, results area, summary, chart,
    daily schedule, download, comparison, timetable, calendar file.
    On an error the plan outputs are cleared.
    """
    try:
        validation.require_plan(plan)
        schedule = plan.build_schedule()
        totals = plan.totals(schedule)
        summary = formatting.summary_markdown(schedule, totals)
        figure = charts.plot_plan(schedule, plan.subjects)
        table = formatting.schedule_table(schedule)
        csv_path = save_csv(schedule)
        comparison = formatting.comparison_markdown(totals, equal_split_totals(plan))
        extras = timetable_outputs(plan, schedule, start_time_text, method)
    except PlanInputError as error:
        return (status_error(str(error)),) + cleared_plan_outputs()
    except Exception:
        logger.exception("Unexpected error in build_plan")
        return (status_error(UNEXPECTED_MESSAGE),) + cleared_plan_outputs()
    message = formatting.plan_ready_message(schedule)
    shown = (gr.update(visible=False), gr.update(visible=True))
    return (status_ok(message),) + shown + (summary, figure, table, csv_path, comparison) + extras


# ----------------------------------------------------------------- the screen


def step_heading(number: int, title: str) -> str:
    """Return the HTML for a step heading: a numbered badge, then the title."""
    return f'<h2 class="step"><span class="step-num">{number}</span>{title}</h2>'


def add_time_inputs(parts: dict) -> None:
    """Step 1: hours, start date, start time, study method and the Start plan button."""
    gr.HTML(step_heading(1, "Your time"))
    with gr.Row():
        parts["hours"] = gr.Textbox(label="Hours you can study each day", placeholder="e.g. 3",
                                    min_width=200)
        parts["start"] = gr.Textbox(label="Start date", min_width=200,
                                    placeholder="YYYY-MM-DD (blank = today)")
    # These two are read when Build my plan is clicked, to make the timetable.
    parts["start_time"] = gr.Textbox(label="Time you start studying each day",
                                     placeholder="HH:MM (blank = 09:00)")
    parts["method"] = gr.Radio(choices=sessions.METHOD_CHOICES, value=sessions.DEFAULT_METHOD,
                               label="How do you like to study?", elem_id="method")
    parts["start_button"] = gr.Button("Start plan", variant="secondary",
                                      icon=theme.icon_path("play"))


def add_exam_inputs(parts: dict) -> None:
    """Step 2: the Subject, Exam date and Difficulty inputs and the Add subject button."""
    gr.HTML(step_heading(2, "Your exams"))
    with gr.Row():
        parts["subject"] = gr.Textbox(label="Subject", placeholder="e.g. Physics", min_width=200)
        parts["exam"] = gr.Textbox(label="Exam date", placeholder="YYYY-MM-DD", min_width=200)
    parts["difficulty"] = gr.Radio(choices=[1, 2, 3, 4, 5], value=3,
                                   label="How hard does it feel?", info="1 = easy · 5 = hard")
    parts["add_button"] = gr.Button("Add subject", variant="secondary",
                                    icon=theme.icon_path("plus"))


def add_status_and_subjects(parts: dict) -> None:
    """The Status box, the Subjects table with its empty note, and the Build my plan button."""
    parts["status"] = gr.Textbox(label="Status", interactive=False, lines=2, elem_id="status",
                                 elem_classes=["status"],
                                 placeholder="Messages about your plan appear here.")
    parts["subjects_note"] = gr.Markdown(NO_SUBJECTS_NOTE, elem_classes=["subjects-note"])
    parts["subjects_table"] = gr.Dataframe(label="Subjects", interactive=False, visible=False,
                                           elem_classes=["kage-table"])
    parts["build_button"] = gr.Button("Build my plan", variant="primary",
                                      icon=theme.icon_path("calendar-check"))


def add_plan_outputs(parts: dict) -> None:
    """Step 3: the placeholder note, then every output of the plan."""
    gr.HTML(step_heading(3, "Your plan"))
    parts["plan_note"] = gr.HTML(PLAN_NOTE_HTML, elem_classes=["plan-note"])
    with gr.Column(visible=False, elem_id="results") as results:
        parts["summary"] = gr.Markdown(elem_id="summary")
        parts["comparison"] = gr.Markdown(elem_id="comparison")
        parts["timetable"] = gr.Dataframe(label="Timetable", interactive=False,
                                          elem_classes=["kage-table"], elem_id="timetable")
        parts["chart"] = gr.Plot(label="Plan chart", show_label=False, elem_id="chart")
        gr.Markdown(CHART_CAPTION, elem_classes=["caption"])
        parts["schedule"] = gr.Dataframe(label="Daily schedule", interactive=False,
                                         elem_classes=["kage-table"])
        parts["download"] = gr.File(label="Download", interactive=False)
        parts["calendar_file"] = gr.File(label="Calendar file for your phone", interactive=False,
                                         elem_id="calendar-file")
    parts["results"] = results


def lock_button() -> dict:
    """Disable a button while its callback is running."""
    return gr.update(interactive=False)


def unlock_button() -> dict:
    """Enable a button again when its callback has finished."""
    return gr.update(interactive=True)


def show_building() -> tuple:
    """Put the Build my plan button and the plan area into their loading state."""
    button = gr.update(value="Building your plan…", interactive=False)
    return (button, gr.update(elem_classes=["plan-note", "loading"]))


def finish_building() -> dict:
    """Give the Build my plan button its normal label back."""
    return gr.update(value="Build my plan", interactive=True)


def connect_buttons(parts: dict) -> None:
    """Connect each button (and the Enter key in its boxes) to its callback."""
    plan_area = [parts["plan_note"], parts["results"], parts["summary"], parts["chart"],
                 parts["schedule"], parts["download"], parts["comparison"], parts["timetable"],
                 parts["calendar_file"]]
    subjects_area = [parts["subjects_note"], parts["subjects_table"]]
    start, add, build = parts["start_button"], parts["add_button"], parts["build_button"]

    for trigger in (start.click, parts["hours"].submit, parts["start"].submit):
        trigger(lock_button, None, start).then(
            start_plan, [parts["hours"], parts["start"]],
            [parts["status"], parts["plan"]] + subjects_area + plan_area,
        ).then(unlock_button, None, start).then(None, None, None, js=SHOW_STATUS_JS)

    for trigger in (add.click, parts["subject"].submit, parts["exam"].submit):
        trigger(lock_button, None, add).then(
            add_subject, [parts["plan"], parts["subject"], parts["exam"], parts["difficulty"]],
            [parts["status"], parts["plan"]] + subjects_area
            + [parts["subject"], parts["exam"]] + plan_area,
        ).then(unlock_button, None, add).then(None, None, None, js=SHOW_STATUS_JS)

    build.click(show_building, None, [build, parts["plan_note"]]).then(
        build_plan, [parts["plan"], parts["start_time"], parts["method"]],
        [parts["status"]] + plan_area, show_progress="minimal",
    ).then(finish_building, None, build).then(None, None, None, js=SHOW_PLAN_JS)


def build_demo() -> gr.Blocks:
    """Build the whole screen: Home, Planner, Calendar, Activities and How it works."""
    with gr.Blocks(title=APP_TITLE) as demo:
        # gr.State keeps one plan per browser session. It is None until Start plan is clicked.
        parts = {"plan": gr.State(None)}
        pages.add_saved_state(parts)
        # The name and the theme switch are laid over the tab bar by the stylesheet.
        gr.HTML(HEADER_HTML, elem_id="topbar-block")
        # Home is the landing page. Its links open the Planner tab (see static/app.js).
        with gr.Tab("Home"):
            gr.HTML(landing.landing_html())
        with gr.Tab("Planner"):
            gr.HTML(PLANNER_TITLE_HTML)
            # Inputs on the left, the plan on the right; they stack on a phone.
            with gr.Row(equal_height=False, elem_id="layout"):
                with gr.Column(scale=5, min_width=320, elem_id="inputs"):
                    add_time_inputs(parts)
                    add_exam_inputs(parts)
                    add_status_and_subjects(parts)
                with gr.Column(scale=7, min_width=320, elem_id="plan"):
                    add_plan_outputs(parts)
        with gr.Tab("Calendar") as calendar_tab:
            pages.add_calendar_tab(parts)
        with gr.Tab("Activities"):
            pages.add_activities_tab(parts)
        with gr.Tab("How it works"):
            gr.Markdown(HOW_IT_WORKS, elem_classes=["guide"])
        connect_buttons(parts)
        pages.connect(parts, demo, calendar_tab)
    return demo


def launch_options() -> dict:
    """Return the look-and-feel settings that Gradio 6 takes in launch().

    Use it as: demo.launch(**launch_options())
    """
    return {
        "theme": theme.build_theme(),
        "css": theme.load_css(),
        "js": theme.load_js(),
        "favicon_path": theme.favicon_path(),
        "allowed_paths": [str(theme.STATIC)],
        # An empty list hides Gradio's own footer links, which the user does not need.
        "footer_links": [],
        # An address that does not exist gets the app's own page-not-found page.
        "app_kwargs": {"exception_handlers": {404: landing.not_found}},
    }
