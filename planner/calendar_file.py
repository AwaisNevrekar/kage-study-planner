"""Write a calendar file (.ics) that a phone or computer calendar can open.

The file follows the iCalendar format. Each event has a title, a start, an end and
an alarm, so the calendar app reminds the student even when Kage is closed.
"""

import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path

ALARM_MINUTES = 10
ALL_DAY_ALARM_HOUR = 9
DEFAULT_MINUTES = 30
DAY_FORMAT = "%Y%m%d"
TIME_FORMAT = "%Y%m%dT%H%M%S"


def escape_text(text: str) -> str:
    """Make text safe for a calendar file: commas, semicolons and new lines need a backslash."""
    text = text.replace("\\", "\\\\")
    text = text.replace(";", "\\;")
    text = text.replace(",", "\\,")
    return text.replace("\n", "\\n")


def when_lines(event: dict) -> list:
    """Return the start, end and alarm lines of one event.

    An event whose 'start' is a datetime has a time of day. One whose 'start' is
    only a date lasts all day, and its alarm rings at 09:00 that morning.
    """
    start = event["start"]
    if isinstance(start, datetime):
        # A reminder has no end time, so it is given a short one.
        end = event.get("end")
        if end is None:
            end = start + timedelta(minutes=DEFAULT_MINUTES)
        return [f"DTSTART:{start.strftime(TIME_FORMAT)}",
                f"DTEND:{end.strftime(TIME_FORMAT)}",
                f"TRIGGER:-PT{ALARM_MINUTES}M"]
    next_day = start + timedelta(days=1)
    return [f"DTSTART;VALUE=DATE:{start.strftime(DAY_FORMAT)}",
            f"DTEND;VALUE=DATE:{next_day.strftime(DAY_FORMAT)}",
            f"TRIGGER:PT{ALL_DAY_ALARM_HOUR}H"]


def event_lines(event: dict, number: int, stamp: str) -> list:
    """Return the lines of one event.

    Inputs: an event dict with 'title', 'start', optional 'end' and 'note'; its
    position in the file (used to give it a unique id); and the time the file was made.
    """
    start_line, end_line, alarm_line = when_lines(event)
    title = escape_text(event["title"])
    return [
        "BEGIN:VEVENT",
        f"UID:kage-{number}-{stamp}@kage-study-planner",
        f"DTSTAMP:{stamp}",
        start_line,
        end_line,
        f"SUMMARY:{title}",
        f"DESCRIPTION:{escape_text(event.get('note', ''))}",
        "BEGIN:VALARM",
        "ACTION:DISPLAY",
        f"DESCRIPTION:{title}",
        alarm_line,
        "END:VALARM",
        "END:VEVENT",
    ]


def calendar_text(events: list) -> str:
    """Return the whole calendar file as text, one event after another."""
    # The time the file was made, in world time (UTC), which the format marks with a Z.
    stamp = time.strftime(TIME_FORMAT, time.gmtime()) + "Z"
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Kage Study Planner//EN"]
    for number, event in enumerate(events):
        # extend() adds to the same list. Building a new list each time is slow for a long plan.
        lines.extend(event_lines(event, number, stamp))
    lines.append("END:VCALENDAR")
    # The calendar format ends every line with a carriage return and a new line.
    return "\r\n".join(lines) + "\r\n"


def save_calendar(events: list, file_name: str) -> str:
    """Write the events to a calendar file in a new temporary folder.

    Inputs: the events and the file name, for example 'study_plan.ics'.
    Returns: the path of the file, for a Download output.
    """
    folder = tempfile.mkdtemp(prefix="kage_")
    path = Path(folder) / file_name
    # newline="" keeps the line endings exactly as calendar_text() wrote them.
    path.write_text(calendar_text(events), encoding="utf-8", newline="")
    return str(path)
