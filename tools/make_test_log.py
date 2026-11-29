"""Run every test case from the specification through the real code and write the test log.

Usage (from the project root):
    python tools/make_test_log.py

Writes docs/phase2/test_log.md, docs/phase2/test_log.csv and docs/phase2/exception_demo.md.
Nothing in those files is typed by hand: the Actual column is whatever the code returned.
"""

import csv
import inspect
import sys
from datetime import date, time, timedelta
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from planner import app, formatting, pages, sessions, tracker, validation
from planner.models import SmartStudyPlan, equal_split_totals
from planner.validation import PlanInputError

OUT = ROOT / "docs" / "phase2"
START = "2026-12-01"
COLUMNS = ["ID", "Type", "Input", "Expected", "Actual", "Pass/Fail"]


def near(value: float, target: float) -> bool:
    """Return True if a value is within 0.01 of its target."""
    return abs(value - target) <= 0.01


def attempt(function, *arguments) -> tuple:
    """Call a function. Return (True, result) or (False, error message)."""
    try:
        return True, function(*arguments)
    except PlanInputError as error:
        return False, str(error)


def describe(accepted: bool, result) -> str:
    """Describe the result of attempt() in words for the Actual column."""
    if accepted:
        return f"accepted ({result})"
    return f'rejected: "{result}"'


def status(outputs: tuple) -> str:
    """Return the Status message from a callback's outputs."""
    return outputs[0]["value"]


def case_t1() -> tuple:
    """T1: the worked example."""
    plan = SmartStudyPlan("4", START)
    plan.add_subject("Maths", "2026-12-05", 4)
    plan.add_subject("Physics", "2026-12-11", 2)
    schedule = plan.build_schedule()
    totals = plan.totals(schedule)
    total = float(schedule.to_numpy().sum())
    first = schedule.loc[pd.Timestamp("2026-12-01")]
    fourth = schedule.loc[pd.Timestamp("2026-12-04")]
    actual = (f"Maths {totals['Maths']:.2f}, Physics {totals['Physics']:.2f}, total {total:.2f}; "
              f"1 Dec Maths {first['Maths']:.2f} / Physics {first['Physics']:.2f}; "
              f"4 Dec {fourth['Maths']:.2f} / {fourth['Physics']:.2f}")
    passed = (near(totals["Maths"], 11.67) and near(totals["Physics"], 28.33)
              and near(total, 40.0) and near(first["Maths"], 3.0) and near(first["Physics"], 1.0)
              and near(fourth["Maths"], 2.67) and near(fourth["Physics"], 1.33))
    return actual, passed


def case_t2() -> tuple:
    """T2: two equal subjects share the time equally."""
    plan = SmartStudyPlan("3", START)
    plan.add_subject("History", "2026-12-11", 3)
    plan.add_subject("Biology", "2026-12-11", 3)
    totals = plan.totals(plan.build_schedule())
    actual = f"History {totals['History']:.2f} h, Biology {totals['Biology']:.2f} h"
    return actual, near(totals["History"], 15.0) and near(totals["Biology"], 15.0)


def case_t3() -> tuple:
    """T3: hours upper boundary."""
    ok_16, result_16 = attempt(validation.parse_hours, "16")
    ok_1601, result_1601 = attempt(validation.parse_hours, "16.01")
    actual = f"16 → {describe(ok_16, result_16)}; 16.01 → {describe(ok_1601, result_1601)}"
    return actual, ok_16 and not ok_1601


def case_t4() -> tuple:
    """T4: hours lower boundary."""
    ok_half, result_half = attempt(validation.parse_hours, "0.5")
    ok_zero, result_zero = attempt(validation.parse_hours, "0")
    actual = f"0.5 → {describe(ok_half, result_half)}; 0 → {describe(ok_zero, result_zero)}"
    return actual, ok_half and not ok_zero


