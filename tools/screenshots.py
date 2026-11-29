"""Open the app in a real browser, run the worked example and save the screenshots.

Usage (from the project root):
    python tools/screenshots.py

Writes docs/phase3/screenshots/01_result.png ... 12_not_found.png and stops with an
error if the page does not show the expected totals, messages or layout.
"""

import re
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from planner.app import build_demo, launch_options

SHOTS = ROOT / "docs" / "phase3" / "screenshots"
DESKTOP = {"width": 1280, "height": 900}
NUMBER_ERROR = 'Hours per day must be a number, like 3 or 2.5. You typed "three".'


def open_page(browser, url: str, width: int, height: int):
    """Open the app in a new browser page of the given size and wait until it is ready."""
    page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=2)
    page.goto(url)
    enter_planner(page)
    page.evaluate("document.fonts.ready")
    return page


def enter_planner(page) -> None:
    """The app opens on the Home tab. Follow its main link to reach the planner."""
    page.get_by_role("link", name="Plan my exams").first.click()
    page.get_by_role("button", name="Start plan").wait_for()


def save(page, name: str) -> None:
    """Save a full-page screenshot after animations have finished.

    The page is scrolled to the top first, because the top bar stays where the screen is
    and would otherwise be drawn in the middle of the picture.
    """
    page.evaluate("window.scrollTo(0, 0)")
    # The dotted background is fixed to the screen, so in a full-page picture it would only
    # cover the first screenful. It is left out here; 16_interactive.png shows it.
    page.add_style_tag(content=".page-canvas { display: none !important; }")
    page.wait_for_timeout(600)
    page.screenshot(path=str(SHOTS / name), full_page=True)
    print("Saved", name)


def start_plan(page, hours: str, start: str) -> None:
    """Type the hours and start date and click Start plan."""
    page.get_by_label("Hours you can study each day").fill(hours)
    page.get_by_label("Start date").fill(start)
    page.get_by_role("button", name="Start plan").click()


def add_subject(page, name: str, exam: str, difficulty: str) -> None:
    """Type one subject, choose its difficulty and click Add subject."""
    page.get_by_label("Subject", exact=True).fill(name)
    page.get_by_label("Exam date").fill(exam)
    page.get_by_role("radio", name=difficulty, exact=True).check()
    page.get_by_role("button", name="Add subject").click()
    expect(page.get_by_label("Status", exact=True)).to_have_value(re.compile(f"^Added {name}"), timeout=10000)


def expect_status(page, text: str) -> None:
    """Wait until the Status box shows exactly this message."""
    expect(page.get_by_label("Status", exact=True)).to_have_value(text, timeout=10000)


def run_worked_example(page) -> None:
    """Enter the worked example and check the totals shown on the page."""
    start_plan(page, "4", "2026-12-01")
    expect_status(page, "Plan started: 4.00 h a day from Tue 01 Dec 2026.")
    add_subject(page, "Maths", "2026-12-05", "4")
    add_subject(page, "Physics", "2026-12-11", "2")
    page.get_by_label("Time you start studying each day").fill("16:00")
    page.get_by_role("button", name="Build my plan").click()
    summary = page.locator("#summary")
    for text in ("Maths: 11.67 h", "Physics: 28.33 h", "Total: 40.00 h",
                 "Start with: Maths today (3.00 h)."):
        expect(summary).to_contain_text(text, timeout=15000)
    expect(page.locator("#chart img")).to_be_visible(timeout=15000)
    expect(page.locator("#comparison")).to_contain_text("Maths: 3.67 h more")
    # Pomodoro from 16:00: the first session ends at 16:25 and the day ends at 20:50.
    for clock in ("16:25", "20:50"):
        expect(page.locator("#timetable")).to_contain_text(clock)
    expect_status(page, "Your plan is ready: 10 study days, 40.00 h in total.")


def check_no_sideways_scroll(page, label: str) -> None:
    """Stop if the page is wider than the screen."""
    fits = page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    if not fits:
        raise AssertionError(f"Horizontal scroll at {label}")
    print("No horizontal scroll at", label)


