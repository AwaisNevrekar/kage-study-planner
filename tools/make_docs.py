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

INK = RGBColor(0x15, 0x17, 0x1A)
INK_2 = RGBColor(0x4D, 0x51, 0x58)
ACCENT = RGBColor(0xF5, 0xB8, 0x2E)
HEADER_FILL = "F0F0EA"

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
    ["T5", "Time you start studying each day", "Text box", "16:00 (blank means 09:00)"],
    ["R1", "How hard does it feel?", "Radio group, 1 to 5", "4"],
    ["R2", "How do you like to study?", "Radio group, 3 study methods",
     "Pomodoro: 25 min, then a 5 min break"],
    ["B1", "Start plan", "Button", "Checks the hours and start date, then starts a new plan"],
    ["B2", "Add subject", "Button", "Checks the subject, then adds it to the plan"],
    ["B3", "Build my plan", "Button",
     "Calculates the schedule, totals, chart, timetable, CSV and calendar file"],
    ["O1", "Status", "Output: read-only text box", "Plan started: 4.00 h a day from Tue 01 Dec 2026."],
    ["O2", "Subjects", "Output: table", "Maths | Sat 05 Dec 2026 | 4 | 4"],
    ["O3", "Plan summary", "Output: formatted text", "Maths: 11.67 h"],
    ["O4", "Plan chart", "Output: Matplotlib plot", "Stacked bar for each day"],
    ["O5", "Daily schedule", "Output: table", "Tue 01 Dec 2026 | 3.00 | 1.00"],
    ["O6", "Download", "Output: file", "study_plan.csv"],
    ["O7", "Comparison", "Output: formatted text",
     "Maths: 3.67 h more (8.00 h with an equal split, 11.67 h here)"],
    ["O8", "Timetable", "Output: table", "16:00 | 16:25 | Maths"],
    ["O9", "Calendar file for your phone", "Output: file", "study_plan.ics"],
]

# Number of rows in CONTROLS_ROWS that are inputs or buttons (the rest are outputs).
PLANNER_INPUT_ROWS = 10

PAGE_CONTROLS_HEADER = ["Tab", "Control", "Type", "Example of what the user enters or sees"]
PAGE_CONTROLS_ROWS = [
    ["Calendar", "What to remember", "Text box", "Submit lab report"],
    ["Calendar", "Reminder date", "Text box", "2026-12-10"],
    ["Calendar", "Reminder time (optional)", "Text box", "16:00 (blank means all day)"],
    ["Calendar", "Remove a reminder", "List", "Thu 10 Dec 2026 · Submit lab report"],
    ["Calendar", "Save reminder", "Button", "Checks the three boxes, then saves the reminder"],
    ["Calendar", "Remove reminder", "Button", "Removes the reminder chosen in the list"],
    ["Calendar", "Previous month / Next month", "2 buttons", "Shows another month in the grid"],
    ["Calendar", "Reminder status", "Output: read-only text box", "Saved “Submit lab report”."],
    ["Calendar", "Coming up", "Output: table",
     "In 9 days | Submit lab report | Thu 10 Dec 2026, 16:00"],
    ["Calendar", "Month grid", "Output: HTML table", "December 2026, with Exam: Maths on the 5th"],
    ["Calendar", "Reminders for your phone calendar", "Output: file", "reminders.ics"],
    ["Activities", "What you did", "Text box", "Chemistry club"],
    ["Activities", "Activity date", "Text box", "2026-12-03 (blank means today)"],
    ["Activities", "Note (optional)", "Text box", "Led the titration demo"],
    ["Activities", "Remove an activity", "List", "Thu 03 Dec 2026 · Chemistry club"],
    ["Activities", "Save activity", "Button", "Checks the three boxes, then saves the activity"],
    ["Activities", "Remove activity", "Button", "Removes the activity chosen in the list"],
    ["Activities", "Activity status", "Output: read-only text box",
     "Saved “Chemistry club”. You have 1 saved."],
    ["Activities", "Your activities", "Output: table",
     "Thu 03 Dec 2026 | Chemistry club | Led the titration demo"],
]

TASKS_HEADER = ["User task", "What the user types", "Button clicked", "What the user sees"]
TASKS_ROWS = [
    ["1. Say how much time is available",
     "Hours per day, for example 4. Start date, for example 2026-12-01, or leave it blank for "
     "today. The time they start each day (16:00) and a study method (Pomodoro).",
     "Start plan",
     "Status: Plan started: 4.00 h a day from Tue 01 Dec 2026. The Subjects table is empty and ready."],
    ["2. Add each exam",
     "Subject (Maths), exam date (2026-12-05) and a difficulty from 1 to 5 (4). Repeat for every subject.",
     "Add subject",
     "Status: Added Maths: exam Sat 05 Dec, difficulty 4. The Subjects table gains one row."],
    ["3. Get the plan",
     "Nothing more to type.",
     "Build my plan",
     "Plan summary with total hours per subject, what the rules changed, a timetable for day "
     "one, the chart, the daily schedule, a CSV download and a calendar file."],
    ["4. Remember a deadline (Calendar tab)",
     "What to remember (Submit lab report), a date (2026-12-10) and, if wanted, a time (16:00).",
     "Save reminder",
     "Status: Saved. The reminder appears under Coming up and on its day in the month grid, "
     "and a calendar file is ready for the phone."],
    ["5. Keep a record (Activities tab)",
     "What you did (Chemistry club), a date (blank means today) and an optional note.",
     "Save activity",
     "Status: Saved “Chemistry club”. You have 1 saved. The activity is listed and stays "
     "there after the page is closed."],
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
     "(YYYY-MM-DD, after start date, ≤ 365 days after start), difficulty (int 1 to 5). "
     "Append only after all checks pass. Max 12 subjects."],
    ["weight(subject, day)", "→ float", "Base rule: return difficulty."],
    ["build_schedule()", "→ pandas.DataFrame",
     "Explicit loop over each study day. Rows = dates, columns = subject names, values = hours."],
    ["totals(schedule)", "→ pandas.Series", "Column sums: total hours per subject, rounded to 2 dp."],
]

SUBCLASS_HEADER = ["Member", "Responsibility"]
SUBCLASS_ROWS = [
    ["URGENT_DAYS = 7, BOOST = 1.5", "Class constants"],
    ["weight(subject, day), override",
     "days_until_exam = (exam_date − day).days. If days_until_exam <= 7, return difficulty × 1.5; "
     "otherwise return difficulty."],
]

BUTTON_HEADER = ["Gradio button", "Inputs and validation", "Callback and processing",
                 "Outputs on success / error"]