def case_t5() -> tuple:
    """T5: exam date boundaries, each tried on a fresh plan."""
    start = date(2026, 12, 1)
    parts = []
    results = []
    for days in (0, 1, 365, 366):
        plan = SmartStudyPlan("2", START)
        exam = (start + timedelta(days=days)).isoformat()
        accepted, result = attempt(plan.add_subject, "Maths", exam, 3)
        results.append(accepted)
        if accepted:
            parts.append(f"start + {days} ({exam}) → accepted, "
                         f"{len(plan.build_schedule())} study day(s)")
        else:
            parts.append(f'start + {days} ({exam}) → rejected: "{result}"')
    return "; ".join(parts), results == [False, True, True, False]


def case_t6() -> tuple:
    """T6: the boost starts exactly 7 days before the exam."""
    plan = SmartStudyPlan("4", START)
    subject = plan.add_subject("Physics", "2026-12-11", 2)
    weight_8 = plan.weight(subject, date(2026, 12, 3))
    weight_7 = plan.weight(subject, date(2026, 12, 4))
    actual = (f"8 days before: weight {weight_8} (difficulty 2, no boost); "
              f"7 days before: weight {weight_7} (2 × 1.5)")
    return actual, weight_8 == 2.0 and weight_7 == 3.0


def case_t7() -> tuple:
    """T7: invalid hours, state unchanged, corrected retry succeeds."""
    state = None
    first = app.start_plan("three", START)
    state_untouched = first[1] == app.gr.skip() and state is None
    second = app.start_plan("3", START)
    state = second[1]
    actual = (f'1) Status: "{status(first)}" 2) State unchanged: no plan stored '
              f'({state_untouched}). 3) Retry with 3 → Status: "{status(second)}"')
    passed = (status(first) == 'Hours per day must be a number, like 3 or 2.5. You typed "three".'
              and state_untouched and isinstance(state, SmartStudyPlan)
              and state.hours_per_day == 3.0)
    return actual, passed


def case_t8() -> tuple:
    """T8: invalid exam date, subject count unchanged, corrected retry adds one subject."""
    plan = app.start_plan("4", START)[1]
    first = app.add_subject(plan, "Maths", "05/12/2026", 4)
    count_after_error = len(plan.subjects)
    second = app.add_subject(plan, "Maths", "2026-12-05", 4)
    count_after_retry = len(plan.subjects)
    actual = (f'1) Status: "{status(first)}" 2) Subject count stays {count_after_error}. '
              f'3) Retry with 2026-12-05 → Status: "{status(second)}" '
              f"Subject count = {count_after_retry}")
    passed = (status(first) == "Use the date format YYYY-MM-DD, for example 2026-12-11."
              and count_after_error == 0 and count_after_retry == 1)
    return actual, passed


def case_t9() -> tuple:
    """T9: duplicate subject name."""
    plan = app.start_plan("4", START)[1]
    app.add_subject(plan, "Physics", "2026-12-11", 2)
    outputs = app.add_subject(plan, "physics ", "2026-12-15", 3)
    actual = f'Status: "{status(outputs)}" Subject count = {len(plan.subjects)}'
    passed = (status(outputs) == "Physics is already in your plan. Use a different name."
              and len(plan.subjects) == 1)
    return actual, passed


def case_t10() -> tuple:
    """T10: build a plan with no subjects."""
    plan = app.start_plan("4", START)[1]
    outputs = app.build_plan(plan)
    chart = outputs[4]
    actual = f'Status: "{status(outputs)}" Chart: {chart}'
    passed = (status(outputs) == "Add at least one subject before building your plan."
              and chart is None)
    return actual, passed


def case_t11() -> tuple:
    """T11: add a subject before Start plan."""
    outputs = app.add_subject(None, "Maths", "2026-12-05", 4)
    actual = f'Status: "{status(outputs)}"'
    return actual, status(outputs) == "Click Start plan first, then add your subjects."


