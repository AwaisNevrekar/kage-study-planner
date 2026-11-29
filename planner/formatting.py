"""Turn plan data into the text and tables the user sees."""

from datetime import date

import pandas as pd

EMPTY_HOURS = "-"
FULL_DATE = "%a %d %b %Y"


def format_hours(hours: float) -> str:
    """Format a number of hours with 2 decimal places, for example '11.67'."""
    return f"{hours:.2f}"


def format_schedule_hours(hours: float) -> str:
    """Format one cell of the daily schedule. Zero hours is shown as a dash."""
    if round(hours, 2) == 0:
        return EMPTY_HOURS
    return format_hours(hours)


def format_date(day: date) -> str:
    """Format a date in full, for example 'Sat 05 Dec 2026'."""
    return day.strftime(FULL_DATE)


def format_short_date(day: date) -> str:
    """Format a date without the year, for example 'Sat 05 Dec'."""
    return day.strftime("%a %d %b")


def subjects_table(subjects: list, start_date: date) -> pd.DataFrame:
    """Build the Subjects table.

    Inputs: the plan's subjects and its start date.
    Returns: a DataFrame with columns Subject, Exam date, Difficulty, Days left.
    Days left counts from the start date to the exam, which is the number of study days.
    """
    rows = []
    for subject in subjects:
        rows.append({
            "Subject": subject["name"],
            "Exam date": format_date(subject["exam_date"]),
            "Difficulty": subject["difficulty"],
            "Days left": (subject["exam_date"] - start_date).days,
        })
    return pd.DataFrame(rows, columns=["Subject", "Exam date", "Difficulty", "Days left"])


def schedule_table(schedule: pd.DataFrame) -> pd.DataFrame:
    """Build the Daily schedule table from the numeric schedule.

    Input: the schedule from build_schedule().
    Returns: a DataFrame of text with a Date column and one column per subject.
    """
    names = list(schedule.columns)
    # Plain Python lists are much faster to loop over than single DataFrame cells.
    dates = list(schedule.index.strftime(FULL_DATE))
    hours = schedule.to_numpy().tolist()
    rows = []
    for row_number in range(len(schedule)):
        row = [dates[row_number]]
        for value in hours[row_number]:
            row.append(format_schedule_hours(value))
        rows.append(row)
    return pd.DataFrame(rows, columns=["Date"] + names)


def summary_markdown(schedule: pd.DataFrame, totals: pd.Series) -> str:
    """Write the plan summary shown above the chart.

    Inputs: the schedule and the totals per subject.
    Returns: Markdown with one line per subject, a total line and a 'Start with' line.
    """
    lines = []
    for name in totals.index:
        lines.append(f"**{name}**: {format_hours(totals[name])} h")
    # Add up the unrounded schedule so the total is exact (hours per day x study days).
    all_hours = float(schedule.to_numpy().sum())
    lines.append(f"**Total**: {format_hours(all_hours)} h")
    first_day = schedule.iloc[0]
    first_subject = first_day.idxmax()
    first_hours = format_hours(first_day[first_subject])
    lines.append(f"Start with: {first_subject} today ({first_hours} h).")
    return "\n\n".join(lines)


def change_words(change: float) -> str:
    """Say a change in hours in words: '3.67 h more', '3.67 h less' or 'the same'."""
    if round(change, 2) > 0:
        return f"{format_hours(change)} h more"
    if round(change, 2) < 0:
        return f"{format_hours(-change)} h less"
    return "the same"


def comparison_markdown(totals: pd.Series, equal_totals: pd.Series) -> str:
    """Say what the rules changed, compared with dividing the hours equally.

    Inputs: total hours per subject from the plan, and from an equal split.
    Returns: Markdown with one line per subject.
    """
    if len(totals) == 1:
        return "With one subject, every hour goes to it."
    lines = ["Compared with dividing your hours equally:"]
    for name in totals.index:
        words = change_words(totals[name] - equal_totals[name])
        equal = format_hours(equal_totals[name])
        lines.append(f"- **{name}**: {words} ({equal} h with an equal split, "
                     f"{format_hours(totals[name])} h here)")
    return "\n".join(lines)


def plan_started_message(hours_per_day: float, start_date: date) -> str:
    """Status text after Start plan succeeds."""
    return f"Plan started: {format_hours(hours_per_day)} h a day from {format_date(start_date)}."


def subject_added_message(subject: dict) -> str:
    """Status text after Add subject succeeds."""
    exam = format_short_date(subject["exam_date"])
    return f"Added {subject['name']}: exam {exam}, difficulty {subject['difficulty']}."


def plan_ready_message(schedule: pd.DataFrame) -> str:
    """Status text after Build my plan succeeds."""
    all_hours = format_hours(float(schedule.to_numpy().sum()))
    return f"Your plan is ready: {len(schedule)} study days, {all_hours} h in total."