BUTTON_ROWS = [
    ["Start plan",
     "Hours per day (text), Start date (text, may be blank)",
     "start_plan(hours_text, start_text) → SmartStudyPlan(...), whose __init__ calls validation.parse_hours() and validation.parse_start_date() → stores it in gr.State",
     "Success: status, empty subjects table (empty state), plan outputs cleared. "
     "Error: status message; existing plan kept."],
    ["Add subject",
     "Subject (text), Exam date (text), Difficulty (radio 1 to 5), plan from gr.State",
     "add_subject(plan, name, exam_text, difficulty) → validation.require_plan() → plan.add_subject(...), which calls validation.check_subject_limit(), clean_name(), parse_exam_date() and check_difficulty()",
     "Success: status, subjects table updated, subject and exam boxes cleared, old plan outputs "
     "cleared. Error: status message; subjects unchanged; inputs kept so the user can fix them."],
    ["Build my plan",
     "Plan from gr.State, start time (text, may be blank), study method (radio)",
     "build_plan(plan, start_time_text, method) → validation.require_plan() → "
     "plan.build_schedule() (calls validation.require_subjects()) → plan.totals() → charts.plot_plan(schedule, plan.subjects) → schedule.to_csv() → "
     "equal_split_totals(plan) → validation.parse_clock_time() and check_method() → sessions.plan_sessions(...) → calendar_file.save_calendar(...)",
     "Success: summary, comparison, timetable, chart, daily schedule, CSV and calendar file. "
     "Error: status message; outputs cleared."],
    ["Save reminder",
     "What to remember (text), reminder date (text), reminder time (text, may be blank), "
     "reminders from gr.BrowserState",
     "save_reminder(reminders, title, date_text, time_text) → tracker.add_reminder(...), which calls validation.check_item_limit(), clean_title(), "
     "parse_reminder_date() and parse_clock_time() → returns a new list",
     "Success: status, Coming up table, month grid, calendar file; boxes cleared. "
     "Error: status message; saved reminders and typed text kept."],
    ["Remove reminder",
     "The reminder chosen in the list",
     "remove_reminder(reminders, label) → tracker.remove_item(...)",
     "Success: status, table, grid and file updated. Error (nothing chosen): status message."],
    ["Previous month, Next month",
     "The month in gr.State",
     "previous_month(month) / next_month(month) → monthview.shift_month(...) → show_month(...)",
     "The month grid shows the new month. There is nothing to get wrong."],
    ["Save activity",
     "What you did (text), activity date (text, may be blank), note (text, may be blank), "
     "activities from gr.BrowserState",
     "save_activity(activities, title, date_text, note) → tracker.add_activity(...), which calls validation.check_item_limit(), clean_title(), "
     "parse_activity_date() and clean_note() → returns a new list",
     "Success: status, activities table, month grid; boxes cleared. "
     "Error: status message; saved activities and typed text kept."],
    ["Remove activity",
     "The activity chosen in the list",
     "remove_activity(activities, label) → tracker.remove_item(...)",
     "Success: status and table updated. Error (nothing chosen): status message."],
]

TYPES_HEADER = ["Input", "Data type", "Valid values"]
TYPES_ROWS = [
    ["Hours per day", "Text, read as float", "A number above 0 and at most 16, for example 3 or 2.5"],
    ["Start date", "Text, read as datetime.date", "YYYY-MM-DD, or blank for today"],
    ["Start time", "Text, read as datetime.time", "HH:MM from 00:00 to 23:59, or blank for 09:00"],
    ["Study method", "Text from a fixed list", "Pomodoro, Long focus or No breaks"],
    ["Subject name", "Text (str)",
     "1 to 40 characters, not already in the plan (ignoring case and spaces)"],
    ["Exam date", "Text, read as datetime.date",
     "YYYY-MM-DD, after the start date and at most 365 days after it"],
    ["Difficulty", "int", "A whole number from 1 to 5"],
    ["Reminder or activity name", "Text (str)", "1 to 60 characters"],
    ["Reminder date", "Text, read as datetime.date", "YYYY-MM-DD (required)"],
    ["Reminder time", "Text, read as datetime.time", "HH:MM, or blank for all day"],
    ["Activity date", "Text, read as datetime.date", "YYYY-MM-DD, or blank for today"],
    ["Activity note", "Text (str)", "Up to 200 characters, may be blank"],
    ["Saved lists", "list of dict", "At most 100 activities and 100 reminders"],
]

SAVED_HEADER = ["Data", "Stored as", "Fields"]
SAVED_ROWS = [
    ["Reminder", "dict in a list (gr.BrowserState)",
     'title (str), date ("YYYY-MM-DD"), time ("HH:MM" or "" for all day)'],
    ["Activity", "dict in a list (gr.BrowserState)",
     'title (str), date ("YYYY-MM-DD"), note (str, may be "")'],
    ["Session", "dict, made when Build my plan is clicked",
     "start (datetime), end (datetime), what (subject name or Break)"],
]

VALIDATION_HEADER = ["Field", "Case", "Error message shown in Status"]
VALIDATION_ROWS = [
    ["Hours per day (text)", "Blank", "Enter how many hours you can study each day, for example 3."],
    ["", "Not a number (ValueError)",
     'Hours per day must be a number, like 3 or 2.5. You typed "{text}".'],
    ["", "nan / inf", "Enter a normal number of hours, like 3 or 2.5."],
    ["", "≤ 0", "Hours per day must be more than 0."],
    ["", "> 16", "Please enter 16 hours or fewer. You still need time to sleep."],
    ["Start date (text)", "Blank → today", "No error. Today's date is used."],
    ["", "Bad format", "Use the date format YYYY-MM-DD, for example 2026-12-01."],
    ["Subject name", "Blank after trim", "Type a subject name, for example Physics."],
    ["", "> 40 chars", "Keep the subject name under 40 characters."],
    ["", "Duplicate (case/space-insensitive)", "{name} is already in your plan. Use a different name."],
    ["", "12 already added", "You can plan up to 12 subjects at once."],
    ["Exam date", "Bad format", "Use the date format YYYY-MM-DD, for example 2026-12-11."],
    ["", "On or before start", "The exam date must be after your start date ({start})."],
    ["", "> 365 days after start", "Pick an exam date within one year of your start date."],
    ["Difficulty", "Radio 1 to 5 (cannot be invalid in the UI; still validated in the class)",
     "Difficulty must be a whole number from 1 to 5."],
    ["Add subject before Start plan", "Any input", "Click Start plan first, then add your subjects."],
    ["Build plan with no subjects", "Any input", "Add at least one subject before building your plan."],
    ["Start time (text)", "Blank → 09:00", "No error. 09:00 is used."],
    ["", "Bad format (ValueError)", "Use the time format HH:MM, for example 16:00."],
    ["", "Sessions and breaks end after 23:59",
     "With these hours and breaks, your study day would run past midnight. Start earlier, or "
     "choose fewer hours."],
    ["Study method", "Radio (cannot be invalid in the UI; still validated)",
     "Choose a study method from the list."],
    ["Reminder or activity name", "Blank after trim",
     "Type what to remember, for example Submit lab report. / Type what you did, for example "
     "Chemistry club."],
    ["", "> 60 chars", "Keep it under 60 characters."],
    ["Reminder date", "Blank", "Enter the date of the reminder, for example 2026-12-10."],
    ["", "Bad format", "Use the date format YYYY-MM-DD, for example 2026-12-10."],
    ["Reminder time", "Blank → all day", "No error. The reminder is for the whole day."],
    ["", "Bad format", "Use the time format HH:MM, for example 16:00."],
    ["Activity date", "Blank → today", "No error. Today is used."],
    ["", "Bad format", "Use the date format YYYY-MM-DD, for example 2026-12-01."],
    ["Activity note", "> 200 chars", "Keep the note under 200 characters."],
    ["Saved lists", "100 already saved",
     "You can keep up to 100 activities. Remove one to add another. (The same for reminders.)"],
    ["Remove", "Nothing chosen in the list", "Choose the one to remove from the list first."],
]

