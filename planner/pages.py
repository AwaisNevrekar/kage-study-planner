"""The Activities and Calendar tabs: their boxes, buttons and callbacks.

Activities and reminders are kept in the student's own browser (gr.BrowserState), so
they are still there after the page is closed, with no account and no server database.
Each callback is thin: check the state, call planner/tracker.py, format the output.
"""

import logging
from datetime import date

import gradio as gr

from planner import calendar_file, monthview, theme, tracker
from planner.feedback import status_error, status_ok, unchanged
from planner.validation import PlanInputError

logger = logging.getLogger("kage")

SAVED_ITEMS_MESSAGE = "Something went wrong. Your saved items are safe. Please try again."
# This word only scrambles the text saved in the browser. It protects nothing and does not
# need to: the lists never leave the student's own browser.
STORAGE_SECRET = "kage-study-planner"
NO_ACTIVITIES_NOTE = (
    "Nothing saved yet. Add the first thing you did, for example *Chemistry club, 2026-12-01*."
)
NO_REMINDERS_NOTE = (
    "No reminders yet. Add one, for example *Submit lab report, 2026-12-10, 16:00*."
)
ACTIVITIES_INTRO = (
    "Clubs, competitions, volunteering, certificates: note each one when it happens, "
    "so it is there when you need it for an application. It is saved in this browser."
)
CALENDAR_INTRO = (
    "Your exams, reminders and activities, month by month. A web page cannot ring when it "
    "is closed, so download the calendar file and your phone will remind you."
)


# ------------------------------------------------------------- what is shown


def activities_outputs(activities: list) -> tuple:
    """Return (empty-state note, activities table, Remove list) for the saved activities."""
    has_items = len(activities) > 0
    table = gr.update(value=tracker.activities_table(activities), visible=has_items)
    choices = gr.update(choices=tracker.item_labels(activities), value=None)
    return (gr.update(visible=not has_items), table, choices)


def reminders_outputs(reminders: list) -> tuple:
    """Return (empty-state note, reminders table, Remove list, calendar file)."""
    has_items = len(reminders) > 0
    table = gr.update(value=tracker.reminders_table(reminders, date.today()), visible=has_items)
    choices = gr.update(choices=tracker.item_labels(reminders), value=None)
    file_path = None
    if has_items:
        file_path = calendar_file.save_calendar(tracker.reminder_events(reminders), "reminders.ics")
    return (gr.update(visible=not has_items), table, choices, file_path)


def show_month(month: list, plan, reminders: list, activities: list) -> str:
    """Draw the month grid.

    Inputs: [year, month] from the app's state, the plan (or None), and the saved
    reminders and activities. Returns: the HTML of the calendar grid.
    """
    subjects = []
    if plan is not None:
        subjects = plan.subjects
    year, month_number = month
    marks = monthview.month_marks(year, month_number, subjects, reminders or [], activities or [])
    return monthview.month_html(year, month_number, marks, date.today())


# ------------------------------------------------------------------ callbacks


def load_saved(activities: list, reminders: list) -> tuple:
    """When the page opens: show what is saved in this browser and start on this month.

    Returns 8 values: the 3 activity outputs, the 4 reminder outputs, then [year, month].
    """
    today = date.today()
    return activities_outputs(activities or []) + reminders_outputs(reminders or []) + (
        [today.year, today.month],)


def save_activity(activities: list, title: str, date_text: str, note: str) -> tuple:
    """Save activity button: check the three boxes and add the activity.

    Returns 8 values: status, activities, note, table, Remove list, then the 3 boxes cleared.
    On an error only the status changes: the saved list and the typed text are kept.
    """
    try:
        updated = tracker.add_activity(activities or [], title, date_text, note)
    except PlanInputError as error:
        return (status_error(str(error)),) + unchanged(7)
    except Exception:
        logger.exception("Unexpected error in save_activity")
        return (status_error(SAVED_ITEMS_MESSAGE),) + unchanged(7)
    message = f'Saved "{title.strip()}". You have {len(updated)} saved.'
    return (status_ok(message), updated) + activities_outputs(updated) + ("", "", "")


def remove_activity(activities: list, label: str) -> tuple:
    """Remove activity button: take the chosen activity out of the saved list.

    Returns 5 values: status, activities, note, table, Remove list.
    """
    try:
        updated = tracker.remove_item(activities or [], label)
    except PlanInputError as error:
        return (status_error(str(error)),) + unchanged(4)
    except Exception:
        logger.exception("Unexpected error in remove_activity")
        return (status_error(SAVED_ITEMS_MESSAGE),) + unchanged(4)
    return (status_ok(f"Removed. You have {len(updated)} saved."), updated) + activities_outputs(updated)


