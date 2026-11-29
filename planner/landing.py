"""The landing page (the Home tab) and the page-not-found page.

Both are plain HTML. The plan shown on the landing page is not typed in by hand:
it is made by running the worked example through SmartStudyPlan, so its numbers
are always the numbers the planner really gives.
"""

from html import escape

from fastapi.responses import HTMLResponse, JSONResponse

from planner import formatting, theme
from planner.models import SmartStudyPlan

EXAMPLE_HOURS = "4"
EXAMPLE_START = "2026-12-01"
# (name, exam date, difficulty). The first one has the nearest exam.
EXAMPLE_SUBJECTS = [("Maths", "2026-12-05", 4), ("Physics", "2026-12-11", 2)]

HERO_HTML = """
<section class="hero">
  <canvas class="hero-canvas" aria-hidden="true"></canvas>
  <h1>Know what to study <span class="mark">today.</span></h1>
  <p class="lede">Tell Kage your exam dates and how many hours you have. It shares the time out
  day by day, and gives the next exam a little more.</p>
  <p class="hero-actions">
    <a class="cta" href="#planner" data-go-tab="Planner">Plan my exams {arrow}</a>
    <a class="text-link" href="#how-it-works" data-go-tab="How it works">How the hours are shared</a>
  </p>
</section>
"""

PROOF_HTML = """
<section class="proof">
  <h2>A plan Kage made</h2>
  <p class="proof-input">{inputs}</p>
  <div class="strip" role="img" aria-label="{label}">{bars}</div>
  <div class="strip-days" aria-hidden="true">{days}</div>
  <p class="strip-key">{key}</p>
</section>
"""

RULES_HTML = """
<section class="rules">
  <h2>Three rules. Nothing hidden.</h2>
  <div class="rules-body{photo_class}">
    {photo}
    <ul class="rule-list">
      <li>{icon_1}<div><h3>Harder subjects get more time</h3>
        <p>Each subject's share of the day follows the difficulty you give it, from 1 to 5.</p></div></li>
      <li>{icon_2}<div><h3>The next exam gets a little more</h3>
        <p>In the last 7 days before an exam, that subject counts one and a half times.</p></div></li>
      <li>{icon_3}<div><h3>A subject stops the day before its exam</h3>
        <p>Its hours go to the subjects you still have to sit.</p></div></li>
    </ul>
  </div>
</section>
"""

CLOSING_HTML = """
<section class="closing">
  <h2>Your exam dates are set. Now share out the hours.</h2>
  <p class="hero-actions">
    <a class="cta" href="#planner" data-go-tab="Planner">Plan my exams {arrow}</a>
  </p>
  <p class="facts"><span>Free</span><span>No account</span><span>Works on a phone</span></p>
</section>
<p class="site-footer">Kage (影) means shade: a quiet place to plan.</p>
"""

NOT_FOUND_HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Page not found · Kage Study Planner</title>
<link rel="icon" href="/favicon.ico">
<style>{css}</style>
</head>
<body>
<main class="notfound">
  <h1>This page is not part of the plan.</h1>
  <p>Nothing lives at this address (error 404). It may be mistyped, or the page may have moved.
  Your planner is still where you left it.</p>
  <a class="cta" href="/">Back to Kage {arrow}</a>
</main>
<script>
  var saved = null;
  try {{ saved = localStorage.getItem("kage-theme"); }} catch (error) {{ saved = null; }}
  var dark = saved ? saved === "dark" : window.matchMedia("(prefers-color-scheme: dark)").matches;
  document.body.classList.toggle("dark", dark);
