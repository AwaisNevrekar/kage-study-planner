"""Tests for planner/validation.py: every rule and message in the specification."""

from datetime import date, timedelta

import pytest

from planner import validation
from planner.validation import PlanInputError

START = date(2026, 12, 1)


def error_message(function, *arguments) -> str:
    """Call a function that should fail and return the message of its PlanInputError."""
    with pytest.raises(PlanInputError) as caught:
        function(*arguments)
    return str(caught.value)


# ----------------------------------------------------------------- hours


def test_hours_accepts_whole_and_decimal_numbers():
    assert validation.parse_hours("3") == 3.0
    assert validation.parse_hours(" 2.5 ") == 2.5


def test_t3_hours_upper_boundary():
    assert validation.parse_hours("16") == 16.0
    message = error_message(validation.parse_hours, "16.01")
    assert message == "Please enter 16 hours or fewer — you still need time to sleep."


def test_t4_hours_lower_boundary():
    assert validation.parse_hours("0.5") == 0.5
    assert error_message(validation.parse_hours, "0") == "Hours per day must be more than 0."
    assert error_message(validation.parse_hours, "-2") == "Hours per day must be more than 0."


def test_hours_blank():
    expected = "Enter how many hours you can study each day, for example 3."
    assert error_message(validation.parse_hours, "") == expected
    assert error_message(validation.parse_hours, "   ") == expected


def test_hours_not_a_number_shows_what_was_typed():
    message = error_message(validation.parse_hours, "three")
    assert message == 'Hours per day must be a number, like 3 or 2.5. You typed "three".'


@pytest.mark.parametrize("text", ["nan", "inf", "-inf"])
def test_hours_nan_and_inf(text):
    message = error_message(validation.parse_hours, text)
    assert message == "Enter a normal number of hours, like 3 or 2.5."


def test_plan_input_error_is_a_value_error():
    assert issubclass(PlanInputError, ValueError)


# ----------------------------------------------------------------- dates


def test_start_date_blank_means_today():
    assert validation.parse_start_date("") == date.today()
    assert validation.parse_start_date("  ") == date.today()


def test_start_date_good_and_bad_format():
    assert validation.parse_start_date("2026-12-01") == START
    message = error_message(validation.parse_start_date, "01/12/2026")
    assert message == "Use the date format YYYY-MM-DD, for example 2026-12-01."


def test_exam_date_bad_format():
    message = error_message(validation.parse_exam_date, "05/12/2026", START)
    assert message == "Use the date format YYYY-MM-DD, for example 2026-12-11."


def test_exam_date_impossible_day_is_a_format_error():
    message = error_message(validation.parse_exam_date, "2026-02-30", START)
    assert message == "Use the date format YYYY-MM-DD, for example 2026-12-11."


def test_t5_exam_date_boundaries():
    too_early = "The exam date must be after your start date (2026-12-01)."
    too_late = "Pick an exam date within one year of your start date."
    assert error_message(validation.parse_exam_date, "2026-12-01", START) == too_early
    assert error_message(validation.parse_exam_date, "2026-11-30", START) == too_early
    assert validation.parse_exam_date("2026-12-02", START) == START + timedelta(days=1)
    day_365 = START + timedelta(days=365)
    day_366 = START + timedelta(days=366)
    assert validation.parse_exam_date(day_365.isoformat(), START) == day_365
    assert error_message(validation.parse_exam_date, day_366.isoformat(), START) == too_late


# ----------------------------------------------------------------- names


def test_name_is_trimmed():
    assert validation.clean_name("  Physics ", []) == "Physics"


def test_name_blank():
    expected = "Type a subject name, for example Physics."
    assert error_message(validation.clean_name, "", []) == expected
    assert error_message(validation.clean_name, "   ", []) == expected


def test_name_length_boundary():
    assert validation.clean_name("a" * 40, []) == "a" * 40
    message = error_message(validation.clean_name, "a" * 41, [])
    assert message == "Keep the subject name under 40 characters."


@pytest.mark.parametrize("typed", ["physics ", "PHYSICS", " Phy sics"])
def test_name_duplicate_ignores_case_and_spaces(typed):
    message = error_message(validation.clean_name, typed, ["Maths", "Physics"])
    assert message == "Physics is already in your plan. Use a different name."


# ------------------------------------------------- difficulty and plan state


@pytest.mark.parametrize("value", [1, 3, 5])
def test_difficulty_accepts_1_to_5(value):
    assert validation.check_difficulty(value) == value


@pytest.mark.parametrize("value", [0, 6, 2.5, "3", None])
def test_difficulty_rejects_everything_else(value):
    message = error_message(validation.check_difficulty, value)
    assert message == "Difficulty must be a whole number from 1 to 5."


def test_subject_limit():
    validation.check_subject_limit(11)
    message = error_message(validation.check_subject_limit, 12)
    assert message == "You can plan up to 12 subjects at once."


def test_require_plan_and_subjects():
    assert error_message(validation.require_plan, None) == (
        "Click Start plan first, then add your subjects."
    )
    assert error_message(validation.require_subjects, []) == (
        "Add at least one subject before building your plan."
    )
    validation.require_plan(object())
    validation.require_subjects([{"name": "Maths"}])
