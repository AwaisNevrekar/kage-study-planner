"""Build the Word documents for the Kage Study Planner project.

Usage (run from the project root):
    python tools/make_docs.py sketch         -> docs/phase1/ui_sketch.png
    python tools/make_docs.py requirements   -> docs/phase1/requirements.docx
    python tools/make_docs.py pdf FILE.docx  -> FILE.pdf (needs Microsoft Word or LibreOffice)

The tables below are copied from the project specification, so the
documents always say the same thing as the code and the tests.
"""

import shutil
import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
PHASE1 = ROOT / "docs" / "phase1"

INK = RGBColor(0x16, 0x13, 0x0F)
INK_2 = RGBColor(0x5A, 0x54, 0x4B)
ACCENT = RGBColor(0xE0, 0x23, 0x1C)
HEADER_FILL = "ECE6DA"

PROJECT_TITLE = "Kage Study Planner"
COURSE = "DBT7286 Programming and Problem-Solving"
UNIVERSITY = "Symbiosis International University Dubai"
INSTRUCTOR = "Dr. C. Komathi Jeyakaran"
GITHUB_URL = "https://github.com/AwaisNevrekar/kage-study-planner"

# ---------------------------------------------------------------- spec tables

USERS_HEADER = ["User", "Task", "Result they need"]
USERS_ROWS = [[
    "Any learner with exams coming up (school, university, professional)",
    "Enter daily study time, add subjects with exam dates and difficulty",
    "A fair daily plan, total hours per subject, and a chart they can follow",
]]

CONTROLS_HEADER = ["#", "Control", "Type", "Example of what the user enters or sees"]
CONTROLS_ROWS = [
    ["T1", "Hours you can study each day", "Text box", "4"],
    ["T2", "Start date", "Text box", "2026-12-01 (blank means today)"],
    ["T3", "Subject", "Text box", "Maths"],
    ["T4", "Exam date", "Text box", "2026-12-05"],
    ["R1", "How hard does it feel?", "Radio group, 1 to 5", "4"],
    ["B1", "Start plan", "Button", "Checks the hours and start date, then starts a new plan"],
    ["B2", "Add subject", "Button", "Checks the subject, then adds it to the plan"],
    ["B3", "Build my plan", "Button", "Calculates the schedule, totals, chart and CSV"],
    ["O1", "Status", "Output: read-only text box", "Plan started: 4.00 h a day from Tue 01 Dec 2026."],
    ["O2", "Subjects", "Output: table", "Maths | Sat 05 Dec 2026 | 4 | 4"],
    ["O3", "Plan summary", "Output: formatted text", "Maths — 11.67 h"],
    ["O4", "Plan chart", "Output: Matplotlib plot", "Stacked bar for each day"],
    ["O5", "Daily schedule", "Output: table", "Tue 01 Dec 2026 | 3.00 | 1.00"],
    ["O6", "Download", "Output: file", "study_plan.csv"],
]

TASKS_HEADER = ["User task", "What the user types", "Button clicked", "What the user sees"]
TASKS_ROWS = [
    ["1. Say how much time is available",
     "Hours per day, for example 4. Start date, for example 2026-12-01, or leave it blank for today.",
     "Start plan",
     "Status: Plan started: 4.00 h a day from Tue 01 Dec 2026. The Subjects table is empty and ready."],
    ["2. Add each exam",
     "Subject (Maths), exam date (2026-12-05) and a difficulty from 1 to 5 (4). Repeat for every subject.",
     "Add subject",
     "Status: Added Maths — exam Sat 05 Dec, difficulty 4. The Subjects table gains one row."],
    ["3. Get the plan",
     "Nothing more to type.",
     "Build my plan",
     "Plan summary with total hours per subject, the chart, the daily schedule and a CSV download."],
]

