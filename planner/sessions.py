"""Turn a day's study hours into timed sessions, using a study method such as Pomodoro.

The plan says how many hours each subject gets on a day. This file answers the next
question: at what time do I study what, and when are the breaks?
"""

from datetime import date, datetime, time, timedelta

import pandas as pd

from planner.validation import PlanInputError

# Study method -> (minutes of study, minutes of break). 0 study minutes means
# "do the whole subject in one go".
METHODS = {
    "Pomodoro": (25, 5),
    "Long focus": (50, 10),
    "No breaks": (0, 0),
}
# What the radio buttons show: (label on screen, value sent to the callback).
METHOD_CHOICES = [
    ("Pomodoro: 25 min, then a 5 min break", "Pomodoro"),
    ("Long focus: 50 min, then a 10 min break", "Long focus"),
    ("No breaks: one block per subject", "No breaks"),
]
DEFAULT_METHOD = "Pomodoro"
DEFAULT_START_TIME = "09:00"
BREAK = "Break"
PAST_MIDNIGHT_MESSAGE = (
    "With these hours and breaks, your study day would run past midnight. "
    "Start earlier, or choose fewer hours."
)


def exam_date_of(subject: dict):
    """Return a subject's exam date. Used as the sort key below."""
    return subject["exam_date"]


def nearest_exam_first(subjects: list) -> list:
    """Return the subjects sorted by exam date, nearest exam first."""
    return sorted(subjects, key=exam_date_of)


def day_hours(hours_by_subject: dict, ordered_subjects: list) -> list:
    """Return [(subject name, hours)] for one day, nearest exam first, skipping 0 hours.

    Inputs: one day's row of the schedule as {subject name: hours}, and the plan's
    subjects already sorted by nearest_exam_first().
    """
    pairs = []
    for subject in ordered_subjects:
        hours = hours_by_subject[subject["name"]]
        if round(hours * 60) > 0:
            pairs.append((subject["name"], hours))
    return pairs


def study_blocks(minutes: int, study_minutes: int) -> list:
    """Split a subject's minutes into session lengths.

    Inputs: minutes to study and the method's session length (0 = one block).
    Returns: for example 160 minutes at 50 gives [50, 50, 50, 10].
    """
    if study_minutes == 0:
        return [minutes]
    blocks = []
    minutes_left = minutes
    while minutes_left > 0:
        length = min(study_minutes, minutes_left)
        blocks.append(length)
        minutes_left = minutes_left - length
    return blocks


def day_sessions(day: date, hours_today: list, start_time: time, method: str) -> list:
    """Build the timed sessions for one day.

    Inputs: the day, [(subject name, hours)] from day_hours(), the time the student
    starts, and the study method. Returns: a list of dicts with 'start', 'end' (both
    datetime) and 'what' (the subject name, or 'Break').
    Raises PlanInputError if the day would run past midnight.
    """
    study_minutes, break_minutes = METHODS[method]
    clock = datetime.combine(day, start_time)
    sessions = []
    for name, hours in hours_today:
        for length in study_blocks(round(hours * 60), study_minutes):
            end = clock + timedelta(minutes=length)
            sessions.append({"start": clock, "end": end, "what": name})
            clock = end
            if break_minutes > 0:
                end = clock + timedelta(minutes=break_minutes)
                sessions.append({"start": clock, "end": end, "what": BREAK})
                clock = end
    # A break after the last session of the day is not needed.
    if len(sessions) > 0 and sessions[-1]["what"] == BREAK:
        sessions.pop()
    if len(sessions) > 0 and sessions[-1]["end"] > datetime.combine(day, time(23, 59)):
        raise PlanInputError(PAST_MIDNIGHT_MESSAGE)
    return sessions


def sessions_table(sessions: list) -> pd.DataFrame:
    """Turn the sessions of one day into the table shown on screen.

    Returns: a DataFrame with columns Start, End, What, such as 09:00, 09:25, Maths.
    """
    rows = []
    for session in sessions:
        rows.append({
            "Start": session["start"].strftime("%H:%M"),
            "End": session["end"].strftime("%H:%M"),
            "What": session["what"],
        })
    return pd.DataFrame(rows, columns=["Start", "End", "What"])


def subject_spans(sessions: list) -> list:
    """Join one day's sessions into one span per subject, for the calendar file.

    Returns: a list of dicts with 'what', 'start' and 'end'. A subject's span runs
    from its first session to its last one, so its short breaks are inside it.
    """
    spans = []
    for session in sessions:
        if session["what"] == BREAK:
            continue
        if len(spans) > 0 and spans[-1]["what"] == session["what"]:
            spans[-1]["end"] = session["end"]
        else:
            spans.append({"what": session["what"], "start": session["start"],
                          "end": session["end"]})
    return spans


def plan_sessions(schedule: pd.DataFrame, subjects: list, start_time: time, method: str) -> list:
    """Return the sessions of every day of the plan: a list with one list per day."""
    ordered = nearest_exam_first(subjects)
    # One plain dict per day, {subject name: hours}: quicker to loop over than table cells.
    rows = schedule.to_dict("records")
    days = list(schedule.index)
    all_days = []
    # An explicit loop over the days, the same way build_schedule() loops over them.
    for position in range(len(rows)):
        hours_today = day_hours(rows[position], ordered)
        all_days.append(day_sessions(days[position].date(), hours_today, start_time, method))
    return all_days


def plan_events(all_days: list, method: str) -> list:
    """Return one calendar event per subject per day, for the calendar file.

    Input: the list from plan_sessions(). Each event is a dict with 'title',
    'start', 'end' and 'note'.
    """
    events = []
    for sessions in all_days:
        for span in subject_spans(sessions):
            events.append({"title": f"Study {span['what']}", "start": span["start"],
                           "end": span["end"], "note": f"Method: {method}."})
    return events
