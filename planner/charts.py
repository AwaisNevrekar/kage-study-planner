"""Draw the study plan as a stacked bar chart with Matplotlib."""

import math
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from matplotlib import font_manager
from matplotlib.figure import Figure

# The chart is an image, so it keeps the light paper colours in both modes (see static/app.css).
BG = "#fbfbf8"
INK = "#15171a"
INK_2 = "#4d5158"
LINE = "#e1e1da"
# The one accent: the highlighter. Only the subject with the nearest exam gets it.
ACCENT = "#f5b82e"
# Every other subject is a tint of ink, told apart by its pattern.
SUBJECT_COLOURS = ["#15171a", "#4d5158", "#8b8e94", "#bfc1c5"]
# A different pattern per subject, so the chart still reads without colour.
HATCHES = ["", "//", "..", "xx", "\\\\", "++", "oo", "--", "||", "**", "OO", "/."]
# Above this many days the bars are too thin for gaps between them.
MAX_DAYS_WITH_GAPS = 45
FONT_FOLDER = Path(__file__).resolve().parent.parent / "static" / "fonts"


def chart_font() -> str:
    """Return 'Onest' if its font files are in static/fonts, otherwise 'DejaVu Sans'."""
    for font_file in sorted(FONT_FOLDER.glob("*.ttf")):
        font_manager.fontManager.addfont(str(font_file))
    for font in font_manager.fontManager.ttflist:
        if font.name == "Onest":
            return "Onest"
    return "DejaVu Sans"


def exam_date_of(subject: dict):
    """Return a subject's exam date. Used as the sort key below."""
    return subject["exam_date"]


def nearest_exam_first(subjects: list) -> list:
    """Return the subjects sorted by exam date, nearest exam first."""
    return sorted(subjects, key=exam_date_of)


def draw_bars(axes, schedule: pd.DataFrame, ordered: list) -> None:
    """Draw one stacked bar per day. The nearest exam is at the bottom, in the accent colour."""
    day_count = len(schedule)
    # Day number 0 covers x from -0.5 to 0.5, day 1 from 0.5 to 1.5, and so on.
    edges = np.arange(day_count + 1) - 0.5
    bottom = np.zeros(day_count + 1)
    for number, subject in enumerate(ordered):
        hours = schedule[subject["name"]].to_numpy()
        # There is one more edge than days, so the last day's hours are repeated once.
        hours = np.append(hours, hours[-1])
        if number == 0:
            colour = ACCENT
        else:
            colour = SUBJECT_COLOURS[(number - 1) % len(SUBJECT_COLOURS)]
        # Each subject is drawn as one stepped shape. This is much faster than
        # thousands of separate bars when the plan covers a whole year.
        # The hatch pattern is drawn in the edge colour, so the edge is the background colour.
        axes.fill_between(edges, bottom, bottom + hours, step="post", facecolor=colour,
                          edgecolor=BG, linewidth=0, label=subject["name"],
                          hatch=HATCHES[number % len(HATCHES)])
        bottom = bottom + hours
        if number == 0:
            # The highlighter is pale on paper, so its top edge gets a thin ink line.
            axes.step(edges, bottom, where="post", color=INK, linewidth=1)
    if day_count <= MAX_DAYS_WITH_GAPS:
        # Thin background-coloured lines between the days make each day read as its own bar.
        axes.vlines(edges, 0, bottom.max(), color=BG, linewidth=4)


def draw_exam_lines(axes, schedule: pd.DataFrame, ordered: list, top: float) -> None:
    """Draw a dashed line on each exam date with the subject names above it."""
    start_day = schedule.index[0].date()
    names_by_position = {}
    for subject in ordered:
        position = (subject["exam_date"] - start_day).days
        names_by_position.setdefault(position, []).append(subject["name"])
    for count, position in enumerate(sorted(names_by_position)):
        # The line sits in the gap just before the exam day, after the last study day.
        line_x = position - 0.5
        axes.axvline(line_x, color=INK, linestyle="--", linewidth=1.2)
        # Alternate two heights so labels on neighbouring days do not overlap.
        height = top * (1.03 + 0.07 * (count % 2))
        label = ", ".join(names_by_position[position]) + " exam"
        axes.text(line_x, height, label, ha="center", va="bottom", fontsize=13, color=INK)


def label_days(axes, schedule: pd.DataFrame) -> None:
    """Label the x axis with dates, showing fewer labels when the plan is long."""
    day_count = len(schedule)
    step = 1
    if day_count > 10:
        step = math.ceil(day_count / 8)
    date_format = "%a %d"
    if day_count > 28:
        # A long plan covers several months, so the month matters more than the weekday.
        date_format = "%d %b"
    positions = list(range(0, day_count, step))
    labels = []
    for position in positions:
        labels.append(schedule.index[position].strftime(date_format))
    axes.set_xticks(positions)
    axes.set_xticklabels(labels, rotation=0)
    axes.set_xlim(-0.6, day_count + 0.1)


def style_axes(axes, top: float) -> None:
    """Apply the light and calm look: labels, title, grid and no top or right border."""
    axes.set_facecolor(BG)
    axes.set_xlabel("Date", color=INK_2)
    axes.set_ylabel("Study hours", color=INK_2)
    axes.set_title("Your study plan", loc="left", color=INK, fontsize=20, pad=48)
    axes.set_ylim(0, top * 1.02)
    axes.grid(axis="y", color=LINE, linewidth=0.8)
    axes.set_axisbelow(True)
    axes.spines["top"].set_visible(False)
    axes.spines["right"].set_visible(False)
    axes.spines["left"].set_color(LINE)
    axes.spines["bottom"].set_color(LINE)
    axes.tick_params(colors=INK_2, length=0, labelsize=12)
    axes.legend(frameon=False, loc="upper left", bbox_to_anchor=(1.01, 1.0), labelcolor=INK)


def plot_plan(schedule: pd.DataFrame, subjects: list) -> Figure:
    """Draw the plan: a stacked bar per day and a dashed line on each exam date.

    Inputs: the schedule from build_schedule() and the plan's subjects.
    Returns: a Matplotlib Figure.
    """
    ordered = nearest_exam_first(subjects)
    top = float(schedule.sum(axis=1).max())
    # rc_context sets the font for this chart only, not for the whole program.
    with matplotlib.rc_context({"font.family": chart_font(), "font.size": 15}):
        # Figure() is used instead of pyplot so no figure stays open in memory afterwards.
        figure = Figure(figsize=(10, 5.6), dpi=150, facecolor=BG, layout="tight")
        axes = figure.subplots()
        draw_bars(axes, schedule, ordered)
        draw_exam_lines(axes, schedule, ordered, top)
        label_days(axes, schedule)
        style_axes(axes, top)
    return figure
