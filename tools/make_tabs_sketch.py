"""Write docs/phase1/ui_sketch_tabs.html: the wireframe of the Calendar and Activities tabs.

It reuses the styles of docs/phase1/ui_sketch.html. make_docs.py renders it to a PNG.
Usage (from the project root): python tools/make_tabs_sketch.py
"""

from pathlib import Path

PHASE1 = Path(__file__).resolve().parent.parent / "docs" / "phase1"

TABS_ROW = ('<div class="tabs"{style}><span class="tab">Home</span><span class="tab">Planner</span>'
            '<span class="tab{cal}">Calendar</span><span class="tab{act}">Activities</span>'
            '<span class="tab">How it works</span></div>')

CALENDAR = """
  <div class="cols">
    <div class="left">
      <div class="col-title">Inputs</div>
      <label><span class="tag">C1</span>What to remember</label><div class="box">e.g. Submit lab report</div>
      <div class="pair">
        <div><label><span class="tag">C2</span>Reminder date</label><div class="box">YYYY-MM-DD</div></div>
        <div><label><span class="tag">C3</span>Reminder time (optional)</label><div class="box">HH:MM</div></div>
      </div>
      <div class="btn primary"><span class="tag o">C4</span>Save reminder</div>
      <div class="out"><span class="tag o">C5</span><b>Reminder status</b>: success message or the exact error</div>
      <div class="out"><span class="tag o">C6</span><b>Coming up</b> table
        <table><tr><th>When</th><th>Reminder</th><th>Date</th></tr>
        <tr><td>In 9 days</td><td>Submit lab report</td><td>Thu 10 Dec 2026, 16:00</td></tr></table></div>
      <label><span class="tag">C7</span>Remove a reminder (list)</label><div class="box">Thu 10 Dec 2026 - Submit lab report</div>
      <div class="btn"><span class="tag o">C8</span>Remove reminder</div>
      <div class="out"><span class="tag o">C9</span><b>Reminders file</b>: reminders.ics</div>
    </div>
    <div class="right">
      <div class="col-title">Outputs: month grid</div>
      <div><span class="btn"><span class="tag o">C10</span>Previous month</span>
           <span class="btn"><span class="tag o">C11</span>Next month</span></div>
      <div class="out"><span class="tag o">C12</span><b>Month grid</b>: December 2026, Monday first
        <table><tr><th>Mon</th><th>Tue</th><th>Wed</th><th>Thu</th><th>Fri</th><th>Sat</th><th>Sun</th></tr>
        <tr><td></td><td>1</td><td>2</td><td>3<br>Done: Chemistry club</td><td>4</td><td>5<br>Exam: Maths</td><td>6</td></tr>
        <tr><td>7</td><td>8</td><td>9</td><td>10<br>Reminder 16:00: Submit lab report</td><td>11</td><td>12</td><td>13</td></tr></table></div>
    </div>
  </div>
"""

ACTIVITIES = """
  <div class="cols">
    <div class="left">
      <div class="col-title">Inputs</div>
      <label><span class="tag">A1</span>What you did</label><div class="box">e.g. Chemistry club</div>
      <label><span class="tag">A2</span>Activity date</label><div class="box">YYYY-MM-DD (blank = today)</div>
      <label><span class="tag">A3</span>Note (optional)</label><div class="box">e.g. Led the titration demo</div>
      <div class="btn primary"><span class="tag o">A4</span>Save activity</div>
      <div class="out"><span class="tag o">A5</span><b>Activity status</b>: success message or the exact error</div>
    </div>
    <div class="right">
      <div class="col-title">Outputs</div>
      <div class="out"><span class="tag o">A6</span><b>Your activities</b> table
        <table><tr><th>Date</th><th>Activity</th><th>Note</th></tr>
        <tr><td>Thu 03 Dec 2026</td><td>Chemistry club</td><td>Led the titration demo</td></tr></table></div>
      <label><span class="tag">A7</span>Remove an activity (list)</label><div class="box">Thu 03 Dec 2026 - Chemistry club</div>
      <div class="btn"><span class="tag o">A8</span>Remove activity</div>
    </div>
  </div>
"""


def main() -> None:
    """Build the page: the head and styles of ui_sketch.html, then the two tabs."""
    source = (PHASE1 / "ui_sketch.html").read_text(encoding="utf-8")
    head = source[:source.index("</head>")] + "</head>\n"
    head = head.replace("UI sketch", "UI sketch: Calendar and Activities")
    body = ("<body>\n  <h1>Calendar and Activities tabs</h1>\n"
            '  <p class="sub">Wireframe: inputs on the left, outputs on the right. '
            "On a phone the columns stack, inputs first.</p>\n"
            + TABS_ROW.format(style="", cal=" on", act="") + CALENDAR
            + TABS_ROW.format(style=' style="margin-top:48px"', cal="", act=" on") + ACTIVITIES
            + "</body>\n</html>\n")
    (PHASE1 / "ui_sketch_tabs.html").write_text(head + body, encoding="utf-8")
    print("Wrote ui_sketch_tabs.html")


if __name__ == "__main__":
    main()
