"""Activities the student has done and reminders for what is coming.

Both are plain lists of dicts, so they can be saved in the student's own browser:
    activity: {"title": "Chemistry club", "date": "2026-12-01", "note": "Led the demo"}
    reminder: {"title": "Submit lab report", "date": "2026-12-10", "time": "16:00"}
A reminder's time may be "" (the whole day).

No function here changes the list it is given. Each returns a new list, so when a
check fails the saved list is exactly as it was.
"""

from datetime import date, datetime, time

import pandas as pd

from planner import formatting, validation
from planner.validation import PlanInputError

NOTHING_CHOSEN_MESSAGE = "Choose the one to remove from the list first."


def date_of(item: dict) -> str:
    """Return an item's date text. Used as a sort key (YYYY-MM-DD sorts correctly as text)."""
    return item["date"]


def date_and_time_of(reminder: dict) -> str:
    """Return a reminder's date and time as one text, for sorting."""
    return reminder["date"] + " " + reminder["time"]


def add_activity(activities: list, title: str, date_text: str, note: str) -> list:
    """Check a new activity and return a new list that includes it, newest first.

    Inputs: the saved activities and the three boxes as typed (a blank date means today).
    Raises PlanInputError if a check fails.
    """
    validation.check_item_limit(len(activities), "activities")
    clean = validation.clean_title(title, "what you did", "Chemistry club")
    day = validation.parse_activity_date(date_text)
    activity = {"title": clean, "date": day.isoformat(), "note": validation.clean_note(note)}
    return sorted(activities + [activity], key=date_of, reverse=True)


def add_reminder(reminders: list, title: str, date_text: str, time_text: str) -> list:
    """Check a new reminder and return a new list that includes it, soonest first.

    Inputs: the saved reminders and the three boxes as typed (a blank time means all day).
    Raises PlanInputError if a check fails.
    """
    validation.check_item_limit(len(reminders), "reminders")
    clean = validation.clean_title(title, "what to remember", "Submit lab report")
    day = validation.parse_reminder_date(date_text)
    clock = ""
    if str(time_text or "").strip() != "":
        clock = validation.parse_clock_time(time_text, "").strftime("%H:%M")
    reminder = {"title": clean, "date": day.isoformat(), "time": clock}
    return sorted(reminders + [reminder], key=date_and_time_of)


def item_label(item: dict) -> str:
    """Return the text that names one saved item in the Remove list."""
    day = formatting.format_date(date.fromisoformat(item["date"]))
    return f"{day} · {item['title']}"


def item_labels(items: list) -> list:
    """Return the Remove-list text of every saved item, in order."""
    labels = []
    for item in items:
        labels.append(item_label(item))
    return labels


def remove_item(items: list, label: str) -> list:
    """Return a new list without the item that has this label.

    Raises PlanInputError if nothing was chosen or the label is not in the list.
    Only the first match is removed, so two items with the same name are safe.
    """
    kept = []
    removed = False
    for item in items:
        if not removed and item_label(item) == label:
            removed = True
        else:
            kept.append(item)
    if not removed:
        raise PlanInputError(NOTHING_CHOSEN_MESSAGE)
    return kept


def activities_table(activities: list) -> pd.DataFrame:
    """Build the table of activities: Date, Activity, Note."""
    rows = []
    for activity in activities:
        rows.append({
            "Date": formatting.format_date(date.fromisoformat(activity["date"])),
            "Activity": activity["title"],
            "Note": activity["note"],
        })
    return pd.DataFrame(rows, columns=["Date", "Activity", "Note"])


def when_text(day: date, today: date) -> str:
    """Say in words how far away a day is, for example 'In 3 days' or 'Overdue by 1 day'."""
    days = (day - today).days
    if days == 0:
        return "Today"
    if days == 1:
        return "Tomorrow"
    if days > 1:
        return f"In {days} days"
    if days == -1:
        return "Overdue by 1 day"
    return f"Overdue by {-days} days"


def reminders_table(reminders: list, today: date) -> pd.DataFrame:
    """Build the table of reminders: When, Reminder, Date.

    'When' comes first because it is what the student looks for: 'Today', 'In 3 days'.
    The Date column includes the time if the reminder has one.
    """
    rows = []
    for reminder in reminders:
        day = date.fromisoformat(reminder["date"])
        day_text = formatting.format_date(day)
        if reminder["time"] != "":
            day_text = day_text + ", " + reminder["time"]
        rows.append({
            "When": when_text(day, today),
            "Reminder": reminder["title"],
            "Date": day_text,
        })
    return pd.DataFrame(rows, columns=["When", "Reminder", "Date"])


def reminder_events(reminders: list) -> list:
    """Turn the reminders into events for the calendar file (see calendar_file.py)."""
    events = []
    for reminder in reminders:
        start = date.fromisoformat(reminder["date"])
        if reminder["time"] != "":
            hour, minute = reminder["time"].split(":")
            start = datetime.combine(start, time(int(hour), int(minute)))
        events.append({"title": reminder["title"], "start": start, "note": "Reminder from Kage."})
    return events
