# Kage Study Planner

A free planner that splits your study time fairly before exams. Say how many hours a day you can
study, add each subject with its exam date and how hard it feels (1–5), and get a day-by-day plan,
total hours per subject and a chart.

- Harder subjects get more time.
- A subject gets extra weight (× 1.5) in the last 7 days before its exam.
- Each subject is studied only until the day before its exam.

"Kage" (影) means *shade*: a calm, quiet place to plan. No account is needed and it works on a phone.

Course: DBT7286 Programming and Problem-Solving (CA5), Symbiosis International University Dubai.

![The planner showing the worked example](docs/phase3/screenshots/01_result.png)

## Required packages

Python 3.10 or newer, with:

| Package | Used for |
|---|---|
| `gradio` | The screen: text boxes, buttons, tables, chart |
| `numpy` | Sharing each day's hours in proportion to the weights |
| `pandas` | The schedule table, totals and CSV file |
| `matplotlib` | The stacked bar chart |

`requirements.txt` pins the exact versions the tests were run with (it also lists the tools used to
build the documents, such as `pytest`, `python-docx` and `playwright`).

## How to launch

### 1. Google Colab (no installation)

Open `notebooks/Kage_Study_Planner.ipynb` in Colab and choose **Runtime → Run all**. The last cell
prints a public link to the app. The notebook contains every module, so it needs no other files.

Demo link: [DEMO LINK]

### 2. On your computer — the planner only

```bash
python -m venv .venv
.venv\Scripts\activate            # macOS / Linux: source .venv/bin/activate
pip install -r requirements.txt
python run_app.py
```

The planner opens at http://127.0.0.1:7860.

### 3. On your computer — with the landing page

```bash
npm install @designcodeio/threeui      # ThreeUI Community package (MIT)
python tools/setup_landing.py          # copies and checks the landing page files
python server.py
```

Open http://127.0.0.1:8000. The landing page is at `/`, the planner at `/app`, and any other address
shows the custom "page not found" screen.

The landing page is the ThreeUI *Kage* page. Its files are copied into `landing/vendor/`, which is
listed in `.gitignore`, so they are not published in this repository. `tools/setup_landing.py` checks
every file against the SHA-256 values in `landing/manifest.json`. If you skip this step,
`python server.py` still works and `/` goes straight to the planner.

## Sample inputs

### A plan that works (test T1)

| Step | Type this | Click |
|---|---|---|
| 1 | Hours `4`, start date `2026-12-01` | **Start plan** |
| 2 | Subject `Maths`, exam date `2026-12-05`, difficulty `4` | **Add subject** |
| 3 | Subject `Physics`, exam date `2026-12-11`, difficulty `2` | **Add subject** |
| 4 | — | **Build my plan** |

Expected result: **Maths — 11.67 h**, **Physics — 28.33 h**, **Total — 40.00 h**, and
"Start with: Maths today (3.00 h)." On 1 Dec the schedule shows Maths 3.00 and Physics 1.00; on 4 Dec
it shows 2.67 and 1.33.

### An input that is rejected, then corrected (test T7)

1. Type `three` in **Hours you can study each day** and click **Start plan**.
   The Status box shows: `Hours per day must be a number, like 3 or 2.5. You typed "three".`
   No plan is created.
2. Change the box to `3` and click **Start plan** again.
   The Status box shows: `Plan started: 3.00 h a day from Tue 01 Dec 2026.`

## Project layout

```
planner/validation.py   every input check and error message (PlanInputError)
planner/models.py       StudyPlan (base class) and SmartStudyPlan (subclass)
planner/formatting.py   text and tables shown on screen
planner/charts.py       the Matplotlib chart
planner/theme.py        colours, font and stylesheet
planner/app.py          the three button callbacks and the Gradio screen
run_app.py              starts the planner
server.py               landing page + planner + 404 page
tests/                  pytest tests (cases T1 to T12 from the requirements)
tools/                  scripts that build the documents, notebook, screenshots and test log
docs/                   requirements, test log, screenshots, report, slides, viva notes
```

## Tests

```bash
pytest -q                          # 63 tests
python tools/make_test_log.py      # writes docs/phase2/test_log.md and test_log.csv
python tools/screenshots.py        # runs the app in a browser and saves the screenshots
```

## Credits

- Font: Onest (SIL Open Font License), `static/fonts/`.
- Icons: Lucide (ISC License), `static/icons/`.
- Landing page: ThreeUI Community *Kage* landing page (MIT), not included in this repository.

GitHub: https://github.com/AwaisNevrekar/kage-study-planner