BASE_CLASS_HEADER = ["Member", "Type / signature", "Responsibility"]
BASE_CLASS_ROWS = [
    ["hours_per_day", "float", "Study hours available each day (validated, 0 < h ≤ 16)"],
    ["start_date", "datetime.date", "First study day"],
    ["subjects", "list[dict]", 'One dict per subject: {"name", "exam_date", "difficulty"}'],
    ["__init__(hours_text, start_text)", "",
     "Validate both inputs via validation.py; empty subject list"],
    ["add_subject(name, exam_text, difficulty)", "→ dict",
     "Validate name (nonblank, ≤ 40 chars, not a duplicate ignoring case and spaces), exam date "
     "(YYYY-MM-DD, after start date, ≤ 365 days after start), difficulty (int 1–5). "
     "Append only after all checks pass. Max 12 subjects."],
    ["weight(subject, day)", "→ float", "Base rule: return difficulty."],
    ["build_schedule()", "→ pandas.DataFrame",
     "Explicit loop over each study day. Rows = dates, columns = subject names, values = hours."],
    ["totals(schedule)", "→ pandas.Series", "Column sums: total hours per subject, rounded to 2 dp."],
]

SUBCLASS_HEADER = ["Member", "Responsibility"]
SUBCLASS_ROWS = [
    ["URGENT_DAYS = 7, BOOST = 1.5", "Class constants"],
    ["weight(subject, day) — override",
     "days_until_exam = (exam_date − day).days. If days_until_exam <= 7, return difficulty × 1.5; "
     "otherwise return difficulty."],
]

BUTTON_HEADER = ["Gradio button", "Inputs and validation", "Callback and processing",
                 "Outputs on success / error"]
BUTTON_ROWS = [
    ["Start plan",
     "Hours per day (text), Start date (text, may be blank)",
     "start_plan(hours_text, start_text) → creates SmartStudyPlan(...) → stores it in gr.State",
     "Success: status, empty subjects table (empty state), plan outputs cleared. "
     "Error: status message; existing plan kept."],
    ["Add subject",
     "Subject (text), Exam date (text), Difficulty (radio 1–5), plan from gr.State",
     "add_subject(plan, name, exam_text, difficulty) → requires a plan → plan.add_subject(...)",
     "Success: status, subjects table updated, subject and exam boxes cleared, old plan outputs "
     "cleared. Error: status message; subjects unchanged; inputs kept so the user can fix them."],
    ["Build my plan",
     "Plan from gr.State",
     "build_plan(plan) → requires ≥ 1 subject → plan.build_schedule() → plan.totals() → "
     "charts.plot_plan(schedule, plan.subjects) → schedule.to_csv()",
     "Success: summary markdown, daily schedule, chart, CSV download. "
     "Error: status message; outputs cleared."],
]

VALIDATION_HEADER = ["Field", "Case", "Error message shown in Status"]
VALIDATION_ROWS = [
    ["Hours per day (text)", "Blank", "Enter how many hours you can study each day, for example 3."],
    ["", "Not a number (ValueError)",
     'Hours per day must be a number, like 3 or 2.5. You typed "{text}".'],
    ["", "nan / inf", "Enter a normal number of hours, like 3 or 2.5."],
    ["", "≤ 0", "Hours per day must be more than 0."],
    ["", "> 16", "Please enter 16 hours or fewer — you still need time to sleep."],
    ["Start date (text)", "Blank → today", "— (no error; today's date is used)"],
    ["", "Bad format", "Use the date format YYYY-MM-DD, for example 2026-12-01."],
    ["Subject name", "Blank after trim", "Type a subject name, for example Physics."],
    ["", "> 40 chars", "Keep the subject name under 40 characters."],
    ["", "Duplicate (case/space-insensitive)", "{name} is already in your plan. Use a different name."],
    ["", "12 already added", "You can plan up to 12 subjects at once."],
    ["Exam date", "Bad format", "Use the date format YYYY-MM-DD, for example 2026-12-11."],
    ["", "On or before start", "The exam date must be after your start date ({start})."],
    ["", "> 365 days after start", "Pick an exam date within one year of your start date."],
    ["Difficulty", "Radio 1–5 (cannot be invalid in the UI; still validated in the class)",
     "Difficulty must be a whole number from 1 to 5."],
    ["Add subject before Start plan", "—", "Click Start plan first, then add your subjects."],
    ["Build plan with no subjects", "—", "Add at least one subject before building your plan."],
]

