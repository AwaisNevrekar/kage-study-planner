"""Tests for study methods, the timetable, the comparison and the calendar file."""

import time as time_module
from datetime import date, datetime, time
from pathlib import Path

import pytest

from planner import app, calendar_file, formatting, sessions, validation
from planner.models import SmartStudyPlan, equal_split_totals
from planner.validation import PlanInputError

STATUS = 0
CHART = 4
COMPARISON = 7
TIMETABLE = 8
CALENDAR_FILE = 9
DAY_ONE = date(2026, 12, 1)
DAY_ONE_HOURS = [("Maths", 3.0), ("Physics", 1.0)]


def worked_example() -> SmartStudyPlan:
    """Return the worked example: 4 hours a day, Maths and Physics."""
    plan = SmartStudyPlan("4", "2026-12-01")
    plan.add_subject("Maths", "2026-12-05", 4)
    plan.add_subject("Physics", "2026-12-11", 2)
    return plan


def study_minutes(day: list) -> int:
    """Add up the minutes of every session that is not a break."""
    total = 0
    for session in day:
        if session["what"] != sessions.BREAK:
            total += int((session["end"] - session["start"]).total_seconds() // 60)
    return total


def test_study_blocks_split_minutes_into_sessions():
    assert sessions.study_blocks(160, 50) == [50, 50, 50, 10]
    assert sessions.study_blocks(25, 25) == [25]
    assert sessions.study_blocks(160, 0) == [160]


def test_pomodoro_timetable_for_day_one():
    day = sessions.day_sessions(DAY_ONE, DAY_ONE_HOURS, time(16, 0), "Pomodoro")
    table = sessions.sessions_table(day)
    assert list(table.iloc[0]) == ["16:00", "16:25", "Maths"]
    assert list(table.iloc[1]) == ["16:25", "16:30", "Break"]
    assert list(table.iloc[-1]) == ["20:40", "20:50", "Physics"]
    # Breaks are added on top: the study time is still exactly the 4 hours of the plan.
    assert study_minutes(day) == 240


@pytest.mark.parametrize("method", ["Pomodoro", "Long focus", "No breaks"])
def test_every_method_keeps_the_study_time_and_never_ends_on_a_break(method):
    day = sessions.day_sessions(DAY_ONE, DAY_ONE_HOURS, time(9, 0), method)
    assert study_minutes(day) == 240
    assert day[-1]["what"] != sessions.BREAK


def test_no_breaks_gives_one_block_per_subject_nearest_exam_first():
    day = sessions.day_sessions(DAY_ONE, DAY_ONE_HOURS, time(16, 0), "No breaks")
    table = sessions.sessions_table(day)
    assert table.values.tolist() == [["16:00", "19:00", "Maths"], ["19:00", "20:00", "Physics"]]


def test_boundary_a_day_may_end_at_2359_but_not_at_midnight():
    four_hours = [("Maths", 4.0)]
    day = sessions.day_sessions(DAY_ONE, four_hours, time(19, 59), "No breaks")
    assert day[-1]["end"] == datetime(2026, 12, 1, 23, 59)
    with pytest.raises(PlanInputError) as error:
        sessions.day_sessions(DAY_ONE, four_hours, time(20, 0), "No breaks")
    assert str(error.value) == sessions.PAST_MIDNIGHT_MESSAGE


def test_a_subject_whose_exam_has_passed_is_not_in_the_day():
    plan = worked_example()
    all_days = sessions.plan_sessions(plan.build_schedule(), plan.subjects, time(9, 0), "No breaks")
    assert len(all_days) == 10
    # 5 December is the Maths exam, so that day is Physics only.
    assert sessions.sessions_table(all_days[4]).values.tolist() == [["09:00", "13:00", "Physics"]]


def test_clock_time_is_read_or_rejected_with_a_clear_message():
    assert validation.parse_clock_time("16:00", "09:00") == time(16, 0)
    assert validation.parse_clock_time("  ", "09:00") == time(9, 0)
    for wrong in ("4pm", "25:00", "16.00"):
        with pytest.raises(PlanInputError) as error:
            validation.parse_clock_time(wrong, "09:00")
        assert str(error.value) == "Use the time format HH:MM, for example 16:00."


def test_unknown_study_method_is_rejected():
    with pytest.raises(PlanInputError) as error:
        validation.check_method("Nap", list(sessions.METHODS))
    assert str(error.value) == "Choose a study method from the list."


def test_equal_split_comparison_for_the_worked_example():
    plan = worked_example()
    totals = plan.totals(plan.build_schedule())
    equal = equal_split_totals(plan)
    assert equal["Maths"] == pytest.approx(8.0, abs=0.01)
    assert equal["Physics"] == pytest.approx(32.0, abs=0.01)
    lines = formatting.comparison_markdown(totals, equal).split("\n")
    assert lines[1] == "- **Maths**: 3.67 h more (8.00 h with an equal split, 11.67 h here)"
    assert lines[2] == "- **Physics**: 3.67 h less (32.00 h with an equal split, 28.33 h here)"


def test_comparison_with_one_subject():
    plan = SmartStudyPlan("2", "2026-12-01")
    plan.add_subject("Maths", "2026-12-05", 3)
    totals = plan.totals(plan.build_schedule())
    text = formatting.comparison_markdown(totals, equal_split_totals(plan))
    assert text == "With one subject, every hour goes to it."


def test_build_plan_returns_the_timetable_comparison_and_calendar_file():
    outputs = app.build_plan(worked_example(), "16:00", "Pomodoro")
    assert outputs[STATUS]["value"] == "Your plan is ready: 10 study days, 40.00 h in total."
    assert outputs[COMPARISON].startswith("Compared with dividing your hours equally:")
    assert outputs[TIMETABLE]["label"] == "Timetable for Tue 01 Dec 2026"
    assert list(outputs[TIMETABLE]["value"].columns) == ["Start", "End", "What"]
    text = Path(outputs[CALENDAR_FILE]).read_bytes().decode("utf-8")
    assert Path(outputs[CALENDAR_FILE]).name == "study_plan.ics"
    # Days 1 to 4 have two subjects, days 5 to 10 have one: 4 x 2 + 6 = 14 events.
    assert text.count("BEGIN:VEVENT") == 14
    assert "DTSTART:20261201T160000\r\n" in text
    assert "SUMMARY:Study Maths\r\n" in text
    assert "TRIGGER:-PT10M\r\n" in text
    assert text.endswith("END:VCALENDAR\r\n")


def test_invalid_start_time_then_a_corrected_retry():
    plan = worked_example()
    outputs = app.build_plan(plan, "4pm", "Pomodoro")
    assert outputs[STATUS]["value"] == "Use the time format HH:MM, for example 16:00."
    assert "status-error" in outputs[STATUS]["elem_classes"]
    assert outputs[CHART] is None
    assert outputs[CALENDAR_FILE] is None
    # The plan itself is untouched, so the same click works after the correction.
    assert len(plan.subjects) == 2
    outputs = app.build_plan(plan, "16:00", "Pomodoro")
    assert outputs[STATUS]["value"] == "Your plan is ready: 10 study days, 40.00 h in total."


def test_a_day_that_runs_past_midnight_is_explained():
    outputs = app.build_plan(worked_example(), "22:00", "Pomodoro")
    assert outputs[STATUS]["value"] == sessions.PAST_MIDNIGHT_MESSAGE
    assert outputs[TIMETABLE] is None


def test_blank_start_time_means_nine_in_the_morning():
    outputs = app.build_plan(worked_example(), "", "No breaks")
    assert list(outputs[TIMETABLE]["value"].iloc[0]) == ["09:00", "12:00", "Maths"]


def best_seconds(function, argument) -> float:
    """Run a function five times and return the quickest time, in seconds."""
    best = 60.0
    for _ in range(5):
        started = time_module.perf_counter()
        function(argument)
        best = min(best, time_module.perf_counter() - started)
    return best


def test_calendar_file_time_grows_in_step_with_the_number_of_events():
    event = {"title": "Study Maths", "start": datetime(2026, 12, 1, 16, 0),
             "end": datetime(2026, 12, 1, 19, 0), "note": "Method: Pomodoro."}
    small = best_seconds(calendar_file.calendar_text, [event] * 2000)
    large = best_seconds(calendar_file.calendar_text, [event] * 8000)
    # Four times the events should take about four times as long. Building a new list for
    # every event (a mistake this code once had) takes about sixteen times as long.
    assert large < small * 9


def test_calendar_text_escapes_punctuation():
    assert calendar_file.escape_text("Maths, part 1; revise") == "Maths\\, part 1\\; revise"


def test_all_day_event_rings_at_nine_that_morning():
    event = {"title": "Submit lab report", "start": date(2026, 12, 10), "note": ""}
    lines = calendar_file.event_lines(event, 0, "20261129T120000Z")
    assert "DTSTART;VALUE=DATE:20261210" in lines
    assert "DTEND;VALUE=DATE:20261211" in lines
    assert "TRIGGER:PT9H" in lines


def test_timed_reminder_gets_a_half_hour_slot_and_an_alarm():
    event = {"title": "Call tutor", "start": datetime(2026, 12, 10, 16, 0), "note": ""}
    lines = calendar_file.event_lines(event, 0, "20261129T120000Z")
    assert "DTSTART:20261210T160000" in lines
    assert "DTEND:20261210T163000" in lines
    assert "TRIGGER:-PT10M" in lines