def case_t12() -> tuple:
    """T12: total hours = hours per day x study days."""
    plan = SmartStudyPlan("5.5", START)
    plan.add_subject("Maths", "2026-12-09", 5)
    plan.add_subject("Physics", "2026-12-20", 1)
    plan.add_subject("Chemistry", "2027-01-15", 3)
    schedule = plan.build_schedule()
    total = float(schedule.to_numpy().sum())
    expected = plan.hours_per_day * len(schedule)
    actual = (f"Sum of schedule = {total:.2f} h; "
              f"{plan.hours_per_day} h × {len(schedule)} days = {expected:.2f} h")
    return actual, near(total, expected)


def worked_example() -> SmartStudyPlan:
    """Return the worked example plan: 4 h a day, Maths and Physics."""
    plan = SmartStudyPlan("4", START)
    plan.add_subject("Maths", "2026-12-05", 4)
    plan.add_subject("Physics", "2026-12-11", 2)
    return plan


def case_t13() -> tuple:
    """T13: the Pomodoro timetable for day one of the worked example."""
    outputs = app.build_plan(worked_example(), "16:00", "Pomodoro")
    table = outputs[8]["value"]
    first, last = list(table.iloc[0]), list(table.iloc[-1])
    study_rows = int((table["What"] != sessions.BREAK).sum())
    actual = (f"{outputs[8]['label']}: first row {first}, last row {last}; "
              f"{study_rows} study sessions, {len(table) - study_rows} breaks")
    passed = (first == ["16:00", "16:25", "Maths"] and last == ["20:40", "20:50", "Physics"]
              and study_rows == 11)
    return actual, passed


def case_t14() -> tuple:
    """T14: what the rules change, compared with an equal split."""
    plan = worked_example()
    totals = plan.totals(plan.build_schedule())
    equal = equal_split_totals(plan)
    actual = (f"Equal split: Maths {equal['Maths']:.2f}, Physics {equal['Physics']:.2f}. "
              f"Plan: Maths {totals['Maths']:.2f}, Physics {totals['Physics']:.2f}. "
              f"Shown as: {formatting.comparison_markdown(totals, equal).splitlines()[1]}")
    passed = near(equal["Maths"], 8.0) and near(equal["Physics"], 32.0)
    return actual, passed


def case_t15() -> tuple:
    """T15: a study day may end at 23:59 but not later."""
    day, hours = date(2026, 12, 1), [("Maths", 4.0)]
    early = attempt(sessions.day_sessions, day, hours, time(19, 59), "No breaks")
    late = attempt(sessions.day_sessions, day, hours, time(20, 0), "No breaks")
    ends = early[1][-1]["end"].strftime("%H:%M")
    actual = f'19:59 → accepted (ends {ends}); 20:00 → {describe(*late)}'
    return actual, early[0] and ends == "23:59" and not late[0]


def case_t16() -> tuple:
    """T16: invalid start time, plan unchanged, corrected retry succeeds."""
    plan = worked_example()
    first = app.build_plan(plan, "4pm", "Pomodoro")
    second = app.build_plan(plan, "16:00", "Pomodoro")
    actual = (f'1) Status: "{status(first)}" 2) Plan unchanged: {len(plan.subjects)} subjects, '
              f'no chart ({first[4] is None}). 3) Retry with 16:00 → Status: "{status(second)}"')
    passed = (status(first) == "Use the time format HH:MM, for example 16:00."
              and first[4] is None and len(plan.subjects) == 2
              and status(second).startswith("Your plan is ready"))
    return actual, passed


def case_t17() -> tuple:
    """T17: an activity with no name, saved list unchanged, corrected retry succeeds."""
    saved = []
    first = pages.save_activity(saved, " ", "2026-12-03", "")
    untouched = first[1] == app.gr.skip() and saved == []
    second = pages.save_activity(saved, "Chemistry club", "2026-12-03", "Led the demo")
    actual = (f'1) Status: "{status(first)}" 2) Saved list unchanged ({untouched}). '
              f'3) Retry → Status: "{status(second)}", {len(second[1])} saved')
    passed = (status(first) == "Type what you did, for example Chemistry club." and untouched
              and len(second[1]) == 1 and second[1][0]["date"] == "2026-12-03")
    return actual, passed