def save_reminder(reminders: list, title: str, date_text: str, time_text: str) -> tuple:
    """Save reminder button: check the three boxes and add the reminder.

    Returns 9 values: status, reminders, note, table, Remove list, calendar file,
    then the 3 boxes cleared. On an error only the status changes.
    """
    try:
        updated = tracker.add_reminder(reminders or [], title, date_text, time_text)
    except PlanInputError as error:
        return (status_error(str(error)),) + unchanged(8)
    except Exception:
        logger.exception("Unexpected error in save_reminder")
        return (status_error(SAVED_ITEMS_MESSAGE),) + unchanged(8)
    message = f'Saved "{title.strip()}". Download the calendar file to be reminded on your phone.'
    return (status_ok(message), updated) + reminders_outputs(updated) + ("", "", "")


def remove_reminder(reminders: list, label: str) -> tuple:
    """Remove reminder button: take the chosen reminder out of the saved list.

    Returns 6 values: status, reminders, note, table, Remove list, calendar file.
    """
    try:
        updated = tracker.remove_item(reminders or [], label)
    except PlanInputError as error:
        return (status_error(str(error)),) + unchanged(5)
    except Exception:
        logger.exception("Unexpected error in remove_reminder")
        return (status_error(SAVED_ITEMS_MESSAGE),) + unchanged(5)
    return (status_ok(f"Removed. You have {len(updated)} saved."), updated) + reminders_outputs(updated)


def previous_month(month: list) -> list:
    """Previous month button: return [year, month] one month earlier."""
    return list(monthview.shift_month(month[0], month[1], -1))


def next_month(month: list) -> list:
    """Next month button: return [year, month] one month later."""
    return list(monthview.shift_month(month[0], month[1], 1))


# ----------------------------------------------------------------- the screen


def add_saved_state(parts: dict) -> None:
    """Create the three values these tabs remember.

    The two lists live in the browser, so they survive closing the page. The month
    being shown is ordinary state: it starts on today's month each time.
    """
    parts["activities"] = gr.BrowserState([], storage_key="kage-activities", secret=STORAGE_SECRET)
    parts["reminders"] = gr.BrowserState([], storage_key="kage-reminders", secret=STORAGE_SECRET)
    today = date.today()
    parts["month"] = gr.State([today.year, today.month])


def status_box(label: str, hint: str) -> gr.Textbox:
    """Return a read-only Status box with its own label, so each tab's box can be told apart."""
    return gr.Textbox(label=label, interactive=False, lines=2, elem_classes=["status"],
                      placeholder=hint)


def add_activities_tab(parts: dict) -> None:
    """The Activities tab: three boxes and a button on the left, the saved list on the right."""
    gr.HTML('<h1 class="page-title with-lede">What you have done</h1>')
    gr.Markdown(ACTIVITIES_INTRO, elem_classes=["page-lede"])
    with gr.Row(equal_height=False, elem_classes=["page-layout"]):
        with gr.Column(scale=5, min_width=320):
            parts["activity_title"] = gr.Textbox(label="What you did",
                                                 placeholder="e.g. Chemistry club")
            parts["activity_date"] = gr.Textbox(label="Activity date",
                                                placeholder="YYYY-MM-DD (blank = today)")
            parts["activity_note"] = gr.Textbox(label="Note (optional)",
                                                placeholder="e.g. Led the titration demo")
            parts["activity_button"] = gr.Button("Save activity", variant="primary",
                                                 icon=theme.icon_path("plus"))
            parts["activity_status"] = status_box("Activity status",
                                                  "Messages about your activities appear here.")
        with gr.Column(scale=7, min_width=320):
            parts["activities_note"] = gr.Markdown(NO_ACTIVITIES_NOTE, elem_classes=["subjects-note"])
            parts["activities_table"] = gr.Dataframe(label="Your activities", interactive=False,
                                                     visible=False, elem_classes=["kage-table"])
            parts["activity_choice"] = gr.Dropdown(label="Remove an activity", choices=[], value=None)
            parts["activity_remove"] = gr.Button("Remove activity", variant="secondary")


