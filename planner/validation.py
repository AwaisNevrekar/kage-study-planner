"""Every input check for the Kage Study Planner lives in this one file.

Each function either returns a clean value or raises PlanInputError with a
message that is safe to show to the user word for word.
"""

import math
from datetime import date, datetime, time

MAX_HOURS = 16
MAX_NAME_LENGTH = 40
MAX_SUBJECTS = 12
MAX_DAYS_AHEAD = 365
DATE_FORMAT = "%Y-%m-%d"
TIME_FORMAT = "%H:%M"
MAX_TITLE_LENGTH = 60
MAX_NOTE_LENGTH = 200
MAX_ITEMS = 100


class PlanInputError(ValueError):
    """Raised when something the user entered cannot be used in a plan."""


def parse_hours(text: str) -> float:
    """Turn the text from the Hours per day box into a number of hours.

    Input: the text the user typed. Returns: hours as a float (0 < hours <= 16).
    Raises PlanInputError if the text is blank, not a number or out of range.
    """
    cleaned = str(text or "").strip()
    if cleaned == "":
        raise PlanInputError("Enter how many hours you can study each day, for example 3.")
    try:
        hours = float(cleaned)
    except ValueError:
        # float() could not read the text, for example "three".
        raise PlanInputError(
            f'Hours per day must be a number, like 3 or 2.5. You typed "{cleaned}".'
        )
    # float() accepts the words "nan" and "inf", but nobody can study for "inf" hours.
    if math.isnan(hours) or math.isinf(hours):
        raise PlanInputError("Enter a normal number of hours, like 3 or 2.5.")
    if hours <= 0:
        raise PlanInputError("Hours per day must be more than 0.")
    if hours > MAX_HOURS:
        raise PlanInputError("Please enter 16 hours or fewer. You still need time to sleep.")
    return hours


def parse_date(text: str, example: str) -> date:
    """Turn text such as '2026-12-01' into a date.

    Inputs: the text typed, and an example date to show in the error message.
    Returns: a datetime.date. Raises PlanInputError if the format is wrong.
    """
    cleaned = str(text or "").strip()
    try:
        return datetime.strptime(cleaned, DATE_FORMAT).date()
    except ValueError:
        raise PlanInputError(f"Use the date format YYYY-MM-DD, for example {example}.")


def parse_start_date(text: str) -> date:
    """Read the Start date box. A blank box means the plan starts today.

    Input: the text typed. Returns: the first study day as a datetime.date.
    """
    if str(text or "").strip() == "":
        return date.today()
    return parse_date(text, "2026-12-01")


def parse_exam_date(text: str, start_date: date) -> date:
    """Read the Exam date box and check it against the plan's start date.

    Inputs: the text typed and the plan's start date.
    Returns: the exam date. It must be after the start date and within one year of it.
    """
    exam_date = parse_date(text, "2026-12-11")
    days_ahead = (exam_date - start_date).days
    if days_ahead <= 0:
        # The last study day is the day before the exam, so there must be at least one.
        raise PlanInputError(
            f"The exam date must be after your start date ({start_date.isoformat()})."
        )
    if days_ahead > MAX_DAYS_AHEAD:
        raise PlanInputError("Pick an exam date within one year of your start date.")
    return exam_date


def name_key(name: str) -> str:
    """Return a name in lower case with all spaces removed, for comparing names.

    Input: a subject name. Returns: the comparison key, so 'physics ' matches 'Physics'.
    """
    return "".join(name.split()).lower()


def clean_name(name: str, existing_names: list) -> str:
    """Check a new subject name against the rules and the names already in the plan.

    Inputs: the name typed and the list of names already added.
    Returns: the name with outer spaces removed. Raises PlanInputError if it is
    blank, longer than 40 characters, or a duplicate (ignoring case and spaces).
    """
    cleaned = str(name or "").strip()
    if cleaned == "":
        raise PlanInputError("Type a subject name, for example Physics.")
    if len(cleaned) > MAX_NAME_LENGTH:
        raise PlanInputError("Keep the subject name under 40 characters.")
    for existing in existing_names:
        if name_key(existing) == name_key(cleaned):
            raise PlanInputError(f"{existing} is already in your plan. Use a different name.")
    return cleaned


