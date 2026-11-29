"""Draw one month as a calendar grid in HTML.

Each day shows what belongs to it: exams from the plan, reminders and activities.
Every entry starts with a word (Exam, Reminder, Done), so it never relies on colour.
"""

import calendar
from datetime import date
from html import escape

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MAX_LINES_PER_DAY = 3


def shift_month(year: int, month: int, step: int) -> tuple:
    """Return the (year, month) that is 'step' months after the one given.

    Use step 1 for the next month and -1 for the previous one.
    """
    month = month + step
    if month > 12:
        return (year + 1, 1)
    if month < 1:
        return (year - 1, 12)
    return (year, month)


def add_mark(marks: dict, year: int, month: int, day_text: str, line: str) -> None:
    """Add one line of text to its day, if that day is in the month being drawn.

    Inputs: the marks so far ({day number: [lines]}), the month, a date as
    'YYYY-MM-DD' and the line to show.
    """
    day = date.fromisoformat(day_text)
    if day.year == year and day.month == month:
        marks.setdefault(day.day, []).append(line)


def month_marks(year: int, month: int, subjects: list, reminders: list, activities: list) -> dict:
    """Collect what happens on each day of a month.

    Inputs: the month, the plan's subjects (may be empty) and the saved reminders
    and activities. Returns: {day number: [lines of text]}.
    """
    marks = {}
    for subject in subjects:
        add_mark(marks, year, month, subject["exam_date"].isoformat(), f"Exam: {subject['name']}")
    for reminder in reminders:
        line = f"Reminder: {reminder['title']}"
        if reminder["time"] != "":
            line = f"Reminder {reminder['time']}: {reminder['title']}"
        add_mark(marks, year, month, reminder["date"], line)
    for activity in activities:
        add_mark(marks, year, month, activity["date"], f"Done: {activity['title']}")
    return marks


def day_cell(day_number: int, lines: list, is_today: bool) -> str:
    """Return the HTML of one day: its number, then up to three lines of text."""
    if day_number == 0:
        # calendar.monthcalendar() uses 0 for the empty squares before and after the month.
        return '<td class="pad"></td>'
    items = ""
    for line in lines[:MAX_LINES_PER_DAY]:
        items += f"<li>{escape(line)}</li>"
    if len(lines) > MAX_LINES_PER_DAY:
        items += f"<li>and {len(lines) - MAX_LINES_PER_DAY} more</li>"
    number = f'<span class="day-num">{day_number}</span>'
    if is_today:
        number = f'<span class="day-num today">{day_number}<span class="sr-only"> (today)</span></span>'
    # On a phone the lines do not fit, so the stylesheet shows this count instead.
    count = ""
    if len(lines) > 0:
        count = f'<span class="count" aria-hidden="true">{len(lines)}</span>'
    return f"<td>{number}{count}<ul>{items}</ul></td>"


def month_html(year: int, month: int, marks: dict, today: date) -> str:
    """Return the month as an HTML table, one row per week, Monday first."""
    head = ""
    for name in WEEKDAYS:
        head += f'<th scope="col">{name}</th>'
    body = ""
    # calendar.monthcalendar() gives a list of weeks; each week is 7 day numbers.
    for week in calendar.monthcalendar(year, month):
        cells = ""
        for day_number in week:
            is_today = False
            if day_number != 0:
                is_today = date(year, month, day_number) == today
            cells += day_cell(day_number, marks.get(day_number, []), is_today)
        body += f"<tr>{cells}</tr>"
    title = f"{calendar.month_name[month]} {year}"
    return (f'<table class="month"><caption>{title}</caption>'
            f"<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>")