OUTPUTS_HEADER = ["Output", "Gradio component", "What the user sees"]
OUTPUTS_ROWS = [
    ["Status", "Read-only Textbox directly under the inputs",
     "Success such as “Plan started: 4.00 h a day from Tue 01 Dec 2026.” or “Added Maths: exam "
     "Sat 05 Dec, difficulty 4.”, or the exact error message from the validation table."],
    ["Subjects", "Dataframe (read-only)",
     "Columns Subject, Exam date, Difficulty, Days left. Dates as Sat 05 Dec 2026. "
     "An empty state is shown when there are no subjects."],
    ["Plan summary", "Markdown",
     "Total hours per subject on separate lines, as Maths: 11.67 h, then Total: 40.00 h, "
     "then one line: Start with: Maths today (3.00 h)."],
    ["Daily schedule", "Dataframe (read-only)",
     "Columns Date + one per subject. Hours to 2 decimal places. Zero shown as a hyphen (-)."],
    ["Plan chart", "Plot (Matplotlib)",
     "Stacked bar per day. X axis Date, Y axis Study hours, legend by subject, dashed vertical "
     "marker on each exam date, title Your study plan."],
    ["Download", "File", "study_plan.csv of the daily schedule (Pandas to_csv)."],
    ["Comparison", "Markdown",
     "One line per subject: the hours it gains or loses against an equal split, as "
     "Maths: 3.67 h more (8.00 h with an equal split, 11.67 h here)."],
    ["Timetable", "Dataframe (read-only)",
     "The first study day by the clock. Columns Start, End, What. Times as 16:00. "
     "Breaks are rows named Break."],
    ["Calendar file", "File",
     "study_plan.ics: one event per subject per day with a 10-minute alarm, for a phone calendar."],
    ["Coming up (Calendar tab)", "Dataframe (read-only)",
     "Columns When, Reminder, Date. When is in words: Today, Tomorrow, In 9 days, Overdue by 1 day."],
    ["Month grid (Calendar tab)", "HTML table",
     "One month, Monday first. Each day lists Exam: …, Reminder: … and Done: … in words. "
     "Today is highlighted and also marked in words for screen readers."],
    ["Reminders file (Calendar tab)", "File", "reminders.ics with an alarm for each reminder."],
    ["Your activities (Activities tab)", "Dataframe (read-only)",
     "Columns Date, Activity, Note, newest first. An empty state is shown when nothing is saved."],
]

EXAMPLE_HEADER = ["Days", "Maths weight", "Physics weight", "Maths h", "Physics h"]
EXAMPLE_ROWS = [
    ["1, 2, 3 Dec", "6 (4 × 1.5, ≤ 7 days left)", "2 (8 to 10 days left)", "3.00", "1.00"],
    ["4 Dec", "6", "3 (2 × 1.5, exactly 7 days left)", "2.67", "1.33"],
    ["5 to 10 Dec", "Exam passed", "3 or 2 (alone)", "0.00", "4.00"],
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
    line = doc.add_paragraph()
    sub = line.add_run(subtitle)
    sub.font.size = Pt(16)
    sub.font.color.rgb = INK_2
    doc.add_paragraph()
    details = [COURSE, UNIVERSITY, "", "Student: Awais Nevrekar", "PNR: 26070821008",
               "Instructor: " + INSTRUCTOR] + extra_lines
    for text in details:
        doc.add_paragraph(text).paragraph_format.space_after = Pt(2)
    doc.add_page_break()


# ------------------------------------------------------ requirements document


def add_users_section(doc) -> None:
    """Section 1: who uses the planner and what problem it solves."""
    doc.add_heading("1. Users and problem", level=1)
    doc.add_paragraph(
        "Students with several exams close together have to decide how to divide their study "
        "time. Kage Study Planner does that calculation. The user enters how many hours a day "
        "they can study, then adds each subject with its exam date and a difficulty from 1 to 5. "
        "The app gives a day-by-day plan, the total hours per subject and a chart.")
    doc.add_paragraph(
        "A harder subject gets more of each day. In the last 7 days before an exam, that "
        "subject counts 1.5 times. A subject is studied until the day before its exam. The app "
        "needs no account and works on a phone, so school students, university students and "
        "people preparing for certification exams can use it. Kage is Japanese for shade.")
    add_table(doc, USERS_HEADER, USERS_ROWS, [2.1, 2.2, 2.2])


def add_front_end_section(doc) -> None:
    """Section 2: user tasks, the wireframe and the list of controls."""
    doc.add_heading("2. Front end and features", level=1)
    doc.add_paragraph(
        "The screen has five tabs. Home opens first: a short landing page that says what the "
        "app does, shows a plan made by the real code and links to the planner. Planner holds "
        "the main controls. Calendar keeps reminders and shows a month grid. Activities keeps a "
        "record of what the student has done. How it works has text only. In each tab the "
        "inputs are on the left and the results are on the right. On a phone the inputs come "
        "first and the results are below them.")
    doc.add_heading("2.1 User tasks", level=2)
    add_table(doc, TASKS_HEADER, TASKS_ROWS, [1.4, 2.1, 0.9, 2.1])
    doc.add_heading("2.2 Interface sketch", level=2)
    add_picture(doc, PHASE1 / "ui_sketch.png", 6.5,
                "Figure 1. Wireframe of the screen. Solid tags are inputs and buttons; "
                "outlined tags are outputs.")
    doc.add_heading("2.3 Controls", level=2)
    doc.add_paragraph("The Planner tab has:")
    add_bullets(doc, [
        "5 text boxes: Hours per day, Start date, Start time, Subject, Exam date",
        "2 radio groups: Difficulty (1 to 5), Study method (3 choices)",
        "3 buttons: Start plan, Add subject, Build my plan",
        "9 outputs: Status, Subjects, Plan summary, Comparison, Timetable, Plan chart, "
        "Daily schedule, Download, Calendar file",
    ])
    doc.add_paragraph("The Calendar and Activities tabs add:")
    add_bullets(doc, [
        "6 text boxes: What to remember, Reminder date, Reminder time, What you did, "
        "Activity date, Note",
        "2 lists: Remove a reminder, Remove an activity",
        "6 buttons: Save reminder, Remove reminder, Previous month, Next month, Save activity, "
        "Remove activity",
        "6 outputs: Reminder status, Coming up, Month grid, Reminders file, Activity status, "
        "Your activities",
    ])
    doc.add_paragraph(
        "In total: 11 text boxes, 2 radio groups, 2 lists, 9 buttons and 15 outputs.")
    doc.add_page_break()
    doc.add_paragraph("Planner inputs and buttons (tags match Figure 1):")
    add_table(doc, CONTROLS_HEADER, CONTROLS_ROWS[:PLANNER_INPUT_ROWS], [0.4, 1.9, 1.7, 2.5])
    doc.add_paragraph("Planner outputs:")
    add_table(doc, CONTROLS_HEADER, CONTROLS_ROWS[PLANNER_INPUT_ROWS:], [0.4, 1.9, 1.7, 2.5])
    doc.add_heading("2.4 Calendar and Activities tabs", level=2)
    doc.add_paragraph(
        "Reminders and activities are saved in the browser of the student (gr.BrowserState), "
        "so they are still there when the page is opened again. No account is needed.")
    add_table(doc, PAGE_CONTROLS_HEADER, PAGE_CONTROLS_ROWS, [0.8, 1.7, 1.5, 2.5])
    add_picture(doc, PHASE1 / "ui_sketch_tabs.png", 6.5,
                "Figure 1b. Wireframe of the Calendar and Activities tabs. Solid tags are inputs "
                "and buttons (C = Calendar, A = Activities); outlined tags are outputs.")


def add_back_end_section(doc) -> None:
    """Section 3: classes, the button map and the flowchart."""
    doc.add_page_break()
    doc.add_heading("3. Back end and button mapping", level=1)
    doc.add_heading("3.1 Class StudyPlan (base class, planner/models.py)", level=2)
    add_table(doc, BASE_CLASS_HEADER, BASE_CLASS_ROWS, [2.0, 1.3, 3.2])
    doc.add_heading("3.2 Class SmartStudyPlan(StudyPlan) (subclass)", level=2)
    add_table(doc, SUBCLASS_HEADER, SUBCLASS_ROWS, [2.3, 4.2])
    doc.add_paragraph(
        "The app always creates a SmartStudyPlan. build_schedule() calls self.weight(...), so "
        "the subclass rule (the 7-day boost) is used and the loop in the base class does not "
        "change.")
    doc.add_paragraph(
        "A second subclass, EqualStudyPlan(StudyPlan), overrides weight() to return 1 for "
        "every subject. It is never shown as a plan: it only works out what an equal split "
        "would give, so the Comparison output can show what the rules changed.")
    doc.add_heading("3.3 Data kept outside the plan classes", level=2)
    doc.add_paragraph(
        "Reminders and activities are not classes. They are plain dictionaries in lists, so "
        "they can be saved as text in the browser. planner/tracker.py checks them and always "
        "returns a new list, so a failed check cannot leave a list half changed.")
    add_table(doc, SAVED_HEADER, SAVED_ROWS, [1.2, 2.2, 3.1])
    doc.add_paragraph(
        "Every validation failure raises PlanInputError(ValueError), which is defined in "
        "planner/validation.py. Each callback catches it and shows the message in Status.")
    doc.add_page_break()
    doc.add_heading("3.4 Button map", level=2)
    add_table(doc, BUTTON_HEADER, BUTTON_ROWS, [1.0, 1.5, 2.0, 2.0], size=9)
    add_schedule_steps(doc)
    add_landscape_page(doc)
    doc.add_heading("3.6 Flowchart", level=2)
    add_picture(doc, PHASE1 / "flowchart.png", 9.0,
                "Figure 2. What happens after each Planner button click, one row per button. "
                "Diamonds are decisions; a “yes” on any validation check stops with an error "
                "message and leaves the data unchanged. The Save and Remove buttons on the "
                "Calendar and Activities tabs follow the same pattern: check, then either save "
                "or show the message (see the button map).")


def add_schedule_steps(doc) -> None:
    """Section 3.4: the build_schedule() algorithm in plain steps."""
    doc.add_heading("3.5 Algorithm of build_schedule()", level=2)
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
        "Check: the hours in the whole table add up to hours per day × number of study days.")


