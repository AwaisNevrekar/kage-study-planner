# Viva preparation: Kage Study Planner

Short answers in simple words. File and function names are given so you can open the code and point.

## 60-second demo script

| Time | Do | Say |
|---|---|---|
| 0 to 10 s | Run `python run_app.py` (or open the Colab link). Click **Plan my exams**. Leave the start time blank and the method on Pomodoro. | "This is Kage Study Planner. It splits study time fairly between exams." |
| 10 to 20 s | Type `4` and `2026-12-01`, click **Start plan**. | "I can study 4 hours a day from 1 December. Status says the plan started." |
| 20 to 35 s | Add `Maths`, `2026-12-05`, difficulty 4. Add `Physics`, `2026-12-11`, difficulty 2. | "Two subjects. Maths is harder and its exam is first." |
| 35 to 45 s | Click **Build my plan**. Point at the summary and chart. | "Maths 11.67 hours, Physics 28.33, total 40. That is 10 days times 4 hours. The highlighted bar is the next exam; the dashed lines are exam days." |
| 45 to 55 s | Type `three` in the hours box, click **Start plan**. | "Invalid input. `float()` raises `ValueError`, we catch it and show this message. Nothing was saved." |
| 55 to 60 s | Change it to `3`, click **Start plan**. | "After the correction the same button works: plan started, 3.00 hours a day." |

## 20 likely questions

**1. What problem does your program solve?**
It tells a learner how many hours to give each subject on each day before their exams. Harder
subjects and nearer exams get more time.

**2. What happens when Build my plan is clicked?**
Gradio calls `build_plan(plan)` in `planner/app.py` with the plan kept in `gr.State`. It checks a
plan exists, calls `plan.build_schedule()` and `plan.totals()`, makes the summary text, the chart and
the table, saves the CSV, and returns seven values that fill the seven outputs.

**3. Walk through `build_schedule()` line by line.**
- `validation.require_subjects(self.subjects)`: stop if there are no subjects.
- Build `names`, the list of subject names (the columns).
- `days = self.study_days()`: every date from the start date to the day before the last exam.
- `for day in days:`: the explicit loop over study days.
- `active = self.active_subjects(today)`: subjects whose exam is after today.
- `weights = np.array([...self.weight(subject, today)...])`: one weight per active subject.
- `hours = self.hours_per_day * weights / weights.sum()`: share the day's hours in proportion.
- `row = dict.fromkeys(names, 0.0)`: every subject starts on 0; then active ones get their hours.
- After the loop, `pd.DataFrame(rows, index=days, columns=names)` makes the table.

**4. Why did you use a subclass?**
The base class `StudyPlan` has the simple rule: weight = difficulty. `SmartStudyPlan` changes only
that one rule by overriding `weight()`. The loop in `build_schedule()` stays the same. A new rule
can be added later as another subclass without touching the loop.

**5. What is overriding? Where is it in your code?**
A subclass writes a method with the same name as one in the base class. `SmartStudyPlan.weight()`
replaces `StudyPlan.weight()`. When `build_schedule()` calls `self.weight(...)`, Python runs the
subclass version because the object is a `SmartStudyPlan`. That is polymorphism.

**6. What exactly does the boost do?**
`days_until_exam = (exam_date − day).days`. If it is 7 or fewer, the weight is difficulty × 1.5.
`URGENT_DAYS = 7` and `BOOST = 1.5` are class constants in `SmartStudyPlan`.

**7. Where is `ValueError` caught?**
In `parse_hours()` in `planner/validation.py`. `float(cleaned)` is inside `try`, and
`except ValueError` raises `PlanInputError` with the message "Hours per day must be a number…".
`parse_date()` does the same for `datetime.strptime`.

**8. What is `PlanInputError`?**
My own exception class: `class PlanInputError(ValueError)`. Every validation failure raises it with
a message that is safe to show the user. The callbacks catch it with `except PlanInputError`.

**9. What happens if something unexpected goes wrong?**
Each callback also has `except Exception` last. It writes the error to the log with
`logger.exception(...)` and shows: "Something went wrong while building your plan. Your subjects are
safe. Please try again."

**10. Why does the total always equal hours × days?**
On each day `hours = hours_per_day × weights ÷ weights.sum()`. The weights divided by their sum add
up to 1, so each day's hours add up to `hours_per_day`. Adding all days gives hours per day × number
of study days. Test T12 checks this.

**11. Check the worked example by hand.**
1 to 3 Dec: weights 6 (Maths, 4 × 1.5) and 2 → 4 × 6 ÷ 8 = 3.00 and 4 × 2 ÷ 8 = 1.00.
4 Dec: Physics is 7 days from its exam, so weights 6 and 3 → 2.67 and 1.33.
5 to 10 Dec: only Physics → 4.00 a day. Maths = 9 + 2.67 = 11.67. Physics = 3 + 1.33 + 24 = 28.33.
Total 40.00 = 10 days × 4 h.

**12. What does `gr.State` store?**
The `SmartStudyPlan` object for this browser session: hours per day, start date and the list of
subjects. It is `None` until Start plan succeeds. Each user gets their own copy.