def check_difficulty(value) -> int:
    """Check that the difficulty is a whole number from 1 to 5.

    Input: the value from the Difficulty radio buttons. Returns: it as an int.
    """
    message = "Difficulty must be a whole number from 1 to 5."
    if not isinstance(value, int):
        raise PlanInputError(message)
    if value < 1 or value > 5:
        raise PlanInputError(message)
    return value


def check_subject_limit(subject_count: int) -> None:
    """Stop a new subject being added when the plan is already full.

    Input: how many subjects the plan has now. Returns nothing.
    """
    if subject_count >= MAX_SUBJECTS:
        raise PlanInputError("You can plan up to 12 subjects at once.")


def require_plan(plan) -> None:
    """Check that the user has clicked Start plan (the plan is not None).

    Input: the plan kept in the app's state, or None. Returns nothing.
    """
    if plan is None:
        raise PlanInputError("Click Start plan first, then add your subjects.")


def require_subjects(subjects: list) -> None:
    """Check that the plan has at least one subject before a schedule is built.

    Input: the plan's list of subjects. Returns nothing.
    """
    if len(subjects) == 0:
        raise PlanInputError("Add at least one subject before building your plan.")


# ------------------------------------------- study times, activities, reminders


def parse_clock_time(text: str, when_blank: str) -> time:
    """Turn text such as '16:00' into a time of day.

    Inputs: the text typed, and the time to use when the box is blank ('' means
    a blank box is not allowed). Returns: a datetime.time.
    """
    cleaned = str(text or "").strip()
    if cleaned == "":
        cleaned = when_blank
    try:
        return datetime.strptime(cleaned, TIME_FORMAT).time()
    except ValueError:
        raise PlanInputError("Use the time format HH:MM, for example 16:00.")


def check_method(method: str, known_methods: list) -> str:
    """Check that the study method is one of the choices on the screen."""
    if method not in known_methods:
        raise PlanInputError("Choose a study method from the list.")
    return method


def clean_title(text: str, what: str, example: str) -> str:
    """Check the short text that names an activity or a reminder.

    Inputs: the text typed, what it is ('what you did'), and an example.
    Returns: the text with outer spaces removed.
    """
    cleaned = str(text or "").strip()
    if cleaned == "":
        raise PlanInputError(f"Type {what}, for example {example}.")
    if len(cleaned) > MAX_TITLE_LENGTH:
        raise PlanInputError("Keep it under 60 characters.")
    return cleaned


def clean_note(text: str) -> str:
    """Check the optional note of an activity. A blank note is fine."""
    cleaned = str(text or "").strip()
    if len(cleaned) > MAX_NOTE_LENGTH:
        raise PlanInputError("Keep the note under 200 characters.")
    return cleaned


def parse_activity_date(text: str) -> date:
    """Read the date of an activity. A blank box means today."""
    if str(text or "").strip() == "":
        return date.today()
    return parse_date(text, "2026-12-01")


def parse_reminder_date(text: str) -> date:
    """Read the date of a reminder. It cannot be blank: a reminder needs a day."""
    if str(text or "").strip() == "":
        raise PlanInputError("Enter the date of the reminder, for example 2026-12-10.")
    return parse_date(text, "2026-12-10")


def check_item_limit(item_count: int, what: str) -> None:
    """Stop a new activity or reminder being saved when the list is full.

    Inputs: how many are saved now, and the plural word for them ('activities').
    """
    if item_count >= MAX_ITEMS:
        raise PlanInputError(f"You can keep up to 100 {what}. Remove one to add another.")