def shoot_empty_and_result(browser, url: str) -> None:
    """04_empty.png (plan started, no subjects yet) and 01_result.png (worked example)."""
    page = open_page(browser, url, DESKTOP["width"], DESKTOP["height"])
    start_plan(page, "4", "2026-12-01")
    expect_status(page, "Plan started: 4.00 h a day from Tue 01 Dec 2026.")
    expect(page.get_by_text("No subjects yet.")).to_be_visible()
    expect(page.get_by_text("Your plan will appear here.")).to_be_visible()
    save(page, "04_empty.png")
    run_worked_example(page)
    check_no_sideways_scroll(page, "1280 px")
    save(page, "01_result.png")
    page.close()


def shoot_validation(browser, url: str) -> None:
    """02_validation.png (hours 'three') and 03_corrected.png (hours 3)."""
    page = open_page(browser, url, DESKTOP["width"], DESKTOP["height"])
    start_plan(page, "three", "2026-12-01")
    expect_status(page, NUMBER_ERROR)
    save(page, "02_validation.png")
    start_plan(page, "3", "2026-12-01")
    expect_status(page, "Plan started: 3.00 h a day from Tue 01 Dec 2026.")
    save(page, "03_corrected.png")
    page.close()


def shoot_width(browser, url: str, width: int, height: int, name: str) -> None:
    """Run the worked example at another screen width and save a screenshot."""
    page = open_page(browser, url, width, height)
    run_worked_example(page)
    check_no_sideways_scroll(page, f"{width} px")
    save(page, name)
    page.close()


def shoot_tab_and_dark(browser, url: str) -> None:
    """08_how_it_works.png (second tab) and 09_dark.png (dark mode, worked example)."""
    page = open_page(browser, url, DESKTOP["width"], DESKTOP["height"])
    page.get_by_role("tab", name="How it works").click()
    expect(page.get_by_text("How your time is shared")).to_be_visible()
    save(page, "08_how_it_works.png")
    page.close()
    context = browser.new_context(viewport=DESKTOP, device_scale_factor=2, color_scheme="dark")
    page = context.new_page()
    page.goto(url)
    enter_planner(page)
    run_worked_example(page)
    check_no_sideways_scroll(page, "dark mode")
    save(page, "09_dark.png")
    context.close()


def shoot_landing(browser, url: str) -> None:
    """10_landing.png, 11_landing_mobile.png and 12_not_found.png.

    The landing page must show the totals of the worked example, made by the real code.
    """
    for width, height, name in ((1280, 900, "10_landing.png"), (390, 844, "11_landing_mobile.png")):
        page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=2)
        page.goto(url)
        expect(page.get_by_role("heading", name="Know what to study today.")).to_be_visible()
        for text in ("Maths 11.67 h", "Physics 28.33 h", "Total 40.00 h"):
            expect(page.locator(".strip-key")).to_contain_text(text)
        check_no_sideways_scroll(page, f"landing at {width} px")
        # Each section plays its entrance when it scrolls into view, so visit them all first.
        for section in page.locator(".landing section").all():
            section.scroll_into_view_if_needed()
            page.wait_for_timeout(900)
        # A full-page picture has no scroll position, so the scroll-linked effects are held still.
        page.add_style_tag(content=".landing .hero, .landing .closing { animation: none !important; }")
        save(page, name)
        page.close()
    # One screen-sized picture with the pointer on the page: the dots and the glass bar react.
    page = browser.new_page(viewport=DESKTOP, device_scale_factor=2)
    page.goto(url)
    expect(page.get_by_role("heading", name="Know what to study today.")).to_be_visible()
    page.wait_for_timeout(1200)
    page.mouse.move(900, 80)
    page.mouse.move(930, 300, steps=8)
    page.wait_for_timeout(400)
    page.screenshot(path=str(SHOTS / "16_interactive.png"))
    print("Saved 16_interactive.png")
    # The highlighter under the tabs must move to the tab that is opened.
    page.get_by_role("tab", name="Planner").click()
    page.wait_for_timeout(700)
    moved = page.evaluate("""() => {
      const marker = document.querySelector('.tab-indicator');
      const open = document.querySelector('.tab-container:not(.visually-hidden) [aria-selected="true"]');
      return marker && open && marker.style.transform === 'translateX(' + open.offsetLeft + 'px)';
    }""")
    if not moved:
        raise AssertionError("The tab marker did not slide to the open tab")
    print("Tab marker follows the open tab")
    page.close()

    page = browser.new_page(viewport=DESKTOP, device_scale_factor=2)
    response = page.goto(url + "no-such-page")
    if response.status != 404:
        raise AssertionError(f"Expected status 404, got {response.status}")
    expect(page.get_by_role("heading", name="This page is not part of the plan.")).to_be_visible()
    save(page, "12_not_found.png")
    page.get_by_role("link", name="Back to Kage").click()
    expect(page.get_by_role("heading", name="Know what to study today.")).to_be_visible()
    page.close()