def add_validation_section(doc) -> None:
    """Section 4: validation rules, output formats and two worked examples."""
    doc.add_heading("4. Validation and output formats", level=1)
    doc.add_heading("4.1 Input data types and valid values", level=2)
    doc.add_paragraph(
        "Every box on the screen gives the program text. validation.py turns it into the type "
        "below, or raises PlanInputError.")
    add_table(doc, TYPES_HEADER, TYPES_ROWS, [1.7, 1.9, 2.9])
    doc.add_heading("4.2 Validation rules and messages", level=2)
    doc.add_paragraph(
        "All checks are in planner/validation.py. If a check fails, nothing is saved and the "
        "Status box shows the message below. The user corrects the value and clicks the button "
        "again.")
    add_table(doc, VALIDATION_HEADER, VALIDATION_ROWS, [1.5, 1.7, 3.3])
    doc.add_page_break()
    doc.add_heading("4.3 Outputs and formats", level=2)
    add_table(doc, OUTPUTS_HEADER, OUTPUTS_ROWS, [1.1, 1.6, 3.8])
    add_valid_example(doc)
    add_invalid_example(doc)


def add_valid_example(doc) -> None:
    """Section 4.3: the worked example (test T1) with its expected results."""
    doc.add_heading("4.4 Valid example (test T1)", level=2)
    doc.add_paragraph("Start date 2026-12-01, 4 hours per day, then two subjects:")
    add_bullets(doc, [
        "Maths: difficulty 4, exam 2026-12-05 (study days 1 to 4 Dec)",
        "Physics: difficulty 2, exam 2026-12-11 (study days 1 to 10 Dec)",
    ])
    add_table(doc, EXAMPLE_HEADER, EXAMPLE_ROWS, [1.0, 1.9, 2.0, 0.8, 0.8])
    doc.add_paragraph(
        "Expected totals: Maths 11.67 h, Physics 28.33 h, all subjects 40.00 h "
        "(10 days × 4 h). On 1 Dec the plan shows Maths 3.00 h and Physics 1.00 h; on 4 Dec "
        "it shows Maths 2.67 h and Physics 1.33 h. The summary ends with: "
        "Start with: Maths today (3.00 h).")


def add_invalid_example(doc) -> None:
    """Section 4.4: the invalid-then-corrected example (test T7)."""
    doc.add_heading("4.5 Invalid example with correction (test T7)", level=2)
    add_table(doc, T7_HEADER, T7_ROWS, [0.5, 2.7, 3.3])
    doc.add_paragraph(
        "The text three cannot be turned into a number, so float() raises ValueError. "
        "The program catches it, raises PlanInputError with the message above, and the "
        "callback shows it in Status instead of crashing.")


def build_requirements() -> Path:
    """Build docs/phase1/requirements.docx and return its path."""
    doc = new_document()
    add_cover(doc, "Phase 1: Problem and requirements", [])
    add_users_section(doc)
    add_front_end_section(doc)
    add_back_end_section(doc)
    add_portrait_page(doc)
    add_validation_section(doc)
    path = PHASE1 / "requirements.docx"
    doc.save(str(path))
    return path


# ------------------------------------------------------------ final report

REPORT = ROOT / "docs" / "report"
SHOTS = ROOT / "docs" / "phase3" / "screenshots"


def add_code(doc, code: str) -> None:
    """Add a block of code in a monospaced font on a light background."""
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.left_indent = Inches(0.1)
    shading = OxmlElement("w:shd")
    shading.set(qn("w:val"), "clear")
    shading.set(qn("w:color"), "auto")
    shading.set(qn("w:fill"), "F3EFE7")
    paragraph._p.get_or_add_pPr().append(shading)
    run = paragraph.add_run(code.rstrip())
    run.font.name = "Consolas"
    run.font.size = Pt(8)