**13. How do you make sure an error does not change the data?**
In `add_subject()` the subject is appended only after every check has passed. In the callbacks, an
error returns `gr.skip()` ("no change") for every output except Status.

**14. Where is NumPy used?**
In `build_schedule()`: `np.array` holds the weights, and one line of array arithmetic turns them
into hours. In `charts.py`, `np.arange` and `np.zeros` hold the bar positions and the stack bottoms.

**15. Where is Pandas used?**
`pd.date_range` makes the list of study days. The schedule is a `DataFrame` (rows = dates,
columns = subjects). `schedule.sum().round(2)` gives the totals. `to_csv` writes the download file.

**16. Where is Matplotlib used, and what does the chart show?**
`charts.plot_plan()` draws a stacked bar per day. X axis is Date, Y axis is Study hours. The subject
with the nearest exam is highlighted in amber (the accent colour) at the bottom. A dashed line marks each exam, after which that subject
disappears from the bars.

**17. What are your validation rules?**
Hours: not blank, a number, not nan/inf, more than 0, at most 16. Start date: blank means today,
otherwise YYYY-MM-DD. Subject: not blank, at most 40 characters, not a duplicate (ignoring case and
spaces), at most 12 subjects. Exam date: YYYY-MM-DD, after the start date, within 365 days.
Difficulty: a whole number 1 to 5.

**18. Why is all validation in one file?**
So each rule and message exists once. The classes and callbacks call functions in
`validation.py`; they never repeat a check. It is easier to test and to change.

**19. How did you test it?**
63 pytest tests in `tests/`, covering cases T1 to T12: normal cases, boundaries (16 vs 16.01 hours, exam
on the start date, day 365 vs 366, 8 vs 7 days before the exam), invalid inputs with a retry, and the
total-hours check. `tools/make_test_log.py` runs the same cases and writes the test log, and
`tools/screenshots.py` checks the totals in a real browser.

**20. What are the limitations and what would you improve?**
Same hours every day with no rest days, and difficulty is the user's own rating. Next: rest days or
different weekend hours, and a calendar (.ics) export.

## Extra questions that may come up

**Why is a subject not studied on its exam day?**
`active_subjects()` keeps subjects where `exam_date > day`, so the last study day is the day before.

**Why are the theme and CSS passed to `launch()`?**
The installed Gradio is version 6, where `theme` and `css` moved from `gr.Blocks()` to `launch()`.
`launch_options()` in `app.py` returns them.

**What does "Days left" in the Subjects table mean?**
Days from the plan's start date to the exam, which is also the number of study days for that subject.

## Questions about the newer features

**What makes this more than a calculator?**
The hours change every day as exams pass and others come close, which is slow to do by hand for many
subjects. The app also goes further than the arithmetic: it turns day one into a timetable by the
clock, writes a calendar file with alarms, and shows what the rules changed against an equal split.

**How does the Pomodoro timetable work?**
`sessions.day_sessions()` loops over the subjects of the day (nearest exam first). `study_blocks()`
splits each subject into 25-minute sessions with a `while` loop: 180 minutes gives seven sessions of
25 and one of 5. After each session a 5-minute break is added, and the last break of the day is
removed. Breaks are added on top, so the study time is still the hours in the plan.

**Where are the study methods defined?**
In one dictionary, `METHODS` in `sessions.py`: Pomodoro is (25, 5), Long focus is (50, 10) and
No breaks is (0, 0). Adding a method is one new line.

**What happens if the start time is wrong, or the day is too long?**
`parse_clock_time()` uses `datetime.strptime` inside `try/except ValueError`, so `4pm` gives
"Use the time format HH:MM, for example 16:00." If the sessions and breaks would end after 23:59,
`day_sessions()` raises `PlanInputError` with a message that says to start earlier or choose fewer
hours. In both cases `build_plan()` shows the message and the plan itself is unchanged.

**What is `EqualStudyPlan` for?**
It is a second subclass of `StudyPlan` whose `weight()` returns 1 for every subject. It is never
shown. `equal_split_totals()` uses it to work out what an equal split would give, so the Comparison
output can say "Maths: 3.67 h more". It is the same idea as `SmartStudyPlan`: one loop, a different
`weight()`.

**What is in the calendar file?**
Plain text in the iCalendar format, written by `calendar_file.py`. Each study block is an event with
a start, an end and an alarm 10 minutes before. A phone or computer calendar can open it.

**Where are reminders and activities kept?**
In the browser, with `gr.BrowserState`. They are plain lists of dictionaries, so they can be saved as
text. There is no account and no database. They stay after the page is closed, but only in that
browser.

**Why do `add_activity()` and `add_reminder()` return a new list?**
So an error can never leave a half-changed list. The checks run first; only then a new list is built
and returned. If a check fails, the callback returns "no change" and the saved list is as it was.

**Why can the app not send a reminder by itself?**
A web page only runs while it is open. So the reminders are also written to a calendar file, and the
phone's calendar rings at the right time.

**How is the month grid made?**
`calendar.monthcalendar(year, month)` gives a list of weeks, each with seven day numbers (0 for an
empty square). `month_html()` loops over the weeks and the days and writes a table. Each day lists
its exams, reminders and activities in words.
