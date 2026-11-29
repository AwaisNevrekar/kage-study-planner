"""Tests for planner/formatting.py and planner/charts.py: what the user sees."""

from datetime import date

from matplotlib.collections import PolyCollection
from matplotlib.figure import Figure

from planner import charts, formatting
from planner.models import SmartStudyPlan


def worked_example() -> SmartStudyPlan:
    """Build the plan from the specification's worked example."""
    plan = SmartStudyPlan("4", "2026-12-01")
    plan.add_subject("Maths", "2026-12-05", 4)
    plan.add_subject("Physics", "2026-12-11", 2)
    return plan


def test_format_hours_and_dates():
    assert formatting.format_hours(11.666666) == "11.67"
    assert formatting.format_hours(40) == "40.00"
    assert formatting.format_schedule_hours(0.0) == "-"
    assert formatting.format_schedule_hours(2.6666) == "2.67"
    assert formatting.format_date(date(2026, 12, 5)) == "Sat 05 Dec 2026"
    assert formatting.format_short_date(date(2026, 12, 5)) == "Sat 05 Dec"


def test_status_messages():
    plan = worked_example()
    started = formatting.plan_started_message(plan.hours_per_day, plan.start_date)
    assert started == "Plan started: 4.00 h a day from Tue 01 Dec 2026."
    added = formatting.subject_added_message(plan.subjects[0])
    assert added == "Added Maths: exam Sat 05 Dec, difficulty 4."


def test_subjects_table():
    plan = worked_example()
    table = formatting.subjects_table(plan.subjects, plan.start_date)
    assert list(table.columns) == ["Subject", "Exam date", "Difficulty", "Days left"]
    assert list(table.iloc[0]) == ["Maths", "Sat 05 Dec 2026", 4, 4]
    assert list(table.iloc[1]) == ["Physics", "Fri 11 Dec 2026", 2, 10]


def test_subjects_table_empty_keeps_its_columns():
    table = formatting.subjects_table([], date(2026, 12, 1))
    assert len(table) == 0
    assert list(table.columns) == ["Subject", "Exam date", "Difficulty", "Days left"]


def test_schedule_table_shows_two_decimals_and_dashes():
    table = formatting.schedule_table(worked_example().build_schedule())
    assert list(table.columns) == ["Date", "Maths", "Physics"]
    assert list(table.iloc[0]) == ["Tue 01 Dec 2026", "3.00", "1.00"]
    assert list(table.iloc[3]) == ["Fri 04 Dec 2026", "2.67", "1.33"]
    assert list(table.iloc[4]) == ["Sat 05 Dec 2026", "-", "4.00"]


def test_summary_markdown():
    plan = worked_example()
    schedule = plan.build_schedule()
    summary = formatting.summary_markdown(schedule, plan.totals(schedule))
    assert summary.split("\n\n") == [
        "**Maths**: 11.67 h",
        "**Physics**: 28.33 h",
        "**Total**: 40.00 h",
        "Start with: Maths today (3.00 h).",
    ]


def test_plan_ready_message():
    schedule = worked_example().build_schedule()
    message = formatting.plan_ready_message(schedule)
    assert message == "Your plan is ready: 10 study days, 40.00 h in total."


def test_chart_has_labels_bars_and_exam_markers():
    plan = worked_example()
    figure = charts.plot_plan(plan.build_schedule(), plan.subjects)
    assert isinstance(figure, Figure)
    axes = figure.axes[0]
    assert axes.get_title(loc="left") == "Your study plan"
    assert axes.get_xlabel() == "Date"
    assert axes.get_ylabel() == "Study hours"
    # One stepped shape per subject (the other collection is the gaps between days).
    shapes = [item for item in axes.collections if isinstance(item, PolyCollection)]
    assert len(shapes) == 2
    legend_names = [text.get_text() for text in axes.get_legend().get_texts()]
    assert legend_names == ["Maths", "Physics"]
    dashed_lines = [line for line in axes.lines if line.get_linestyle() == "--"]
    assert len(dashed_lines) == 2
    assert axes.get_xticklabels()[0].get_text() == "Tue 01"


def test_chart_gives_the_nearest_exam_the_accent_colour():
    plan = SmartStudyPlan("4", "2026-12-01")
    plan.add_subject("Physics", "2026-12-11", 2)
    plan.add_subject("Maths", "2026-12-05", 4)
    figure = charts.plot_plan(plan.build_schedule(), plan.subjects)
    first_shape = figure.axes[0].collections[0]
    assert first_shape.get_label() == "Maths"
    red, green, blue, _ = first_shape.get_facecolor()[0]
    shown = (round(red * 255), round(green * 255), round(blue * 255))
    wanted = tuple(int(charts.ACCENT[position:position + 2], 16) for position in (1, 3, 5))
    assert shown == wanted
