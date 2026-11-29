"""Tests for the landing page (Home tab) and the page-not-found page."""

import pytest

from planner import app, landing, theme


class FakeRequest:
    """A stand-in for a web request: it only carries the headers not_found() reads."""

    def __init__(self, accept: str):
        self.headers = {"accept": accept}


def test_landing_numbers_come_from_the_real_plan():
    plan = landing.example_plan()
    totals = plan.totals(plan.build_schedule())
    assert totals["Maths"] == pytest.approx(11.67, abs=0.01)
    assert totals["Physics"] == pytest.approx(28.33, abs=0.01)
    page = landing.landing_html()
    for text in ("Maths 11.67 h", "Physics 28.33 h", "Total 40.00 h"):
        assert text in page


def test_day_strip_has_one_column_per_study_day():
    schedule = landing.example_plan().build_schedule()
    bars, days = landing.strip_parts(schedule, "Maths")
    assert bars.count('class="bar"') == len(schedule) == 10
    # Maths is studied on the first four days only, so it is highlighted four times.
    assert bars.count("seg-next") == 4
    assert days.count("<span>") == 10


def test_landing_links_open_the_planner_and_add_no_gradio_controls():
    page = landing.landing_html()
    assert page.count('data-go-tab="Planner"') == 2
    assert "<button" not in page
    assert "<input" not in page


def test_hero_has_the_interactive_background_and_the_highlighted_word():
    page = landing.landing_html()
    # The canvas is decoration, so screen readers skip it.
    assert '<canvas class="hero-canvas" aria-hidden="true"></canvas>' in page
    assert 'Know what to study <span class="mark">today.</span>' in page


def test_landing_uses_drawn_icons_not_emoji():
    page = landing.landing_html()
    assert page.count('<svg class="icon"') >= 4
    for character in page:
        # Emoji and pictograph symbols live in these ranges of Unicode.
        assert not 0x2600 <= ord(character) <= 0x27BF
        assert ord(character) < 0x1F000


def test_no_photo_file_means_no_photo_box():
    if not (theme.STATIC / "photos" / "study.jpg").exists():
        assert landing.photo_html() == ""
        assert "<figure" not in landing.landing_html()


def test_photo_is_shown_with_its_description_and_credit():
    photos = theme.STATIC / "photos"
    if (photos / "study.jpg").exists():
        figure = landing.photo_html()
        assert "study.jpg" in figure
        # The description for screen readers must not be empty.
        assert 'alt="A desk with' in figure
        assert "study.jpg" in (photos / "CREDITS.md").read_text(encoding="utf-8")
        assert "with-photo" in landing.landing_html()


def test_icon_svg_is_inline_and_hidden_from_screen_readers():
    icon = theme.icon_svg("calendar-check")
    assert icon.startswith('<svg class="icon" aria-hidden="true"')
    assert icon.count("class=") == 1
    assert theme.icon_svg("no-such-icon") == ""


def test_not_found_gives_a_browser_the_styled_page():
    response = landing.not_found(FakeRequest("text/html,application/xhtml+xml"), None)
    body = response.body.decode("utf-8")
    assert response.status_code == 404
    assert "This page is not part of the plan." in body
    assert 'href="/"' in body
    assert "__FONT_URL__" not in body


def test_not_found_gives_a_program_short_json():
    response = landing.not_found(FakeRequest("application/json"), None)
    assert response.status_code == 404
    assert response.body == b'{"detail":"Not Found"}'


def test_launch_options_use_the_not_found_page():
    handlers = app.launch_options()["app_kwargs"]["exception_handlers"]
    assert handlers[404] is landing.not_found
