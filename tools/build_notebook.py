"""Build notebooks/Kage_Study_Planner.ipynb from the files in planner/ and static/.

Usage (from the project root):
    python tools/build_notebook.py

The notebook runs on its own in Google Colab: each module is copied into a cell
that writes the file, so no repository clone is needed. Every cell except the
last one (which launches the app) is executed here to prove that it runs.
"""

import base64
import tempfile
from pathlib import Path

import nbformat
from nbconvert.preprocessors import ExecutePreprocessor
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "notebooks" / "Kage_Study_Planner.ipynb"
MODULES = ["__init__", "validation", "models", "formatting", "charts", "theme", "feedback",
           "sessions", "calendar_file", "tracker", "monthview", "pages", "landing", "app"]
MODULE_NOTES = {
    "__init__": "Marks the `planner` folder as a Python package.",
    "validation": "Every input check and error message. `float()` is inside `try/except`.",
    "models": "`StudyPlan` (base class) and `SmartStudyPlan` (subclass with the 7-day boost).",
    "formatting": "Turns numbers and dates into the text and tables shown on screen.",
    "charts": "Draws the stacked bar chart with Matplotlib.",
    "theme": "Colours, font and stylesheet for the Gradio screen.",
    "feedback": "Helpers every callback uses: a status message, or no change.",
    "sessions": "Study methods (Pomodoro and others) and the timetable by the clock.",
    "calendar_file": "Writes a calendar file (.ics) for a phone calendar.",
    "tracker": "Activities and reminders: plain lists, checked before they are saved.",
    "monthview": "Draws one month as a calendar grid.",
    "pages": "The Calendar and Activities tabs and their callbacks.",
    "landing": "The landing page (Home tab) and the page-not-found page.",
    "app": "The three button callbacks and the Gradio screen (`build_demo`).",
}

INTRO = """# Kage Study Planner

**DBT7286 Programming and Problem-Solving, CA5**

Kage Study Planner splits your study time between your exams. Harder subjects get more
time, and a subject gets extra weight in the last 7 days before its exam.

**How to run:** choose *Runtime → Run all*. The last cell prints a public link; open it,
then try the sample inputs below.

| Step | What to type | Button |
|---|---|---|
| 1 | Hours `4`, start date `2026-12-01` | Start plan |
| 2 | `Maths`, `2026-12-05`, difficulty 4 | Add subject |
| 3 | `Physics`, `2026-12-11`, difficulty 2 | Add subject |
| 4 | (nothing) | Build my plan |

Expected totals: Maths **11.67 h**, Physics **28.33 h**, total **40.00 h**.
To see the error handling, type `three` as the hours and click Start plan, then correct it to `3`.
"""

EXAMPLE = '''from planner.models import SmartStudyPlan

plan = SmartStudyPlan("4", "2026-12-01")
plan.add_subject("Maths", "2026-12-05", 4)
plan.add_subject("Physics", "2026-12-11", 2)

schedule = plan.build_schedule()
print(schedule.round(2))
print()
print("Totals per subject:")
print(plan.totals(schedule))
print("All subjects:", round(float(schedule.to_numpy().sum()), 2), "hours")
'''

ERROR_EXAMPLE = '''from planner.validation import PlanInputError

try:
    SmartStudyPlan("three", "2026-12-01")
except PlanInputError as error:
    print("Caught:", error)

plan = SmartStudyPlan("3", "2026-12-01")
print("Retry worked:", plan.hours_per_day, "hours a day from", plan.start_date)
'''

LAUNCH = """from planner.app import build_demo, launch_options

demo = build_demo()
demo.launch(share=True, **launch_options())
"""


def writefile_cell(path: str, text: str):
    """Return a code cell that writes text to a file when it is run."""
    return new_code_cell(f"%%writefile {path}\n{text}")


def module_cells() -> list:
    """Return a heading and a file-writing cell for each module in planner/."""
    cells = []
    for name in MODULES:
        source = (ROOT / "planner" / f"{name}.py").read_text(encoding="utf-8")
        cells.append(new_markdown_cell(f"### `planner/{name}.py`\n{MODULE_NOTES[name]}"))
        cells.append(writefile_cell(f"planner/{name}.py", source))
    return cells


def font_cell():
    """Return a code cell that writes the Onest font file into static/fonts.

    The font is a binary file, so it is stored as text (base64) and decoded when run.
    That keeps the notebook self-contained: no download from another website.
    """
    data = (ROOT / "static" / "fonts" / "Onest.ttf").read_bytes()
    text = base64.b64encode(data).decode("ascii")
    code = (
        "import base64\n\n"
        f'FONT = "{text}"\n'
        'with open("static/fonts/Onest.ttf", "wb") as font_file:\n'
        "    font_file.write(base64.b64decode(FONT))"
    )
    return new_code_cell(code)


def asset_cells() -> list:
    """Return cells that write the stylesheet and the icons into static/."""
    cells = [new_markdown_cell("### Stylesheet, script, font and icons\nThe look of the screen.")]
    css = (ROOT / "static" / "app.css").read_text(encoding="utf-8")
    cells.append(writefile_cell("static/app.css", css))
    script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    cells.append(writefile_cell("static/app.js", script))
    cells.append(font_cell())
    for icon in sorted((ROOT / "static" / "icons").glob("*.svg")):
        cells.append(writefile_cell(f"static/icons/{icon.name}", icon.read_text(encoding="utf-8")))
    return cells


def build_cells() -> list:
    """Return every cell of the notebook, in order."""
    cells = [
        new_markdown_cell(INTRO),
        new_code_cell("!pip install -q gradio numpy pandas matplotlib"),
        new_code_cell('import os\n\nos.makedirs("planner", exist_ok=True)\n'
                      'os.makedirs("static/icons", exist_ok=True)\n'
                      'os.makedirs("static/fonts", exist_ok=True)'),
    ]
    cells += module_cells()
    cells += asset_cells()
    cells.append(new_markdown_cell("## The worked example in plain Python"))
    cells.append(new_code_cell(EXAMPLE))
    cells.append(new_markdown_cell("## Exception handling: invalid input, then a correction"))
    cells.append(new_code_cell(ERROR_EXAMPLE))
    cells.append(new_markdown_cell("## Launch the app"))
    return cells


def main() -> None:
    """Build the notebook, execute all cells except the launch cell, and save it."""
    notebook = new_notebook(cells=build_cells())
    notebook.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3",
                                       "language": "python"}
    # Run in an empty temporary folder so the %%writefile cells do not touch the project.
    with tempfile.TemporaryDirectory() as folder:
        runner = ExecutePreprocessor(timeout=600, kernel_name="python3")
        runner.preprocess(notebook, {"metadata": {"path": folder}})
    notebook.cells.append(new_code_cell(LAUNCH))
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    nbformat.write(notebook, str(TARGET))
    print("Wrote", TARGET, "with", len(notebook.cells), "cells")


if __name__ == "__main__":
    main()