OUTPUTS_HEADER = ["Output", "Gradio component", "What the user sees"]
OUTPUTS_ROWS = [
    ["Status", "Read-only Textbox directly under the inputs",
     "Success such as “Plan started: 4.00 h a day from Tue 01 Dec 2026.” or “Added Maths — exam "
     "Sat 05 Dec, difficulty 4.”, or the exact error message from the validation table."],
    ["Subjects", "Dataframe (read-only)",
     "Columns Subject, Exam date, Difficulty, Days left. Dates as Sat 05 Dec 2026. "
     "An empty state is shown when there are no subjects."],
    ["Plan summary", "Markdown",
     "Total hours per subject on separate lines, as Maths — 11.67 h, then Total — 40.00 h, "
     "then one line: Start with: Maths today (3.00 h)."],
    ["Daily schedule", "Dataframe (read-only)",
     "Columns Date + one per subject. Hours to 2 decimal places. Zero shown as —."],
    ["Plan chart", "Plot (Matplotlib)",
     "Stacked bar per day. X axis Date, Y axis Study hours, legend by subject, dashed vertical "
     "marker on each exam date, title Your study plan."],
    ["Download", "File", "study_plan.csv of the daily schedule (Pandas to_csv)."],
]

EXAMPLE_HEADER = ["Days", "Maths weight", "Physics weight", "Maths h", "Physics h"]
EXAMPLE_ROWS = [
    ["1, 2, 3 Dec", "6 (4 × 1.5, ≤ 7 days left)", "2 (8–10 days left)", "3.00", "1.00"],
    ["4 Dec", "6", "3 (2 × 1.5, exactly 7 days left)", "2.67", "1.33"],
    ["5–10 Dec", "— (exam passed)", "3 or 2 (alone)", "0.00", "4.00"],
]

T7_HEADER = ["Step", "What the user does", "Expected result"]
T7_ROWS = [
    ["1", "Types three in Hours per day and clicks Start plan",
     'Status shows: Hours per day must be a number, like 3 or 2.5. You typed "three".'],
    ["2", "(nothing)", "No plan is created. The saved state is unchanged, so nothing is lost."],
    ["3", "Corrects the box to 3 (start date 2026-12-01) and clicks Start plan again",
     "Status shows: Plan started: 3.00 h a day from Tue 01 Dec 2026."],
]

# ------------------------------------------------------------- docx helpers


def new_document() -> Document:
    """Create an empty document with the project fonts, colours and margins."""
    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.font.color.rgb = INK
    for name in ("Title", "Heading 1", "Heading 2", "Heading 3"):
        style = doc.styles[name]
        style.font.name = "Calibri"
        style.font.color.rgb = INK
        style.font.bold = False
        # Word keeps a separate East Asian font; set it too so headings match.
        style.element.rPr.rFonts.set(qn("w:asciiTheme"), "")
        style.element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
        style.element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
    for section in doc.sections:
        section.left_margin = section.right_margin = Inches(1)
        section.top_margin = section.bottom_margin = Inches(0.9)
    return doc


def shade_cell(cell, fill: str) -> None:
    """Give one table cell a background colour (hex string such as 'ECE6DA')."""
    shading = OxmlElement("w:shd")
    shading.set(qn("w:val"), "clear")
    shading.set(qn("w:color"), "auto")
    shading.set(qn("w:fill"), fill)
    cell._tc.get_or_add_tcPr().append(shading)


def repeat_header(row) -> None:
    """Make a table row repeat at the top of each page the table runs onto."""
    flag = OxmlElement("w:tblHeader")
    flag.set(qn("w:val"), "true")
    row._tr.get_or_add_trPr().append(flag)


def keep_row_whole(row) -> None:
    """Stop Word from splitting one table row across two pages."""
    flag = OxmlElement("w:cantSplit")
    flag.set(qn("w:val"), "true")
    row._tr.get_or_add_trPr().append(flag)


def write_cell(cell, text: str, size: float, bold: bool = False) -> None:
    """Put text into a table cell with the given font size."""
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.space_after = Pt(2)
    run = paragraph.add_run(text)
    run.font.size = Pt(size)
    run.bold = bold