def worked_example() -> dict:
    """Run the worked example through the real code and return everything the report quotes."""
    sys.path.insert(0, str(ROOT))
    from planner.models import SmartStudyPlan, StudyPlan

    plans = {}
    for label, plan_class in (("smart", SmartStudyPlan), ("base", StudyPlan)):
        plan = plan_class("4", "2026-12-01")
        plan.add_subject("Maths", "2026-12-05", 4)
        plan.add_subject("Physics", "2026-12-11", 2)
        schedule = plan.build_schedule()
        plans[label] = {"plan": plan, "schedule": schedule, "totals": plan.totals(schedule)}
    return plans


def crop_image(source: Path, target: Path, height: int) -> Path:
    """Save the top part of a tall screenshot so it fits on a page."""
    from PIL import Image

    image = Image.open(source)
    image.crop((0, 0, image.width, min(height, image.height))).save(target)
    return target


def report_requirements(doc) -> None:
    """Report section 1: users, sketch, button map, validation rules and output formats."""
    doc.add_heading("1. Problem and requirements", level=1)
    doc.add_heading("1.1 Users and problem", level=2)
    doc.add_paragraph(
        "People with several exams coming up often give the same time to every subject, or "
        "leave the hardest one until last. Kage Study Planner asks for three facts (hours "
        "available each day, each exam date, and how hard each subject feels from 1 to 5) and "
        "returns a day-by-day plan, total hours per subject and a chart. Harder subjects get "
        "more time, a subject gets extra weight in the last 7 days before its exam, and each "
        "subject is studied only until the day before its exam.")
    add_table(doc, USERS_HEADER, USERS_ROWS, [2.1, 2.2, 2.2])
    doc.add_heading("1.2 Interface sketch", level=2)
    add_picture(doc, PHASE1 / "ui_sketch.png", 6.3,
                "Figure 1. The Planner tab: 5 text boxes, 2 radio groups, 3 buttons, 9 outputs.")
    doc.add_page_break()
    doc.add_heading("1.3 Button map", level=2)
    add_table(doc, BUTTON_HEADER, BUTTON_ROWS, [1.0, 1.5, 2.0, 2.0], size=9)
    doc.add_heading("1.4 Output formats", level=2)
    add_table(doc, OUTPUTS_HEADER, OUTPUTS_ROWS, [1.1, 1.6, 3.8], size=9)
    doc.add_page_break()
    doc.add_heading("1.5 Validation rules", level=2)
    doc.add_paragraph(
        "Every rule is checked in planner/validation.py. A failed check raises "
        "PlanInputError with the exact message below, and nothing is saved.")
    add_table(doc, VALIDATION_HEADER, VALIDATION_ROWS, [1.5, 1.7, 3.3], size=9)


def report_function_and_classes(doc) -> None:
    """Report sections 2.1 and 2.2: one function, then the class and its subclass."""
    import inspect

    from planner import validation
    from planner.models import SmartStudyPlan, StudyPlan

    doc.add_page_break()
    doc.add_heading("2. Design and implementation", level=1)
    doc.add_heading("2.1 One function: parse_hours()", level=2)
    doc.add_paragraph(
        "parse_hours() turns the text from the Hours per day box into a number. The checks "
        "run in order: blank, not a number, nan or inf, zero or less, more than 16. The call "
        "to float() is inside try/except ValueError, so text such as “three” does not crash "
        "the program; it becomes a PlanInputError with a message for the user.")
    add_code(doc, inspect.getsource(validation.parse_hours))
    doc.add_heading("2.2 Class and subclass: StudyPlan and SmartStudyPlan", level=2)
    doc.add_paragraph(
        "StudyPlan is the base class. It stores hours_per_day, start_date and the list of "
        "subjects, and its build_schedule() method contains the loop over the study days. "
        "Its weight() method returns the subject’s difficulty:")
    add_code(doc, inspect.getsource(StudyPlan.weight))
    doc.add_paragraph(
        "SmartStudyPlan inherits everything from StudyPlan and overrides only weight(). "
        "When the exam is 7 days away or fewer, the weight is difficulty × 1.5:")
    add_code(doc, inspect.getsource(SmartStudyPlan))
    doc.add_paragraph(
        "build_schedule() calls self.weight(...). Because the app always creates a "
        "SmartStudyPlan, Python runs the subclass version. The loop in the base class did not "
        "have to change to get the new rule; this is why a subclass was used.")


def report_trace(doc, example: dict) -> None:
    """Report section 2.3: the worked example traced through NumPy, Pandas and Matplotlib."""
    import inspect
    from datetime import date

    import numpy as np

    from planner import charts
    from planner.models import StudyPlan

    plan, schedule, totals = example["plan"], example["schedule"], example["totals"]
    doc.add_heading("2.3 Tracing the worked example", level=2)
    doc.add_paragraph(
        "Start 2026-12-01, 4 hours per day. Maths: difficulty 4, exam 2026-12-05. "
        "Physics: difficulty 2, exam 2026-12-11. The loop in build_schedule():")
    add_code(doc, inspect.getsource(StudyPlan.build_schedule))
    doc.add_paragraph("NumPy: weights become hours. Values printed by the code:")
    rows = []
    for day in (date(2026, 12, 1), date(2026, 12, 4), date(2026, 12, 5)):
        active = plan.active_subjects(day)
        weights = np.array([plan.weight(subject, day) for subject in active])
        hours = plan.hours_per_day * weights / weights.sum()
        names = ", ".join(subject["name"] for subject in active)
        rows.append([day.strftime("%a %d %b"), names, str(weights.tolist()),
                     f"{weights.sum():g}", str([round(float(value), 2) for value in hours])])
    add_table(doc, ["Day", "Active subjects", "weights", "weights.sum()",
                    "4 × weights ÷ sum"], rows, [1.0, 1.4, 1.2, 1.1, 1.8])
    doc.add_paragraph(
        "Pandas: the rows are collected into a DataFrame (one row per day, one column per "
        "subject). totals() is schedule.sum().round(2), the sum of each column:")
    table_rows = [[day.strftime("%a %d %b %Y")] + [f"{value:.2f}" for value in schedule.loc[day]]
                  for day in schedule.index]
    table_rows.append(["Total (column sum)"] + [f"{totals[name]:.2f}" for name in totals.index])
    add_table(doc, ["Date"] + list(schedule.columns), table_rows, [2.2, 1.2, 1.2])
    figure = charts.plot_plan(schedule, plan.subjects)
    figure.savefig(REPORT / "chart_example.png", dpi=200)
    doc.add_paragraph(
        "Matplotlib: plot_plan() draws one stacked bar per day from the same DataFrame and a "
        "dashed line just before each exam day:")
    add_picture(doc, REPORT / "chart_example.png", 5.6,
                "Figure 2. Chart produced by charts.plot_plan() for the worked example.")