</script>
</body>
</html>
"""


def example_plan() -> SmartStudyPlan:
    """Return the worked example as a real plan: 4 hours a day, Maths and Physics."""
    plan = SmartStudyPlan(EXAMPLE_HOURS, EXAMPLE_START)
    for name, exam_text, difficulty in EXAMPLE_SUBJECTS:
        plan.add_subject(name, exam_text, difficulty)
    return plan


def inputs_sentence(plan: SmartStudyPlan) -> str:
    """Return one sentence that says what was typed in to get the example plan."""
    parts = []
    for subject in plan.subjects:
        exam = formatting.format_date(subject["exam_date"])
        parts.append(f"{subject['name']} (difficulty {subject['difficulty']} of 5, exam {exam})")
    start = formatting.format_date(plan.start_date)
    # ":g" writes 4.0 as "4" and 2.5 as "2.5", the way a person would say it.
    hours = f"{plan.hours_per_day:g}"
    return f"{hours} hours a day from {start}. " + " and ".join(parts) + "."


def bar_html(position: int, next_hours: float, other_hours: float) -> str:
    """Return one day's column: the next exam's hours (highlighted) under the other hours."""
    segments = ""
    if next_hours > 0:
        segments += f'<span class="seg-next" style="flex-grow:{next_hours:.2f}"></span>'
    if other_hours > 0:
        segments += f'<span class="seg-other" style="flex-grow:{other_hours:.2f}"></span>'
    # --i is the day's position; the stylesheet uses it to fill the days in one after another.
    return f'<div class="bar" style="--i:{position}">{segments}</div>'


def strip_parts(schedule, next_name: str) -> tuple:
    """Return (bars HTML, day labels HTML) for the day strip.

    Inputs: the schedule from build_schedule() and the name of the subject with the
    nearest exam. Each day is one column; that subject's hours are the highlighted part.
    """
    bars = ""
    days = ""
    # An explicit loop over the days, the same way build_schedule() loops over them.
    for position, day in enumerate(schedule.index):
        next_hours = float(schedule.loc[day, next_name])
        other_hours = float(schedule.loc[day].sum()) - next_hours
        bars += bar_html(position, next_hours, other_hours)
        days += f"<span>{day.strftime('%d')}</span>"
    return (bars, days)


def key_html(totals, next_name: str) -> str:
    """Return the line under the strip: hours per subject, then the total."""
    items = ""
    for name, hours in totals.items():
        style = "key-next" if name == next_name else "key-other"
        items += f'<span><i class="{style}"></i>{escape(name)} {formatting.format_hours(hours)} h</span>'
    total = formatting.format_hours(float(totals.sum()))
    return items + f"<span>Total {total} h</span>"


def proof_html() -> str:
    """Return the 'A plan Kage made' section, built from the real worked example."""
    plan = example_plan()
    schedule = plan.build_schedule()
    totals = plan.totals(schedule)
    next_name = EXAMPLE_SUBJECTS[0][0]
    bars, days = strip_parts(schedule, next_name)
    month = plan.start_date.strftime("%B %Y")
    label = f"Chart of the plan for {len(schedule)} days in {month}, one column per day."
    return PROOF_HTML.format(inputs=escape(inputs_sentence(plan)), label=label, bars=bars,
                             days=days, key=key_html(totals, next_name))


def photo_html() -> str:
    """Return the photo for the rules section, or '' if there is no photo file.

    The photo is static/photos/study.jpg. Its description for screen readers is the
    first line of static/photos/study.txt. With no photo the section shows the rules alone.
    """
    photo_file = theme.STATIC / "photos" / "study.jpg"
    if not photo_file.exists():
        return ""
    alt = ""
    alt_file = theme.STATIC / "photos" / "study.txt"
    if alt_file.exists():
        alt = alt_file.read_text(encoding="utf-8").splitlines()[0]
    address = "/gradio_api/file=" + photo_file.as_posix()
    return f'<figure><img src="{address}" alt="{escape(alt)}" decoding="async"></figure>'


def landing_html() -> str:
    """Return the whole landing page: headline, a real plan, the three rules, the way in."""
    arrow = theme.icon_svg("arrow-right")
    photo = photo_html()
    photo_class = " with-photo" if photo else ""
    rules = RULES_HTML.format(photo=photo, photo_class=photo_class,
                              icon_1=theme.icon_svg("chart-column"),
                              icon_2=theme.icon_svg("clock"),
                              icon_3=theme.icon_svg("calendar-check"))
    page = HERO_HTML.format(arrow=arrow) + proof_html() + rules + CLOSING_HTML.format(arrow=arrow)
    return f'<div class="landing">{page}</div>'


def not_found(request, error):
    """Answer a request for an address that does not exist (HTTP status 404).

    A browser gets the page-not-found page in the app's own style. A program that
    asked for data gets the usual short JSON answer instead.
    """
    if "text/html" not in request.headers.get("accept", ""):
        return JSONResponse({"detail": "Not Found"}, status_code=404)
    page = NOT_FOUND_HTML.format(css=theme.load_css(), arrow=theme.icon_svg("arrow-right"))
    return HTMLResponse(page, status_code=404)