def case_t18() -> tuple:
    """T18: a reminder needs a date, and its time must be HH:MM."""
    no_date = attempt(tracker.add_reminder, [], "Submit lab report", "", "")
    bad_time = attempt(tracker.add_reminder, [], "Submit lab report", "2026-12-10", "4pm")
    good = attempt(tracker.add_reminder, [], "Submit lab report", "2026-12-10", "16:00")
    actual = (f"No date → {describe(*no_date)}; time 4pm → {describe(*bad_time)}; "
              f"2026-12-10 16:00 → accepted ({len(good[1])} saved)")
    passed = (no_date[1] == "Enter the date of the reminder, for example 2026-12-10."
              and bad_time[1] == "Use the time format HH:MM, for example 16:00." and good[0])
    return actual, passed


CASES = [
    ("T1", "Normal", "Start 2026-12-01, 4 h/day. Maths: difficulty 4, exam 2026-12-05. "
     "Physics: difficulty 2, exam 2026-12-11.",
     "Maths 11.67, Physics 28.33, total 40.00; 1 Dec Maths 3.00 / Physics 1.00; "
     "4 Dec 2.67 / 1.33", case_t1),
    ("T2", "Normal", "Start 2026-12-01, 3 h/day. Two subjects, difficulty 3, both exams "
     "2026-12-11.", "15.00 h each", case_t2),
    ("T3", "Boundary", "Hours 16, then hours 16.01", "Accepted / rejected", case_t3),
    ("T4", "Boundary", "Hours 0.5, then hours 0", "Accepted / rejected", case_t4),
    ("T5", "Boundary", "Exam = start date / start + 1 day / start + 365 / start + 366",
     "Reject / accept (1 study day) / accept / reject", case_t5),
    ("T6", "Boundary", "Physics, difficulty 2, exam 2026-12-11: weight on 3 Dec (8 days "
     "before) and 4 Dec (7 days before)", "No boost / boost (weight × 1.5)", case_t6),
    ("T7", "Invalid + retry", "Hours three → Start plan; then hours 3 → Start plan",
     "First: number error, no plan in state. Then: plan started", case_t7),
    ("T8", "Invalid + retry", "Exam date 05/12/2026 → Add subject; then 2026-12-05 → "
     "Add subject", "First: format error, subject count stays 0. Then: count = 1 "
     "(only one added)", case_t8),
    ("T9", "Invalid", "Add “physics ” after “Physics”",
     "Duplicate error, count unchanged", case_t9),
    ("T10", "Invalid", "Build my plan with no subjects",
     "Add at least one subject before building your plan. No chart", case_t10),
    ("T11", "Invalid", "Add subject before Start plan",
     "Click Start plan first, then add your subjects.", case_t11),
    ("T12", "Invariant", "5.5 h/day from 2026-12-01; Maths (5, 9 Dec), Physics (1, 20 Dec), "
     "Chemistry (3, 15 Jan 2027)", "Sum of schedule = hours/day × study days", case_t12),
    ("T13", "Normal", "Worked example, start time 16:00, method Pomodoro → Build my plan",
     "Timetable for Tue 01 Dec 2026: first session 16:00 to 16:25 Maths, day ends 20:50; "
     "study time is still 4 h (11 sessions)", case_t13),
    ("T14", "Normal", "Worked example compared with an equal split",
     "Equal split Maths 8.00, Physics 32.00; plan gives Maths 3.67 h more", case_t14),
    ("T15", "Boundary", "4 h, No breaks: start 19:59, then start 20:00",
     "Accepted (ends 23:59) / rejected (past midnight)", case_t15),
    ("T16", "Invalid + retry", "Start time 4pm → Build my plan; then 16:00 → Build my plan",
     "First: time format error, plan unchanged, no chart. Then: plan ready", case_t16),
    ("T17", "Invalid + retry", "Activity name blank → Save activity; then Chemistry club → "
     "Save activity", "First: name error, saved list unchanged. Then: 1 saved", case_t17),
    ("T18", "Invalid", "Reminder with no date; reminder with time 4pm; then a valid one",
     "Date error / time format error / accepted", case_t18),
]