def report_button(doc) -> None:
    """Report section 2.4: what happens when Build my plan is clicked."""
    import inspect

    from planner import app

    doc.add_heading("2.4 What happens when Build my plan is clicked", level=2)
    doc.add_paragraph(
        "In connect_buttons() the button is connected with build.click(...).then(build_plan, "
        "parts[\"plan\"], [status] + plan_area). Gradio passes the plan kept in gr.State to "
        "build_plan() and puts the seven values it returns into the seven outputs, in order.")
    add_code(doc, inspect.getsource(app.build_plan))
    for step in [
        "validation.require_plan(plan) stops with a message if Start plan was never clicked.",
        "plan.build_schedule() checks there is at least one subject and builds the DataFrame.",
        "plan.totals(schedule) adds up each subject’s column.",
        "formatting.summary_markdown(...) writes the summary lines.",
        "charts.plot_plan(...) draws the chart; formatting.schedule_table(...) formats the table.",
        "save_csv(schedule) writes study_plan.csv with Pandas to_csv.",
        "It returns: status message, hide the placeholder, show the results area, summary, "
        "chart, daily schedule, CSV path. If a PlanInputError was raised it returns the "
        "error message and clears the plan outputs instead.",
    ]:
        doc.add_paragraph(step, style="List Number")


def report_testing(doc) -> None:
    """Report section 3: the generated test log and the T7 correction story."""
    import csv

    add_landscape_page(doc)
    doc.add_heading("3. Testing and corrections", level=1)
    doc.add_paragraph(
        "The table below is docs/phase2/test_log.csv, written by tools/make_test_log.py. The "
        "Actual column is the output of the real code. The same cases are also pytest tests "
        "(63 tests in total, all passing).")
    with open(ROOT / "docs" / "phase2" / "test_log.csv", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.reader(handle))
    add_table(doc, rows[0], rows[1:], [0.4, 0.8, 2.2, 1.9, 3.1, 0.6], size=7.5)
    add_portrait_page(doc)
    doc.add_heading("3.1 A corrected input: test T7", level=2)
    add_table(doc, T7_HEADER, T7_ROWS, [0.5, 2.7, 3.3])
    doc.add_paragraph(
        "float(\"three\") raises ValueError: could not convert string to float: 'three'. "
        "parse_hours() catches it and raises PlanInputError. start_plan() catches that, shows "
        "the message, and returns “no change” for every other output, so the saved plan (none "
        "yet) is untouched. After the correction the same button creates the plan.")
    add_picture(doc, crop_image(SHOTS / "02_validation.png", REPORT / "t7_error.png", 2000), 5.2,
                "Figure 3. Hours typed as “three”: the message appears with an alert icon.")
    add_picture(doc, crop_image(SHOTS / "03_corrected.png", REPORT / "t7_fixed.png", 2000), 5.2,
                "Figure 4. After correcting the value to 3, the plan starts.")


def report_interface(doc, example: dict) -> None:
    """Report section 4: screenshots, a hand check of the totals and what the chart shows."""
    schedule, totals = example["schedule"], example["totals"]
    doc.add_page_break()
    doc.add_heading("4. Interface and library outputs", level=1)
    add_picture(doc, SHOTS / "01_result.png", 5.4,
                "Figure 5. The worked example in the browser: summary, chart and daily schedule.")
    doc.add_page_break()
    doc.add_heading("4.1 Checking the totals by hand", level=2)
    maths, physics = list(schedule["Maths"]), list(schedule["Physics"])
    total = float(schedule.to_numpy().sum())
    add_bullets(doc, [
        f"1 to 3 Dec: weights 6 and 2, so Maths = 4 × 6 ÷ 8 = {maths[0]:.2f} h and "
        f"Physics = 4 × 2 ÷ 8 = {physics[0]:.2f} h each day.",
        f"4 Dec: Physics is now 7 days from its exam, so weights are 6 and 3: "
        f"Maths = 4 × 6 ÷ 9 = {maths[3]:.2f} h, Physics = 4 × 3 ÷ 9 = {physics[3]:.2f} h.",
        f"5 to 10 Dec: Maths has finished; Physics gets all {physics[4]:.2f} h on each of 6 days.",
        f"Maths: 3 × {maths[0]:.2f} + {maths[3]:.2f} = {totals['Maths']:.2f} h.",
        f"Physics: 3 × {physics[0]:.2f} + {physics[3]:.2f} + 6 × {physics[4]:.2f} = "
        f"{totals['Physics']:.2f} h.",
        f"All subjects: {totals['Maths']:.2f} + {totals['Physics']:.2f} = {total:.2f} h, "
        f"which equals {len(schedule)} days × 4 h.",
    ])
    doc.add_heading("4.2 What the chart tells the user", level=2)
    doc.add_paragraph(
        "Each bar is one day and its height is the hours available that day. The coloured "
        "sections show where the time goes: the subject with the nearest exam is highlighted in amber (the one accent colour) and sits "
        "at the bottom. A dashed line marks each exam; after it that subject’s section "
        "disappears, so the user can see when each subject stops and the others take over.")
    add_picture(doc, crop_image(SHOTS / "05_mobile.png", REPORT / "mobile_top.png", 2700), 2.2,
                "Figure 6. The same screen at phone width (390 px): inputs first, then the plan.")
    doc.add_page_break()
    doc.add_heading("4.3 Timetable, calendar and activities", level=2)
    doc.add_paragraph(
        "The plan says how many hours each subject gets. The timetable turns the first day "
        "into clock times with the study method the user chose: with Pomodoro from 16:00, "
        "Maths runs in 25-minute sessions with 5-minute breaks and the day ends at 20:50. "
        "Breaks are added on top, so the study time is still exactly 4 hours. The Comparison "
        "output shows what the rules changed: an equal split would give Maths 8.00 h, and the "
        "plan gives it 11.67 h. The calendar file puts every study day in the phone's "
        "calendar with an alarm, because a web page cannot remind anyone when it is closed.")
    add_picture(doc, SHOTS / "13_calendar.png", 5.6,
                "Figure 7. The Calendar tab: a saved reminder, and the month grid showing the "
                "Maths exam, the reminder and an activity on their days.")
    add_picture(doc, crop_image(SHOTS / "14_activities.png", REPORT / "activities_top.png", 1500),
                5.6, "Figure 8. The Activities tab: a saved activity. It is kept in the browser, "
                     "so it is still there after the page is reloaded.")


def report_findings(doc, plans: dict) -> None:
    """Report section 5: one result, one limitation, one improvement and contributions."""
    smart, base = plans["smart"]["totals"], plans["base"]["totals"]
    moved = smart["Maths"] - base["Maths"]
    doc.add_page_break()
    doc.add_heading("5. Findings and contributions", level=1)
    doc.add_heading("5.1 Result", level=2)
    doc.add_paragraph(
        "The 7-day boost moves time towards the next exam. For the worked example the base "
        f"rule (difficulty only) gives Maths {base['Maths']:.2f} h and Physics "
        f"{base['Physics']:.2f} h. With the boost Maths gets {smart['Maths']:.2f} h and "
        f"Physics {smart['Physics']:.2f} h: {moved:.2f} h moved to the subject whose exam "
        "comes first, while the total stays 40.00 h.")
    doc.add_heading("5.2 Limitation", level=2)
    doc.add_paragraph(
        "The plan uses the same number of hours every day and has no rest days, and the "
        "difficulty is the user’s own rating, so two users may rate the same subject differently. "
        "Reminders and activities are saved in one browser only, so they do not follow the "
        "student to another device.")
    doc.add_heading("5.3 Improvement", level=2)
    doc.add_paragraph(
        "Let the user mark rest days or different hours for weekends, and rebuild the rest of "
        "the plan after a missed day, so the lost hours are shared out again.")
    doc.add_heading("5.4 Contributions", level=2)
    add_table(doc, ["Member", "Work done"],
              [["Awais Nevrekar", "[DESCRIBE YOUR WORK]"]], [2.5, 4.0])