def show_december(page) -> None:
    """Click Next month until the calendar shows December 2026."""
    caption = page.locator("#month caption")
    expect(caption).to_be_visible(timeout=15000)
    for _ in range(24):
        shown = caption.inner_text()
        if "December 2026" in shown:
            return
        page.get_by_role("button", name="Next month").click()
        # Wait until the grid really shows another month before looking again.
        expect(caption).not_to_have_text(shown, timeout=15000)
    raise AssertionError("The calendar never reached December 2026")


def shoot_pages(browser, url: str) -> None:
    """13_calendar.png and 14_activities.png. Saved items must survive reloading the page."""
    page = open_page(browser, url, DESKTOP["width"], DESKTOP["height"])
    start_plan(page, "4", "2026-12-01")
    add_subject(page, "Maths", "2026-12-05", "4")
    page.get_by_role("tab", name="Activities").click()
    page.get_by_label("What you did").fill("Chemistry club")
    page.get_by_label("Activity date").fill("2026-12-03")
    page.get_by_label("Note (optional)").fill("Led the titration demo")
    page.get_by_role("button", name="Save activity").click()
    expect(page.get_by_label("Activity status")).to_have_value(
        'Saved "Chemistry club". You have 1 saved.', timeout=10000)
    save(page, "14_activities.png")
    page.get_by_role("tab", name="Calendar").click()
    page.get_by_label("What to remember").fill("Submit lab report")
    page.get_by_label("Reminder date").fill("2026-12-10")
    page.get_by_label("Reminder time (optional)").fill("16:00")
    page.get_by_role("button", name="Save reminder").click()
    expect(page.get_by_label("Reminder status")).to_have_value(
        re.compile('^Saved "Submit lab report"'), timeout=10000)
    show_december(page)
    for text in ("Exam: Maths", "Reminder 16:00: Submit lab report", "Done: Chemistry club"):
        expect(page.locator("#month")).to_contain_text(text)
    check_no_sideways_scroll(page, "calendar")
    save(page, "13_calendar.png")
    # Activities and reminders live in the browser, so a reload must not lose them.
    page.reload()
    page.get_by_role("tab", name="Activities").click()
    expect(page.get_by_role("gridcell", name="Chemistry club").first).to_be_visible(timeout=15000)
    page.get_by_role("tab", name="Calendar").click()
    expect(page.get_by_role("gridcell", name="Submit lab report").first).to_be_visible(timeout=15000)
    print("Saved items survive a reload")
    page.close()


def main() -> None:
    """Start the app, take every screenshot, then stop the app."""
    SHOTS.mkdir(parents=True, exist_ok=True)
    demo = build_demo()
    _, url, _ = demo.launch(prevent_thread_lock=True, quiet=True, **launch_options())
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        shoot_empty_and_result(browser, url)
        shoot_validation(browser, url)
        shoot_width(browser, url, 390, 844, "05_mobile.png")
        shoot_width(browser, url, 768, 1024, "06_tablet_768.png")
        shoot_width(browser, url, 1440, 900, "07_desktop_1440.png")
        shoot_tab_and_dark(browser, url)
        shoot_landing(browser, url)
        shoot_pages(browser, url)
        browser.close()
    demo.close()


if __name__ == "__main__":
    main()