def run_cases() -> list:
    """Run every case and return the rows of the log."""
    rows = []
    for case_id, kind, given, expected, function in CASES:
        actual, passed = function()
        result = "Pass" if passed else "Fail"
        rows.append([case_id, kind, given, expected, actual, result])
    return rows


def write_csv(rows: list) -> None:
    """Write the log as test_log.csv."""
    with open(OUT / "test_log.csv", "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle)
        writer.writerow(COLUMNS)
        writer.writerows(rows)


def write_markdown(rows: list) -> None:
    """Write the log as test_log.md."""
    passed = sum(1 for row in rows if row[5] == "Pass")
    lines = ["# Test log: Kage Study Planner", "",
             "Generated by `python tools/make_test_log.py`. The **Actual** column is the "
             "output of the real code.", "",
             f"**{passed} of {len(rows)} cases passed.**", "",
             "| " + " | ".join(COLUMNS) + " |",
             "|" + "---|" * len(COLUMNS)]
    for row in rows:
        cells = [str(cell).replace("|", "\\|") for cell in row]
        lines.append("| " + " | ".join(cells) + " |")
    (OUT / "test_log.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_exception_demo() -> None:
    """Write exception_demo.md: the try/except code for T7 and the output of a real run."""
    try:
        float("three")
    except ValueError as error:
        raw_error = f"{type(error).__name__}: {error}"
    try:
        validation.parse_hours("three")
    except PlanInputError as error:
        plan_error = f"{type(error).__name__}: {error}"
    first = app.start_plan("three", START)
    second = app.start_plan("3", START)
    text = DEMO_TEMPLATE.format(
        parse_hours=inspect.getsource(validation.parse_hours),
        start_plan=inspect.getsource(app.start_plan),
        raw_error=raw_error, plan_error=plan_error,
        first_status=status(first), first_state=first[1], second_status=status(second),
        second_state=type(second[1]).__name__, second_hours=second[1].hours_per_day)
    (OUT / "exception_demo.md").write_text(text, encoding="utf-8")


DEMO_TEMPLATE = """# Exception handling demo: test T7

Generated by `python tools/make_test_log.py`. Everything under "Output of a real run"
was produced by running the code below, not typed by hand.

## 1. Where the exception is raised: `parse_hours()` in `planner/validation.py`

`float()` is inside `try/except ValueError`. When the text is not a number, the
`ValueError` is caught and replaced by a `PlanInputError` with a message for the user.

```python
{parse_hours}```

## 2. Where the exception is caught: `start_plan()` in `planner/app.py`

`SmartStudyPlan(...)` calls `parse_hours()`. If it raises `PlanInputError`, the callback
returns the message for the Status box and leaves every other output unchanged.

```python
{start_plan}```

## 3. Output of a real run

**Step 1: the user types `three` and clicks Start plan.**

```
float("three")                 -> {raw_error}
validation.parse_hours("three") -> {plan_error}
```

Message shown in the Status box:

```
{first_status}
```

**Step 2: the state is unchanged.** The value returned for the plan state is
`{first_state}`, which tells Gradio "leave this output as it is". No plan was stored.

**Step 3: the user corrects the box to `3` and clicks Start plan again.**

```
{second_status}
```

The state now holds a `{second_state}` with `hours_per_day = {second_hours}`.
"""


def main() -> None:
    """Run the cases and write the three files."""
    # The Windows console cannot print characters such as → unless it is told to use UTF-8.
    sys.stdout.reconfigure(encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    rows = run_cases()
    write_csv(rows)
    write_markdown(rows)
    write_exception_demo()
    for row in rows:
        print(row[0], row[5], "-", row[4])


if __name__ == "__main__":
    main()
