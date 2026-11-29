# Kage Study Planner

A free planner that shares your study time across your exams. Say how many hours a day you can
study, add each subject with its exam date and how hard it feels (1 to 5), and get a day-by-day plan,
total hours per subject, a chart, and a timetable by the clock.

- Harder subjects get more time.
- A subject gets extra weight (× 1.5) in the last 7 days before its exam.
- Each subject is studied only until the day before its exam.

What it does beyond the arithmetic:

- **Study methods.** Choose Pomodoro (25 min, 5 min break), Long focus (50 min, 10 min break) or no
  breaks, say what time you start, and day one becomes a timetable: 16:00 Maths, 16:25 break, and so on.
- **A calendar file for your phone.** Every study day, with an alarm 10 minutes before. A web page
  cannot remind you when it is closed; your phone's calendar can.
- **What the rules changed.** Each subject's hours next to what an equal split would have given.
- **Calendar.** Reminders with a date and time, and a month grid that also shows your exams.
- **Activities.** A record of what you have done (clubs, competitions, volunteering), kept for when
  you need it.

Reminders and activities are saved in your own browser, so they are still there when you come back.
"Kage" (影) means *shade*: a calm, quiet place to plan. No account is needed and it works on a phone.

Course: DBT7286 Programming and Problem-Solving (CA5), Symbiosis International University Dubai.

![The planner showing the worked example](docs/phase3/screenshots/01_result.png)

## Required packages

Python 3.10 or newer, with:

| Package | Used for |
|---|---|
| `gradio` | The screen: text boxes, buttons, tables, chart, tabs, browser storage |
| `numpy` | Sharing each day's hours in proportion to the weights |
| `pandas` | The schedule table, totals, timetable and CSV file |
| `matplotlib` | The stacked bar chart |

`requirements.txt` pins the exact versions the tests were run with (it also lists the tools used to
build the documents, such as `pytest`, `python-docx` and `playwright`).

## How to launch

### 1. Google Colab (no installation)

Open `notebooks/Kage_Study_Planner.ipynb` in Colab and choose **Runtime → Run all**. The last cell
prints a public link to the app. The notebook contains every module, so it needs no other files.

Demo link: [DEMO LINK]

### 2. On your computer

```bash
python -m venv .venv
.venv\Scripts\activate            # macOS / Linux: source .venv/bin/activate
pip install -r requirements.txt
python run_app.py
```

The planner opens at http://127.0.0.1:7860.

The page opens on the **Home** tab, a short landing page. Click **Plan my exams** (or the **Planner**
tab) to reach the planner. **Calendar** holds reminders and the month grid, **Activities** holds your
record, and **How it works** explains the rules and repeats the sample inputs below.

## Sample inputs

### A plan that works (tests T1 and T13)

| Step | Type this | Click |
|---|---|---|
| 1 | Hours `4`, start date `2026-12-01`, start time `16:00`, method Pomodoro | **Start plan** |
| 2 | Subject `Maths`, exam date `2026-12-05`, difficulty `4` | **Add subject** |
| 3 | Subject `Physics`, exam date `2026-12-11`, difficulty `2` | **Add subject** |
| 4 | (nothing) | **Build my plan** |

Expected result: **Maths: 11.67 h**, **Physics: 28.33 h**, **Total: 40.00 h**, and
"Start with: Maths today (3.00 h)." On 1 Dec the schedule shows Maths 3.00 and Physics 1.00; on 4 Dec
it shows 2.67 and 1.33. The comparison says Maths gets 3.67 h more than an equal split (8.00 h).
The timetable for Tue 01 Dec starts 16:00 to 16:25 Maths and ends at 20:50.

### An input that is rejected, then corrected (test T7)

1. Type `three` in **Hours you can study each day** and click **Start plan**.
   The Status box shows: `Hours per day must be a number, like 3 or 2.5. You typed "three".`
   No plan is created.
2. Change the box to `3` and click **Start plan** again.
   The Status box shows: `Plan started: 3.00 h a day from Tue 01 Dec 2026.`

### A reminder and an activity

- **Calendar** tab: `Submit lab report`, date `2026-12-10`, time `16:00`, then **Save reminder**.
  It appears under Coming up and on the 10th in the month grid, with a calendar file to download.
- **Activities** tab: `Chemistry club`, date `2026-12-03`, note `Led the titration demo`, then
  **Save activity**. Reload the page: it is still there.

## Project layout

```
planner/validation.py      every input check and error message (PlanInputError)
planner/models.py          StudyPlan (base class), SmartStudyPlan and EqualStudyPlan (subclasses)
planner/sessions.py        study methods and the timetable by the clock
planner/calendar_file.py   writes calendar files (.ics)
planner/tracker.py         activities and reminders
planner/monthview.py       the month grid
planner/formatting.py      text and tables shown on screen
planner/charts.py          the Matplotlib chart
planner/landing.py         the Home tab and the page-not-found page
planner/pages.py           the Calendar and Activities tabs
planner/app.py             the three Planner callbacks and the whole screen
planner/theme.py           colours, font, stylesheet and script
run_app.py                 starts the planner
tests/                     pytest tests (cases T1 to T18 and more)
tools/                     scripts that build the documents, notebook, screenshots and test log
docs/                      requirements, test log, screenshots, report, slides, viva notes
PRODUCT.md, DESIGN.md      the design brief and the design system
```

## Branches

`main` is the complete app. Each feature branch points at the commit where that stage was
finished, so every branch is a working app that includes the stages before it. On the
study-methods and reminder-calendar branches the report, slides, requirements sheet,
screenshots and notebook are from the stage before; they are up to date from
`feature/activities` onwards.

| Branch | What it adds |
|---|---|
| `feature/core-planner` | The planner, tests, notebook, report and slides |
| `feature/landing-page` | The Home tab, the page-not-found page, the design brief and system |
| `feature/study-methods` | A start time, Pomodoro and other study methods, the day-one timetable, a calendar file, the comparison with an equal split |
| `feature/reminder-calendar` | The Calendar tab: reminders, the month grid, a calendar file of reminders |
| `feature/activities` | The Activities tab: a record of what you have done |
| `feature/home-page-green-and-glass` | The green hero, the rounded glass top bar, scroll-linked motion |
| `feature/liquid-glass-and-interaction` | The dotted interactive background, liquid glass, the sliding tab marker, hover feedback |

## Tests

```bash
pytest -q                          # 128 tests
python tools/make_test_log.py      # writes docs/phase2/test_log.md and test_log.csv (T1 to T18)
python tools/check_contrast.py     # measures every colour pair in light and dark
python tools/screenshots.py        # runs the app in a browser and saves the screenshots
```

## Credits

- Font: Onest (SIL Open Font License), `static/fonts/`.
- Icons: Lucide (ISC License), `static/icons/`. Three of them (arrow, chart, clock) were drawn by
  hand in the same style.
- Photo: Yen Vu on Unsplash (Unsplash License), `static/photos/CREDITS.md`.

GitHub: https://github.com/AwaisNevrekar/kage-study-planner
