"""Tests for planner/models.py: the worked example, the boost rule and the invariant."""

from datetime import date, timedelta

import pandas as pd
import pytest

from planner.models import SmartStudyPlan, StudyPlan
from planner.validation import PlanInputError

APPROX = 0.01


def worked_example() -> SmartStudyPlan:
    """Build the plan from the specification's worked example."""
    plan = SmartStudyPlan("4", "2026-12-01")
    plan.add_subject("Maths", "2026-12-05", 4)
    plan.add_subject("Physics", "2026-12-11", 2)
    return plan


def hours_on(schedule: pd.DataFrame, day_text: str, name: str) -> float:
    """Read one value from the schedule: the hours for a subject on a date."""
    return schedule.loc[pd.Timestamp(day_text), name]


def test_t1_worked_example_totals():
    plan = worked_example()
    schedule = plan.build_schedule()
    totals = plan.totals(schedule)
    assert totals["Maths"] == pytest.approx(11.67, abs=APPROX)
    assert totals["Physics"] == pytest.approx(28.33, abs=APPROX)
    assert schedule.to_numpy().sum() == pytest.approx(40.00, abs=APPROX)


def test_t1_worked_example_days():
    schedule = worked_example().build_schedule()
    assert len(schedule) == 10
    assert hours_on(schedule, "2026-12-01", "Maths") == pytest.approx(3.00, abs=APPROX)
    assert hours_on(schedule, "2026-12-01", "Physics") == pytest.approx(1.00, abs=APPROX)
    assert hours_on(schedule, "2026-12-04", "Maths") == pytest.approx(2.67, abs=APPROX)
    assert hours_on(schedule, "2026-12-04", "Physics") == pytest.approx(1.33, abs=APPROX)
    # From the exam day onwards Maths gets nothing and Physics gets every hour.
    assert hours_on(schedule, "2026-12-05", "Maths") == 0.0
    assert hours_on(schedule, "2026-12-10", "Physics") == pytest.approx(4.00, abs=APPROX)


def test_t2_equal_subjects_share_equally():
    plan = SmartStudyPlan("3", "2026-12-01")
    plan.add_subject("History", "2026-12-11", 3)
    plan.add_subject("Biology", "2026-12-11", 3)
    totals = plan.totals(plan.build_schedule())
    assert totals["History"] == pytest.approx(15.00, abs=APPROX)
    assert totals["Biology"] == pytest.approx(15.00, abs=APPROX)


def test_t5_exam_one_day_after_start_gives_one_study_day():
    plan = SmartStudyPlan("2", "2026-12-01")
    plan.add_subject("Maths", "2026-12-02", 3)
    schedule = plan.build_schedule()
    assert len(schedule) == 1
    assert hours_on(schedule, "2026-12-01", "Maths") == pytest.approx(2.00, abs=APPROX)


def test_t5_exam_date_limits_in_add_subject():
    plan = SmartStudyPlan("2", "2026-12-01")
    with pytest.raises(PlanInputError):
        plan.add_subject("Same day", "2026-12-01", 3)
    with pytest.raises(PlanInputError):
        plan.add_subject("Too far", (date(2026, 12, 1) + timedelta(days=366)).isoformat(), 3)
    assert plan.subjects == []
    plan.add_subject("One year", (date(2026, 12, 1) + timedelta(days=365)).isoformat(), 3)
    assert len(plan.subjects) == 1
    assert len(plan.build_schedule()) == 365


def test_t6_boost_starts_exactly_seven_days_before_the_exam():
    plan = SmartStudyPlan("4", "2026-12-01")
    subject = plan.add_subject("Physics", "2026-12-11", 2)
    eight_days_before = date(2026, 12, 3)
    seven_days_before = date(2026, 12, 4)
    assert plan.weight(subject, eight_days_before) == 2.0
    assert plan.weight(subject, seven_days_before) == 3.0


def test_base_class_never_boosts():
    plan = StudyPlan("4", "2026-12-01")
    subject = plan.add_subject("Physics", "2026-12-11", 2)
    assert plan.weight(subject, date(2026, 12, 10)) == 2.0


def test_subclass_changes_the_schedule_through_weight():
    base = StudyPlan("4", "2026-12-01")
    smart = SmartStudyPlan("4", "2026-12-01")
    for plan in (base, smart):
        plan.add_subject("Maths", "2026-12-05", 4)
        plan.add_subject("Physics", "2026-12-11", 2)
    # Base rule: 4 and 2 share 4 hours as 2.67 and 1.33. Smart rule: 6 and 2 give 3 and 1.
    assert hours_on(base.build_schedule(), "2026-12-01", "Maths") == pytest.approx(2.67, abs=APPROX)
    assert hours_on(smart.build_schedule(), "2026-12-01", "Maths") == pytest.approx(3.00, abs=APPROX)


def test_t12_total_hours_equal_hours_per_day_times_study_days():
    plan = SmartStudyPlan("5.5", "2026-12-01")
    plan.add_subject("Maths", "2026-12-09", 5)
    plan.add_subject("Physics", "2026-12-20", 1)
    plan.add_subject("Chemistry", "2027-01-15", 3)
    plan.add_subject("English", "2026-12-02", 2)
    schedule = plan.build_schedule()
    study_days = (date(2027, 1, 15) - date(2026, 12, 1)).days
    assert len(schedule) == study_days
    assert schedule.to_numpy().sum() == pytest.approx(5.5 * study_days, abs=APPROX)
    # Every single day also adds up to the hours available that day.
    for day_total in schedule.sum(axis=1):
        assert day_total == pytest.approx(5.5, abs=APPROX)


def test_schedule_shape_and_types():
    schedule = worked_example().build_schedule()
    assert list(schedule.columns) == ["Maths", "Physics"]
    assert schedule.index[0] == pd.Timestamp("2026-12-01")
    assert schedule.index[-1] == pd.Timestamp("2026-12-10")
    assert all(dtype == float for dtype in schedule.dtypes)


def test_build_schedule_needs_a_subject():
    plan = SmartStudyPlan("4", "2026-12-01")
    with pytest.raises(PlanInputError) as caught:
        plan.build_schedule()
    assert str(caught.value) == "Add at least one subject before building your plan."


def test_failed_add_leaves_subjects_unchanged():
    plan = worked_example()
    for name, exam, level in [("physics ", "2026-12-20", 3), ("Art", "20/12/2026", 3),
                              ("Art", "2026-12-20", 9), ("", "2026-12-20", 3)]:
        with pytest.raises(PlanInputError):
            plan.add_subject(name, exam, level)
    assert [subject["name"] for subject in plan.subjects] == ["Maths", "Physics"]


def test_thirteenth_subject_is_rejected():
    plan = SmartStudyPlan("4", "2026-12-01")
    for number in range(12):
        plan.add_subject(f"Subject {number}", "2026-12-11", 3)
    with pytest.raises(PlanInputError) as caught:
        plan.add_subject("One more", "2026-12-11", 3)
    assert str(caught.value) == "You can plan up to 12 subjects at once."
    assert len(plan.subjects) == 12
