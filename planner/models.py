"""The study plan classes: StudyPlan (base) and SmartStudyPlan (subclass)."""

from datetime import date, timedelta

import numpy as np
import pandas as pd

from planner import validation


class StudyPlan:
    """A study plan: hours per day, a start date and a list of subjects."""

    def __init__(self, hours_text: str, start_text: str):
        """Create an empty plan from the text typed in the two boxes.

        Inputs: hours per day as text, start date as text (blank means today).
        Raises PlanInputError if either value is not valid.
        """
        self.hours_per_day = validation.parse_hours(hours_text)
        self.start_date = validation.parse_start_date(start_text)
        self.subjects = []

    def add_subject(self, name: str, exam_text: str, difficulty: int) -> dict:
        """Check a new subject and add it to the plan.

        Inputs: subject name, exam date as text, difficulty 1 to 5.
        Returns: the subject dict that was added.
        The subject is appended only after every check has passed.
        """
        existing_names = []
        for subject in self.subjects:
            existing_names.append(subject["name"])
        validation.check_subject_limit(len(self.subjects))
        clean = validation.clean_name(name, existing_names)
        exam_date = validation.parse_exam_date(exam_text, self.start_date)
        level = validation.check_difficulty(difficulty)
        subject = {"name": clean, "exam_date": exam_date, "difficulty": level}
        self.subjects.append(subject)
        return subject

    def weight(self, subject: dict, day: date) -> float:
        """Return how much of a day's time a subject should get.

        Inputs: a subject dict and the study day. Returns: the subject's difficulty.
        The day is not used here, but the subclass needs it.
        """
        return float(subject["difficulty"])

    def active_subjects(self, day: date) -> list:
        """Return the subjects still being studied on a day.

        Input: the study day. Returns: subjects whose exam is after that day,
        because each subject is studied only until the day before its exam.
        """
        active = []
        for subject in self.subjects:
            if subject["exam_date"] > day:
                active.append(subject)
        return active

    def study_days(self) -> pd.DatetimeIndex:
        """Return every study day, from the start date to the day before the last exam."""
        exam_dates = []
        for subject in self.subjects:
            exam_dates.append(subject["exam_date"])
        last_exam = max(exam_dates)
        return pd.date_range(self.start_date, last_exam - timedelta(days=1), freq="D")

    def build_schedule(self) -> pd.DataFrame:
        """Share each day's study hours between the active subjects.

        Returns: a DataFrame with one row per study day and one column per
        subject. Each value is the hours to study that subject on that day.
        """
        validation.require_subjects(self.subjects)
        names = []
        for subject in self.subjects:
            names.append(subject["name"])
        days = self.study_days()
        rows = []
        for day in days:
            today = day.date()
            active = self.active_subjects(today)
            # self.weight() runs the subclass version when the plan is a SmartStudyPlan.
            weights = np.array([self.weight(subject, today) for subject in active])
            hours = self.hours_per_day * weights / weights.sum()
            # Every subject starts the day on 0; only the active ones get hours.
            row = dict.fromkeys(names, 0.0)
            for position in range(len(active)):
                row[active[position]["name"]] = float(hours[position])
            rows.append(row)
        schedule = pd.DataFrame(rows, index=days, columns=names, dtype=float)
        schedule.index.name = "Date"
        return schedule

    def totals(self, schedule: pd.DataFrame) -> pd.Series:
        """Add up each subject's column.

        Input: the schedule from build_schedule().
        Returns: total hours per subject, rounded to 2 decimal places.
        """
        return schedule.sum().round(2)


class SmartStudyPlan(StudyPlan):
    """A study plan that gives a subject extra weight in the week before its exam."""

    URGENT_DAYS = 7
    BOOST = 1.5

    def weight(self, subject: dict, day: date) -> float:
        """Return the subject's weight, boosted when its exam is close.

        Inputs: a subject dict and the study day.
        Returns: difficulty x 1.5 if the exam is 7 days away or fewer, else difficulty.
        """
        days_until_exam = (subject["exam_date"] - day).days
        if days_until_exam <= self.URGENT_DAYS:
            return subject["difficulty"] * self.BOOST
        return float(subject["difficulty"])


class EqualStudyPlan(StudyPlan):
    """A plan with no rules: every subject counts the same on every day.

    It is never shown as a plan. It only answers the question 'what would I get
    if I just divided my hours equally?', so the screen can show the difference.
    """

    def weight(self, subject: dict, day: date) -> float:
        """Return 1 for every subject, so each active subject gets an equal share."""
        return 1.0


def equal_split_totals(plan: StudyPlan) -> pd.Series:
    """Return the total hours per subject if the same plan were split equally.

    Input: a plan with at least one subject.
    Returns: total hours per subject, rounded to 2 decimal places.
    """
    equal_plan = EqualStudyPlan(str(plan.hours_per_day), plan.start_date.isoformat())
    # The same subjects are reused; only the weight rule is different.
    equal_plan.subjects = list(plan.subjects)
    return equal_plan.totals(equal_plan.build_schedule())