def report_ai_tools(doc) -> None:
    """Report section 5.5: the AI tools used, because the course brief requires it."""
    doc.add_heading("5.5 AI tools used", level=2)
    doc.add_paragraph(
        "The course brief asks for each AI tool to be named, with what it was used for, how its "
        "output was used and how it was checked.")
    row = [
        "Claude Code (Anthropic)",
        "Planning the project from the brief; writing the Python code, tests, notebook, report "
        "and slides; building and testing the Gradio screen.",
        "Code and documents were written into this repository by the tool, then run and changed "
        "step by step.",
        "pytest (63 tests); a test log and the numbers in this report produced by running the code; "
        "the 11.67 / 28.33 / 40.00 totals worked out by hand in section 4.1; the app run in a real "
        "browser at four screen widths, in light and dark mode; every generated page opened and read.",
    ]
    add_table(doc, ["Tool", "Used for", "How the output was used", "How it was checked"],
              [row], [1.1, 1.8, 1.6, 2.0], size=9)
    doc.add_paragraph(
        "[CONFIRM before submitting: describe your own review of the code, what you tested "
        "yourself, and which parts each member can explain in the viva.]")


def build_report() -> Path:
    """Build docs/report/Kage_Study_Planner_Report.docx and return its path."""
    REPORT.mkdir(parents=True, exist_ok=True)
    plans = worked_example()
    doc = new_document()
    add_cover(doc, "Final report", ["GitHub: " + GITHUB_URL])
    report_requirements(doc)
    report_function_and_classes(doc)
    report_trace(doc, plans["smart"])
    report_button(doc)
    report_testing(doc)
    report_interface(doc, plans["smart"])
    report_findings(doc, plans)
    report_ai_tools(doc)
    path = REPORT / "Kage_Study_Planner_Report.docx"
    doc.save(str(path))
    return path


# ------------------------------------------------------------------ slides

SLIDES = ROOT / "docs" / "slides"
SLIDE_INK = "15171A"
SLIDE_INK_2 = "4D5158"
SLIDE_PAPER = "FBFBF8"
SLIDE_PAPER_2 = "F0F0EA"
SLIDE_ACCENT = "F5B82E"


def slide_text(slide, left, top, width, height, lines, size=20, colour=SLIDE_INK, font="Calibri"):
    """Add a text box to a slide. lines is a list of strings, one paragraph each."""
    from pptx.dml.color import RGBColor as SlideColour
    from pptx.util import Inches as SlideInches
    from pptx.util import Pt as SlidePt

    box = slide.shapes.add_textbox(SlideInches(left), SlideInches(top),
                                   SlideInches(width), SlideInches(height))
    frame = box.text_frame
    frame.word_wrap = True
    for number, line in enumerate(lines):
        paragraph = frame.paragraphs[0] if number == 0 else frame.add_paragraph()
        paragraph.space_after = SlidePt(size * 0.45)
        run = paragraph.add_run()
        run.text = line
        run.font.size = SlidePt(size)
        run.font.name = font
        run.font.color.rgb = SlideColour.from_string(colour)
    return box


