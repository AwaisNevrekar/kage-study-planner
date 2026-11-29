"""Tests for the three button callbacks in planner/app.py (cases T7 to T11)."""

import time

import gradio as gr
import pandas as pd
import pytest
from matplotlib.figure import Figure

from planner import app
from planner.models import SmartStudyPlan

# Positions in the tuples the callbacks return.
STATUS = 0
PLAN = 1
SUBJECTS_TABLE = 3
SUBJECT_BOX = 4
EXAM_BOX = 5
# build_plan: status, note, results, summary, chart, schedule, download
SUMMARY = 3
CHART = 4
SCHEDULE = 5
DOWNLOAD = 6

NO_CHANGE = gr.skip()


def status_text(outputs: tuple) -> str:
    """Return the message a callback put in the Status box."""
    return outputs[STATUS]["value"]


def is_error(outputs: tuple) -> bool:
    """Return True if a callback styled the Status box as an error."""
    return "status-error" in outputs[STATUS]["elem_classes"]


def started_plan(hours: str = "4") -> SmartStudyPlan:
    """Click Start plan with valid values and return the plan that goes into state."""
    return app.start_plan(hours, "2026-12-01")[PLAN]


def test_t7_invalid_hours_then_retry():
    state = None
    outputs = app.start_plan("three", "2026-12-01")
    assert status_text(outputs) == (
        'Hours per day must be a number, like 3 or 2.5. You typed "three".'
    )
    assert is_error(outputs)
    # Every other output says "no change", so the state still holds no plan.
    assert all(value == NO_CHANGE for value in outputs[1:])
    assert state is None

    outputs = app.start_plan("3", "2026-12-01")
    state = outputs[PLAN]
    assert status_text(outputs) == "Plan started: 3.00 h a day from Tue 01 Dec 2026."
    assert not is_error(outputs)
    assert isinstance(state, SmartStudyPlan)
    assert state.hours_per_day == 3.0
    assert state.subjects == []


def test_start_plan_error_keeps_the_existing_plan():
    outputs = app.start_plan("99", "2026-12-01")
    assert is_error(outputs)
    assert outputs[PLAN] == NO_CHANGE


def test_t8_invalid_exam_date_then_retry():
    plan = started_plan()
    outputs = app.add_subject(plan, "Maths", "05/12/2026", 4)
    assert status_text(outputs) == "Use the date format YYYY-MM-DD, for example 2026-12-11."
    assert len(plan.subjects) == 0
    # The typed inputs are left alone so the user can fix them.
    assert outputs[SUBJECT_BOX] == NO_CHANGE
    assert outputs[EXAM_BOX] == NO_CHANGE

    outputs = app.add_subject(plan, "Maths", "2026-12-05", 4)
    assert status_text(outputs) == "Added Maths: exam Sat 05 Dec, difficulty 4."
    assert len(plan.subjects) == 1
    assert outputs[SUBJECT_BOX] == ""
    assert outputs[EXAM_BOX] == ""
    assert list(outputs[SUBJECTS_TABLE]["value"]["Subject"]) == ["Maths"]


def test_t9_duplicate_subject():
    plan = started_plan()
    app.add_subject(plan, "Physics", "2026-12-11", 2)
    outputs = app.add_subject(plan, "physics ", "2026-12-15", 3)
    assert status_text(outputs) == "Physics is already in your plan. Use a different name."
    assert is_error(outputs)
    assert len(plan.subjects) == 1


def test_t10_build_with_no_subjects():
    plan = started_plan()
    outputs = app.build_plan(plan)
    assert status_text(outputs) == "Add at least one subject before building your plan."
    assert outputs[CHART] is None
    assert outputs[SCHEDULE] is None
    assert outputs[DOWNLOAD] is None
    assert outputs[SUMMARY] == ""


def test_t11_add_subject_before_start_plan():
    outputs = app.add_subject(None, "Maths", "2026-12-05", 4)
    assert status_text(outputs) == "Click Start plan first, then add your subjects."
    assert outputs[PLAN] == NO_CHANGE


def test_build_before_start_plan():
    outputs = app.build_plan(None)
    assert status_text(outputs) == "Click Start plan first, then add your subjects."
    assert outputs[CHART] is None


def test_t1_build_plan_outputs_for_the_worked_example():
    plan = started_plan("4")
    app.add_subject(plan, "Maths", "2026-12-05", 4)
    app.add_subject(plan, "Physics", "2026-12-11", 2)
    outputs = app.build_plan(plan)
    assert status_text(outputs) == "Your plan is ready: 10 study days, 40.00 h in total."
    assert outputs[SUMMARY].split("\n\n") == [
        "**Maths**: 11.67 h",
        "**Physics**: 28.33 h",
        "**Total**: 40.00 h",
        "Start with: Maths today (3.00 h).",
    ]
    assert isinstance(outputs[CHART], Figure)
    assert list(outputs[SCHEDULE].iloc[3]) == ["Fri 04 Dec 2026", "2.67", "1.33"]
    saved = pd.read_csv(outputs[DOWNLOAD])
    assert list(saved.columns) == ["Date", "Maths", "Physics"]
    assert list(saved.iloc[0]) == ["2026-12-01", 3.0, 1.0]
    assert saved[["Maths", "Physics"]].to_numpy().sum() == pytest.approx(40.0, abs=0.01)


def test_adding_a_subject_clears_the_old_plan_outputs():
    plan = started_plan()
    app.add_subject(plan, "Maths", "2026-12-05", 4)
    app.build_plan(plan)
    outputs = app.add_subject(plan, "Physics", "2026-12-11", 2)
    # The last 9 values are the plan outputs: note shown, results hidden, the rest emptied.
    assert outputs[-9]["visible"] is True
    assert outputs[-8]["visible"] is False
    assert outputs[-7:] == ("", None, None, None, "", None, None)


def test_unexpected_error_is_caught_and_explained(monkeypatch):
    def broken_chart(schedule, subjects):
        raise RuntimeError("chart library failed")

    monkeypatch.setattr(app.charts, "plot_plan", broken_chart)
    plan = started_plan()
    app.add_subject(plan, "Maths", "2026-12-05", 4)
    outputs = app.build_plan(plan)
    assert status_text(outputs) == (
        "Something went wrong while building your plan. "
        "Your subjects are safe. Please try again."
    )
    assert len(plan.subjects) == 1
    assert outputs[CHART] is None


def test_build_plan_is_fast_for_the_largest_plan():
    plan = SmartStudyPlan("8", "2026-12-01")
    for number in range(12):
        plan.add_subject(f"Subject {number + 1}", "2027-12-01", (number % 5) + 1)
    app.build_plan(plan)  # the first call also loads fonts, so it is not timed
    best_seconds = 60.0
    # The best of three runs is used so a busy computer does not fail the test.
    for _ in range(3):
        started = time.perf_counter()
        outputs = app.build_plan(plan)
        best_seconds = min(best_seconds, time.perf_counter() - started)
    assert len(outputs[SCHEDULE]) == 365
    # On a free computer this takes about 0.3 seconds. The limit is generous because a busy
    # computer is slower; test_sessions.py checks separately that the work grows in step
    # with the size of the plan, which does not depend on how busy the computer is.
    assert best_seconds < 2.0