def add_table(doc, header: list, rows: list, widths: list, size: float = 9.5):
    """Add a real Word table. widths is a list of column widths in inches."""
    table = doc.add_table(rows=1, cols=len(header))
    table.style = "Table Grid"
    table.autofit = False
    for index, title in enumerate(header):
        cell = table.rows[0].cells[index]
        write_cell(cell, title, size, bold=True)
        shade_cell(cell, HEADER_FILL)
    repeat_header(table.rows[0])
    for row in rows:
        cells = table.add_row().cells
        for index, text in enumerate(row):
            write_cell(cells[index], text, size)
    for row in table.rows:
        keep_row_whole(row)
        for index, width in enumerate(widths):
            row.cells[index].width = Inches(width)
    doc.add_paragraph()
    return table


def add_caption(doc, text: str) -> None:
    """Add a small centred caption under a figure or table."""
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run(text)
    run.italic = True
    run.font.size = Pt(9.5)
    run.font.color.rgb = INK_2


def add_picture(doc, path: Path, width: float, caption: str) -> None:
    """Add a centred picture (width in inches) followed by its caption."""
    doc.add_picture(str(path), width=Inches(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_caption(doc, caption)


def add_bullets(doc, lines: list) -> None:
    """Add a simple bulleted list."""
    for line in lines:
        doc.add_paragraph(line, style="List Bullet")


def add_landscape_page(doc):
    """Start a new landscape page and return its section."""
    section = doc.add_section(WD_SECTION.NEW_PAGE)
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width, section.page_height = section.page_height, section.page_width
    return section


def add_portrait_page(doc):
    """Start a new portrait page and return its section."""
    section = doc.add_section(WD_SECTION.NEW_PAGE)
    section.orientation = WD_ORIENT.PORTRAIT
    section.page_width, section.page_height = section.page_height, section.page_width
    return section


def add_cover(doc, subtitle: str, extra_lines: list) -> None:
    """Add the cover page: title, subtitle, course and student placeholders."""
    for _ in range(5):
        doc.add_paragraph()
    title = doc.add_paragraph()
    run = title.add_run(PROJECT_TITLE)
    run.font.size = Pt(36)
    mark = doc.add_paragraph()
    rule = mark.add_run("———")
    rule.font.color.rgb = ACCENT
    rule.font.size = Pt(18)
    line = doc.add_paragraph()
    sub = line.add_run(subtitle)
    sub.font.size = Pt(16)
    sub.font.color.rgb = INK_2
    doc.add_paragraph()
    details = [COURSE, UNIVERSITY, "", "Student: [STUDENT NAME]", "PNR: [PNR]",
               "Instructor: " + INSTRUCTOR] + extra_lines
    for text in details:
        doc.add_paragraph(text).paragraph_format.space_after = Pt(2)
    doc.add_page_break()


# ------------------------------------------------------ requirements document


def add_users_section(doc) -> None:
    """Section 1: who uses the planner and what problem it solves."""
    doc.add_heading("1. Users and problem", level=1)
    doc.add_paragraph(
        "Kage Study Planner helps anyone with exams coming up decide how to split their study "
        "time. The user says how many hours a day they can study, adds each subject with its "
        "exam date and how hard it feels (1–5), and gets a day-by-day plan, total hours per "
        "subject, and a chart of the plan.")
    doc.add_paragraph(
        "Harder subjects get more time, and a subject gets extra weight in the last 7 days "
        "before its exam. Each subject is studied only until the day before its exam. "
        "“Kage” (影) means shade: a calm, quiet place to plan. The app is free, needs no "
        "account and works on a phone, so it suits school students, university students and "
        "adults taking certification exams.")
    add_table(doc, USERS_HEADER, USERS_ROWS, [2.1, 2.2, 2.2])


def add_front_end_section(doc) -> None:
    """Section 2: user tasks, the wireframe and the list of controls."""
    doc.add_heading("2. Front end and features", level=1)
    doc.add_paragraph(
        "The screen has two areas. The inputs are on the left and the plan is on the right. "
        "On a phone the two areas stack, with the inputs first.")
    doc.add_heading("2.1 User tasks", level=2)
    add_table(doc, TASKS_HEADER, TASKS_ROWS, [1.4, 2.1, 0.9, 2.1])
    doc.add_heading("2.2 Interface sketch", level=2)
    add_picture(doc, PHASE1 / "ui_sketch.png", 6.5,
                "Figure 1. Wireframe of the screen. Solid tags are inputs and buttons; "
                "outlined tags are outputs.")
    doc.add_heading("2.3 Controls", level=2)
    doc.add_paragraph("The interface has:")
    add_bullets(doc, [
        "4 text boxes: Hours per day, Start date, Subject, Exam date",
        "1 radio group: Difficulty (1 to 5)",
        "3 buttons: Start plan, Add subject, Build my plan",
        "6 outputs: Status, Subjects, Plan summary, Daily schedule, Plan chart, Download",
    ])
    doc.add_page_break()
    doc.add_paragraph("Inputs and buttons (tags match Figure 1):")
    add_table(doc, CONTROLS_HEADER, CONTROLS_ROWS[:8], [0.4, 1.9, 1.7, 2.5])
    doc.add_paragraph("Outputs:")
    add_table(doc, CONTROLS_HEADER, CONTROLS_ROWS[8:], [0.4, 1.9, 1.7, 2.5])


def add_back_end_section(doc) -> None:
    """Section 3: classes, the button map and the flowchart."""
    doc.add_page_break()
    doc.add_heading("3. Back end and button mapping", level=1)
    doc.add_heading("3.1 Class StudyPlan (base class, planner/models.py)", level=2)
    add_table(doc, BASE_CLASS_HEADER, BASE_CLASS_ROWS, [2.0, 1.3, 3.2])
    doc.add_heading("3.2 Class SmartStudyPlan(StudyPlan) (subclass)", level=2)
    add_table(doc, SUBCLASS_HEADER, SUBCLASS_ROWS, [2.3, 4.2])
    doc.add_paragraph(
        "The app always creates a SmartStudyPlan. Because build_schedule() calls "
        "self.weight(...), the subclass rule (the 7-day boost) is used without changing the "
        "loop in the base class.")
    doc.add_paragraph(
        "PlanInputError(ValueError), in planner/validation.py, is raised for every "
        "validation failure. Each callback catches it and shows its message in Status.")
    doc.add_page_break()
    doc.add_heading("3.3 Button map", level=2)
    add_table(doc, BUTTON_HEADER, BUTTON_ROWS, [1.0, 1.5, 2.0, 2.0], size=9)
    add_schedule_steps(doc)
    add_landscape_page(doc)
    doc.add_heading("3.5 Flowchart", level=2)
    add_picture(doc, PHASE1 / "flowchart.png", 9.0,
                "Figure 2. What happens after each button click, one row per button. Diamonds "
                "are decisions; a “yes” on any validation check stops with an error message "
                "and leaves the data unchanged.")


def add_schedule_steps(doc) -> None:
    """Section 3.4: the build_schedule() algorithm in plain steps."""
    doc.add_heading("3.4 Algorithm of build_schedule()", level=2)
    steps = [
        "Find the latest exam date among the subjects.",
        "Make the list of study days: every date from the start date up to the day before "
        "the latest exam (pandas.date_range).",
        "For each day (an explicit for loop): keep only the subjects whose exam is after "
        "that day. These are the active subjects.",
        "Ask each active subject for its weight on that day with self.weight(subject, day) "
        "and put the weights in a NumPy array.",
        "Share the day’s hours in proportion: hours = hours_per_day × weights ÷ weights.sum().",
        "Write those hours into that day’s row. Subjects that are not active get 0.",
        "Return the table as a pandas DataFrame (rows = dates, columns = subject names).",
    ]
    for step in steps:
        doc.add_paragraph(step, style="List Number")
    doc.add_paragraph(
        "Check that always holds: the sum of all hours equals hours per day × number of "
        "study days.")


def add_validation_section(doc) -> None:
    """Section 4: validation rules, output formats and two worked examples."""
    doc.add_heading("4. Validation and output formats", level=1)
    doc.add_heading("4.1 Validation rules and messages", level=2)
    doc.add_paragraph(
        "All checks live in planner/validation.py. When a check fails, nothing is saved and "
        "the user sees the exact message below, so they can correct the value and try again.")
    add_table(doc, VALIDATION_HEADER, VALIDATION_ROWS, [1.5, 1.7, 3.3])
    doc.add_page_break()
    doc.add_heading("4.2 Outputs and formats", level=2)
    add_table(doc, OUTPUTS_HEADER, OUTPUTS_ROWS, [1.1, 1.6, 3.8])
    add_valid_example(doc)
    add_invalid_example(doc)


def add_valid_example(doc) -> None:
    """Section 4.3: the worked example (test T1) with its expected results."""
    doc.add_heading("4.3 Valid example (test T1)", level=2)
    doc.add_paragraph("Start date 2026-12-01, 4 hours per day, then two subjects:")
    add_bullets(doc, [
        "Maths: difficulty 4, exam 2026-12-05 (study days 1–4 Dec)",
        "Physics: difficulty 2, exam 2026-12-11 (study days 1–10 Dec)",
    ])
    add_table(doc, EXAMPLE_HEADER, EXAMPLE_ROWS, [1.0, 1.9, 2.0, 0.8, 0.8])
    doc.add_paragraph(
        "Expected totals: Maths 11.67 h, Physics 28.33 h, all subjects 40.00 h "
        "(10 days × 4 h). On 1 Dec the plan shows Maths 3.00 h and Physics 1.00 h; on 4 Dec "
        "it shows Maths 2.67 h and Physics 1.33 h. The summary ends with: "
        "Start with: Maths today (3.00 h).")


def add_invalid_example(doc) -> None:
    """Section 4.4: the invalid-then-corrected example (test T7)."""
    doc.add_heading("4.4 Invalid example with correction (test T7)", level=2)
    add_table(doc, T7_HEADER, T7_ROWS, [0.5, 2.7, 3.3])
    doc.add_paragraph(
        "The text three cannot be turned into a number, so float() raises ValueError. "
        "The program catches it, raises PlanInputError with the message above, and the "
        "callback shows it in Status instead of crashing.")


def build_requirements() -> Path:
    """Build docs/phase1/requirements.docx and return its path."""
    doc = new_document()
    add_cover(doc, "Phase 1 — Problem and requirements", [])
    add_users_section(doc)
    add_front_end_section(doc)
    add_back_end_section(doc)
    add_portrait_page(doc)
    add_validation_section(doc)
    path = PHASE1 / "requirements.docx"
    doc.save(str(path))
    return path


# ------------------------------------------------------------ other outputs


def render_ui_sketch() -> Path:
    """Screenshot docs/phase1/ui_sketch.html into ui_sketch.png with Playwright."""
    from playwright.sync_api import sync_playwright

    source = PHASE1 / "ui_sketch.html"
    target = PHASE1 / "ui_sketch.png"
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        # device_scale_factor=2 doubles the pixels so the image is sharp in Word.
        page = browser.new_page(viewport={"width": 1400, "height": 900}, device_scale_factor=2)
        page.goto(source.as_uri())
        page.screenshot(path=str(target), full_page=True)
        browser.close()
    return target


def export_pdf(docx_path: Path) -> Path:
    """Convert a .docx to .pdf with LibreOffice if present, otherwise Microsoft Word."""
    docx_path = docx_path.resolve()
    pdf_path = docx_path.with_suffix(".pdf")
    soffice = shutil.which("soffice")
    if soffice:
        subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir",
                        str(docx_path.parent), str(docx_path)], check=True)
        return pdf_path
    # 17 is Word's code for the PDF file format.
    script = (
        "$word = New-Object -ComObject Word.Application; $word.Visible = $false; "
        f"$doc = $word.Documents.Open('{docx_path}', $false, $true); "
        f"$doc.SaveAs([ref] '{pdf_path}', [ref] 17); $doc.Close($false); $word.Quit()"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", script], check=True)
    return pdf_path


def main() -> None:
    """Run the job named on the command line."""
    job = sys.argv[1] if len(sys.argv) > 1 else "requirements"
    if job == "sketch":
        print("Wrote", render_ui_sketch())
    elif job == "requirements":
        print("Wrote", build_requirements())
    elif job == "pdf":
        print("Wrote", export_pdf(Path(sys.argv[2])))
    else:
        print("Unknown job:", job)


if __name__ == "__main__":
    main()