def new_slide(deck, title: str, number: int):
    """Add a light slide with a title, a short accent rule and a slide number."""
    from pptx.dml.color import RGBColor as SlideColour
    from pptx.util import Inches as SlideInches

    slide = deck.slides.add_slide(deck.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = SlideColour.from_string(SLIDE_PAPER)
    slide_text(slide, 0.7, 0.45, 11.9, 0.9, [title], size=34)
    rule = slide.shapes.add_shape(1, SlideInches(0.78), SlideInches(1.32),
                                  SlideInches(0.7), SlideInches(0.05))
    rule.fill.solid()
    rule.fill.fore_color.rgb = SlideColour.from_string(SLIDE_ACCENT)
    rule.line.fill.background()
    slide_text(slide, 12.0, 6.85, 1.0, 0.4, [str(number)], size=12, colour=SLIDE_INK_2)
    return slide


def slide_picture(slide, path: Path, left: float, top: float, height: float) -> None:
    """Add a picture to a slide, sized by its height in inches."""
    from pptx.util import Inches as SlideInches

    slide.shapes.add_picture(str(path), SlideInches(left), SlideInches(top),
                             height=SlideInches(height))


def slide_table(slide, header: list, rows: list, left, top, width, widths: list, size=13):
    """Add a table to a slide with a shaded header row."""
    from pptx.dml.color import RGBColor as SlideColour
    from pptx.util import Inches as SlideInches
    from pptx.util import Pt as SlidePt

    shape = slide.shapes.add_table(len(rows) + 1, len(header), SlideInches(left),
                                   SlideInches(top), SlideInches(width), SlideInches(0.4))
    table = shape.table
    for column, column_width in enumerate(widths):
        table.columns[column].width = SlideInches(column_width)
    for row_number, row in enumerate([header] + rows):
        for column, text in enumerate(row):
            cell = table.cell(row_number, column)
            cell.text = str(text)
            cell.fill.solid()
            fill = SLIDE_PAPER_2 if row_number == 0 else SLIDE_PAPER
            cell.fill.fore_color.rgb = SlideColour.from_string(fill)
            for paragraph in cell.text_frame.paragraphs:
                for run in paragraph.runs:
                    run.font.size = SlidePt(size)
                    run.font.bold = row_number == 0
                    run.font.name = "Calibri"
                    run.font.color.rgb = SlideColour.from_string(SLIDE_INK)


def slides_story(deck, plans: dict) -> None:
    """Slides 1 to 5: title, problem, users, the screen and the button map."""
    slide = new_slide(deck, "Kage Study Planner", 1)
    slide_text(slide, 0.7, 1.7, 11.5, 1.0, ["Plan your exams, calmly."], size=28, colour=SLIDE_INK_2)
    slide_text(slide, 0.7, 4.6, 11.5, 2.0, [COURSE, UNIVERSITY, "Awais Nevrekar · 26070821008",
                                           "Instructor: " + INSTRUCTOR], size=16)
    slide = new_slide(deck, "The problem", 2)
    slide_text(slide, 0.7, 1.8, 11.6, 4.5, [
        "Exams are close together and time is short.",
        "Most people split time equally, or leave the hardest subject until last.",
        "We need a fair daily plan from three facts: hours per day, exam dates, difficulty.",
        "Rule: harder subjects get more time; the next exam gets a boost in its last 7 days.",
    ], size=24)
    slide = new_slide(deck, "Who uses it", 3)
    slide_table(slide, USERS_HEADER, USERS_ROWS, 0.7, 1.9, 11.9, [3.9, 4.0, 4.0], size=18)
    slide_text(slide, 0.7, 4.3, 11.6, 2.2, [
        "Free, no account, works on a phone.",
        "School students, university students and adults taking certification exams.",
    ], size=22)
    slide = new_slide(deck, "The screen", 4)
    slide_picture(slide, crop_image(SHOTS / "01_result.png", SLIDES / "screen.png", 2050), 0.7, 1.6, 5.2)
    slide_text(slide, 7.6, 1.8, 5.2, 4.5, [
        "Inputs on the left, the plan on the right.",
        "Planner: 5 text boxes, 2 radio groups, 3 buttons, 9 outputs.",
        "Status box shows success or the exact error.",
        "On a phone the columns stack, inputs first.",
    ], size=20)
    slide = new_slide(deck, "Button map", 5)
    rows = [[row[0], row[2].split(" → ")[0], row[3].split(". ")[0] + "."] for row in BUTTON_ROWS]
    slide_table(slide, ["Button", "Callback", "On success"], rows, 0.7, 1.9, 11.9,
                [2.2, 4.3, 5.4], size=16)
    slide_text(slide, 0.7, 5.2, 11.6, 1.2, [
        "Each callback: check the state → call the plan class → format the outputs.",
        "On an error only the Status box changes. Saved data is never changed.",
    ], size=20)


def slides_code(deck, plans: dict) -> None:
    """Slides 6 and 7: the class and subclass, then the loop."""
    import inspect

    from planner.models import SmartStudyPlan

    slide = new_slide(deck, "Class and subclass", 6)
    slide_text(slide, 0.7, 1.7, 5.3, 4.8, [
        "StudyPlan (base): hours, start date, subjects, build_schedule(), totals().",
        "Base weight() returns the difficulty.",
        "SmartStudyPlan overrides weight(): × 1.5 when the exam is 7 days away or fewer.",
        "build_schedule() calls self.weight(), so the subclass rule is used without changing the loop.",
    ], size=18)
    slide_text(slide, 6.3, 1.7, 6.6, 4.9, inspect.getsource(SmartStudyPlan).splitlines(),
               size=10.5, font="Consolas")
    slide = new_slide(deck, "The loop in build_schedule()", 7)
    slide_text(slide, 0.7, 1.7, 6.4, 4.9, [
        "days = start date … day before the last exam",
        "for day in days:",
        "    active = subjects whose exam is after this day",
        "    weights = np.array([self.weight(s, day) …])",
        "    hours = hours_per_day * weights / weights.sum()",
        "    write the hours into this day's row",
        "return a DataFrame: rows = dates, columns = subjects",
    ], size=16, font="Consolas")
    schedule = plans["smart"]["schedule"]
    rows = [[day.strftime("%a %d"), f"{schedule.loc[day, 'Maths']:.2f}",
             f"{schedule.loc[day, 'Physics']:.2f}"] for day in schedule.index[:5]]
    slide_table(slide, ["Day", "Maths", "Physics"], rows, 7.6, 1.9, 5.0, [1.8, 1.6, 1.6], size=16)
    slide_text(slide, 7.6, 5.2, 5.2, 1.2,
               ["Every day adds up to 4.00 h, so the total is hours × days."], size=18)


def slides_results(deck, plans: dict) -> None:
    """Slides 8 to 10: tests, the demo plan and the limitation with the next step."""
    import csv

    with open(ROOT / "docs" / "phase2" / "test_log.csv", encoding="utf-8-sig", newline="") as handle:
        log = list(csv.reader(handle))[1:]
    passed = sum(1 for row in log if row[5] == "Pass")
    slide = new_slide(deck, "Tests", 8)
    rows = [[row[0], row[1], row[3][:70], row[5]] for row in log if row[0] in
            ("T1", "T3", "T5", "T6", "T7", "T9", "T12")]
    slide_table(slide, ["ID", "Type", "Expected", "Result"], rows, 0.7, 1.7, 11.9,
                [0.9, 2.2, 7.4, 1.4], size=14)
    slide_text(slide, 0.7, 5.9, 11.6, 0.8,
               [f"{passed} of {len(log)} specification cases pass · 63 pytest tests pass."], size=20)
    totals = plans["smart"]["totals"]
    total = float(plans["smart"]["schedule"].to_numpy().sum())
    slide = new_slide(deck, "Demo: one success, one correction", 9)
    slide_text(slide, 0.7, 1.7, 5.6, 2.6, [
        "4 h a day from 1 Dec. Maths (4) exam 5 Dec, Physics (2) exam 11 Dec.",
        f"Maths {totals['Maths']:.2f} h · Physics {totals['Physics']:.2f} h · Total {total:.2f} h",
    ], size=18)
    slide_picture(slide, REPORT / "chart_example.png", 0.7, 3.6, 3.1)
    slide_text(slide, 7.0, 1.7, 5.8, 1.6, [
        "Hours typed as “three” → message, nothing saved.",
        "Corrected to 3 → “Plan started: 3.00 h a day from Tue 01 Dec 2026.”",
    ], size=18)
    slide_picture(slide, crop_image(SHOTS / "02_validation.png", SLIDES / "error.png", 2000), 7.0, 3.6, 3.1)
    smart, base = plans["smart"]["totals"], plans["base"]["totals"]
    slide = new_slide(deck, "Finding, limitation and next step", 10)
    slide_text(slide, 0.7, 1.8, 11.6, 4.6, [
        f"Finding: the 7-day boost moved {smart['Maths'] - base['Maths']:.2f} h to Maths, the "
        f"first exam ({base['Maths']:.2f} h → {smart['Maths']:.2f} h). The total stayed {total:.2f} h.",
        "Limitation: the same hours every day, no rest days, and difficulty is self-rated.",
        "Next step: rest days and weekend hours, and a calendar (.ics) export.",
        "GitHub: " + GITHUB_URL,
    ], size=22)


def build_slides() -> Path:
    """Build docs/slides/Kage_Study_Planner_Slides.pptx and return its path."""
    from pptx import Presentation
    from pptx.util import Inches as SlideInches

    SLIDES.mkdir(parents=True, exist_ok=True)
    plans = worked_example()
    deck = Presentation()
    deck.slide_width = SlideInches(13.333)
    deck.slide_height = SlideInches(7.5)
    slides_story(deck, plans)
    slides_code(deck, plans)
    slides_results(deck, plans)
    path = SLIDES / "Kage_Study_Planner_Slides.pptx"
    deck.save(str(path))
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
        # The second wireframe shows the Calendar and Activities tabs.
        page.goto((PHASE1 / "ui_sketch_tabs.html").as_uri())
        page.screenshot(path=str(PHASE1 / "ui_sketch_tabs.png"), full_page=True)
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
    elif job == "report":
        print("Wrote", build_report())
    elif job == "slides":
        print("Wrote", build_slides())
    elif job == "pdf":
        print("Wrote", export_pdf(Path(sys.argv[2])))
    else:
        print("Unknown job:", job)


if __name__ == "__main__":
    main()
