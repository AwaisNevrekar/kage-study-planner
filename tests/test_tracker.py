"""Tests for activities, reminders, the month grid and the two new tabs."""

from datetime import date, datetime
from pathlib import Path

import gradio as gr
import pytest

from planner import monthview, pages, tracker
from planner.models import SmartStudyPlan
from planner.validation import PlanInputError

NO_CHANGE = gr.skip()
STATUS = 0
SAVED = 1
TODAY = date(2026, 12, 1)
CLUB = {"title": "Chemistry club", "date": "2026-12-01", "note": "Led the demo"}
REPORT = {"title": "Submit lab report", "date": "2026-12-10", "time": "16:00"}


def error_text(function, *arguments) -> str:
    """Call a function that should raise PlanInputError and return its message."""
    with pytest.raises(PlanInputError) as error:
        function(*arguments)
    return str(error.value)


# ----------------------------------------------------------------- activities


def test_remove_item_takes_out_only_the_first_match():
    saved = [CLUB, dict(CLUB), {"title": "Debate", "date": "2026-11-20", "note": ""}]
    updated = tracker.remove_item(saved, "Tue 01 Dec 2026 · Chemistry club")
    assert len(saved) == 3
    assert [item["title"] for item in updated] == ["Chemistry club", "Debate"]


def test_remove_with_nothing_chosen_is_explained():
    assert error_text(tracker.remove_item, [CLUB], None) == (
        "Choose the one to remove from the list first.")


# ------------------------------------------------------------------ reminders


def test_add_reminder_sorts_soonest_first_by_date_then_time():
    saved = tracker.add_reminder([REPORT], "Print notes", "2026-12-10", "09:30")
    saved = tracker.add_reminder(saved, "Buy calculator", "2026-12-04", "")
    assert [item["title"] for item in saved] == ["Buy calculator", "Print notes", "Submit lab report"]
    assert saved[0]["time"] == ""


def test_reminder_checks_and_messages():
    assert error_text(tracker.add_reminder, [], "", "2026-12-10", "") == (
        "Type what to remember, for example Submit lab report.")
    assert error_text(tracker.add_reminder, [], "Report", "", "") == (
        "Enter the date of the reminder, for example 2026-12-10.")
    assert error_text(tracker.add_reminder, [], "Report", "10 Dec", "") == (
        "Use the date format YYYY-MM-DD, for example 2026-12-10.")
    assert error_text(tracker.add_reminder, [], "Report", "2026-12-10", "4pm") == (
        "Use the time format HH:MM, for example 16:00.")


@pytest.mark.parametrize("day, words", [
    (date(2026, 11, 29), "Overdue by 2 days"),
    (date(2026, 11, 30), "Overdue by 1 day"),
    (date(2026, 12, 1), "Today"),
    (date(2026, 12, 2), "Tomorrow"),
    (date(2026, 12, 6), "In 5 days"),
])
def test_when_text_says_how_far_away_a_day_is(day, words):
    assert tracker.when_text(day, TODAY) == words


def test_reminders_table_puts_when_first_and_adds_the_time_to_the_date():
    all_day = {"title": "Buy calculator", "date": "2026-12-04", "time": ""}
    table = tracker.reminders_table([all_day, REPORT], TODAY)
    assert list(table.columns) == ["When", "Reminder", "Date"]
    assert list(table.iloc[0]) == ["In 3 days", "Buy calculator", "Fri 04 Dec 2026"]
    assert list(table.iloc[1]) == ["In 9 days", "Submit lab report", "Thu 10 Dec 2026, 16:00"]


def test_reminder_events_have_a_time_only_when_one_was_given():
    all_day = {"title": "Buy calculator", "date": "2026-12-04", "time": ""}
    events = tracker.reminder_events([all_day, REPORT])
    assert events[0]["start"] == date(2026, 12, 4)
    assert events[1]["start"] == datetime(2026, 12, 10, 16, 0)


# ----------------------------------------------------------------- month grid


def test_shift_month_crosses_the_year_in_both_directions():
    assert monthview.shift_month(2026, 12, 1) == (2027, 1)
    assert monthview.shift_month(2027, 1, -1) == (2026, 12)
    assert monthview.shift_month(2026, 6, 1) == (2026, 7)


def test_month_marks_collects_exams_reminders_and_activities_of_that_month():
    plan = SmartStudyPlan("4", "2026-12-01")
    plan.add_subject("Maths", "2026-12-05", 4)
    other_month = {"title": "Old club", "date": "2026-11-20", "note": ""}
    marks = monthview.month_marks(2026, 12, plan.subjects, [REPORT], [CLUB, other_month])
    assert marks == {5: ["Exam: Maths"], 10: ["Reminder 16:00: Submit lab report"],
                     1: ["Done: Chemistry club"]}


def test_month_html_is_a_full_grid_with_today_marked_in_words():
    page = monthview.month_html(2026, 12, {5: ["Exam: Maths"]}, TODAY)
    assert "<caption>December 2026</caption>" in page
    # December 2026 starts on a Tuesday and needs 5 weeks: 35 squares, 4 of them empty.
    assert page.count("<td") == 35
    assert page.count('class="pad"') == 4
    assert '<span class="day-num today">1<span class="sr-only"> (today)</span></span>' in page
    assert "<li>Exam: Maths</li>" in page


def test_month_html_limits_a_busy_day_and_escapes_what_was_typed():
    lines = ["Done: <b>one</b>", "Done: two", "Done: three", "Done: four"]
    page = monthview.month_html(2026, 12, {3: lines}, TODAY)
    assert "&lt;b&gt;one&lt;/b&gt;" in page
    assert "<b>one</b>" not in page
    assert "<li>and 1 more</li>" in page
    assert "Done: four" not in page


# ------------------------------------------------------------------ callbacks


def test_save_reminder_makes_a_calendar_file_for_the_phone():
    outputs = pages.save_reminder([], "Submit lab report", "2026-12-10", "16:00")
    assert len(outputs[SAVED]) == 1
    file_path = Path(outputs[5])
    assert file_path.name == "reminders.ics"
    text = file_path.read_bytes().decode("utf-8")
    assert "SUMMARY:Submit lab report\r\n" in text
    assert "DTSTART:20261210T160000\r\n" in text


def test_month_buttons_and_grid_without_a_plan():
    assert pages.next_month([2026, 12]) == [2027, 1]
    assert pages.previous_month([2027, 1]) == [2026, 12]
    grid = pages.show_month([2026, 12], None, [REPORT])
    assert "Reminder 16:00: Submit lab report" in grid


def test_load_saved_shows_the_reminders_and_starts_on_this_month():
    outputs = pages.load_saved([REPORT])
    assert len(outputs) == 5
    assert list(outputs[1]["value"]["Reminder"]) == ["Submit lab report"]
    assert outputs[4] == [date.today().year, date.today().month]