def add_reminder_inputs(parts: dict) -> None:
    """The left side of the Calendar tab: add a reminder, see them, remove one, download them."""
    parts["reminder_title"] = gr.Textbox(label="What to remember",
                                         placeholder="e.g. Submit lab report")
    with gr.Row():
        parts["reminder_date"] = gr.Textbox(label="Reminder date", placeholder="YYYY-MM-DD",
                                            min_width=160)
        parts["reminder_time"] = gr.Textbox(label="Reminder time (optional)", placeholder="HH:MM",
                                            min_width=160)
    parts["reminder_button"] = gr.Button("Save reminder", variant="primary",
                                         icon=theme.icon_path("plus"))
    parts["reminder_status"] = status_box("Reminder status",
                                          "Messages about your reminders appear here.")
    parts["reminders_note"] = gr.Markdown(NO_REMINDERS_NOTE, elem_classes=["subjects-note"])
    parts["reminders_table"] = gr.Dataframe(label="Coming up", interactive=False, visible=False,
                                            elem_classes=["kage-table"])
    parts["reminder_choice"] = gr.Dropdown(label="Remove a reminder", choices=[], value=None)
    parts["reminder_remove"] = gr.Button("Remove reminder", variant="secondary")
    parts["reminders_file"] = gr.File(label="Reminders for your phone calendar", interactive=False)


def add_calendar_tab(parts: dict) -> None:
    """The Calendar tab: reminders on the left, the month grid on the right."""
    gr.HTML('<h1 class="page-title with-lede">Reminders and calendar</h1>')
    gr.Markdown(CALENDAR_INTRO, elem_classes=["page-lede"])
    with gr.Row(equal_height=False, elem_classes=["page-layout"]):
        with gr.Column(scale=5, min_width=320):
            add_reminder_inputs(parts)
        with gr.Column(scale=7, min_width=320):
            with gr.Row():
                parts["previous_month"] = gr.Button("Previous month", variant="secondary",
                                                    min_width=140)
                parts["next_month"] = gr.Button("Next month", variant="secondary", min_width=140)
            parts["month_grid"] = gr.HTML(elem_id="month")


# ------------------------------------------------------------------- wiring


def connect_activities(parts: dict, month_inputs: list) -> None:
    """Connect the two Activities buttons (and the Enter key) to their callbacks."""
    shown = [parts["activities_note"], parts["activities_table"], parts["activity_choice"]]
    boxes = [parts["activity_title"], parts["activity_date"], parts["activity_note"]]
    save = parts["activity_button"]
    for trigger in (save.click, parts["activity_title"].submit, parts["activity_note"].submit):
        trigger(
            save_activity, [parts["activities"]] + boxes,
            [parts["activity_status"], parts["activities"]] + shown + boxes,
        ).then(show_month, month_inputs, parts["month_grid"])
    parts["activity_remove"].click(
        remove_activity, [parts["activities"], parts["activity_choice"]],
        [parts["activity_status"], parts["activities"]] + shown,
    ).then(show_month, month_inputs, parts["month_grid"])


def connect_reminders(parts: dict, month_inputs: list) -> None:
    """Connect the two Reminder buttons (and the Enter key) to their callbacks."""
    shown = [parts["reminders_note"], parts["reminders_table"], parts["reminder_choice"],
             parts["reminders_file"]]
    boxes = [parts["reminder_title"], parts["reminder_date"], parts["reminder_time"]]
    save = parts["reminder_button"]
    for trigger in (save.click, parts["reminder_title"].submit, parts["reminder_time"].submit):
        trigger(
            save_reminder, [parts["reminders"]] + boxes,
            [parts["reminder_status"], parts["reminders"]] + shown + boxes,
        ).then(show_month, month_inputs, parts["month_grid"])
    parts["reminder_remove"].click(
        remove_reminder, [parts["reminders"], parts["reminder_choice"]],
        [parts["reminder_status"], parts["reminders"]] + shown,
    ).then(show_month, month_inputs, parts["month_grid"])


def connect(parts: dict, demo: gr.Blocks, calendar_tab: gr.Tab) -> None:
    """Connect everything on the Activities and Calendar tabs.

    Inputs: the app's parts, the whole screen (for its page-load event) and the
    Calendar tab (so the grid is redrawn each time the tab is opened).
    """
    month_inputs = [parts["month"], parts["plan"], parts["reminders"], parts["activities"]]
    grid = parts["month_grid"]
    connect_activities(parts, month_inputs)
    connect_reminders(parts, month_inputs)
    parts["previous_month"].click(previous_month, parts["month"], parts["month"]).then(
        show_month, month_inputs, grid)
    parts["next_month"].click(next_month, parts["month"], parts["month"]).then(
        show_month, month_inputs, grid)
    # Opening the tab redraws the grid, so exams added in the Planner show up.
    calendar_tab.select(show_month, month_inputs, grid)
    loaded = [parts["activities_note"], parts["activities_table"], parts["activity_choice"],
              parts["reminders_note"], parts["reminders_table"], parts["reminder_choice"],
              parts["reminders_file"], parts["month"]]
    demo.load(load_saved, [parts["activities"], parts["reminders"]], loaded).then(
        show_month, month_inputs, grid)
