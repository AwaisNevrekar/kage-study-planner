"""Tests for the look of the app: stylesheet, script, font and the launch settings."""

import re

from planner import app, theme


def test_font_placeholder_is_filled_in():
    css = theme.load_css()
    assert "__FONT_URL__" not in css
    assert "/gradio_api/file=" in css
    assert css.count("Onest.ttf") == 1


def test_script_loads_and_is_one_function():
    script = theme.load_js().strip()
    assert script.startswith("() => {")
    assert "kage-theme" in script


def test_no_request_to_another_website():
    # The font is served from static/fonts, so the page needs nothing from the internet.
    everything = theme.load_css() + theme.load_js()
    assert "fonts.googleapis.com" not in everything
    assert re.search(r"https?://(?!www\.w3\.org)", everything) is None


def test_motion_only_uses_transform_and_opacity():
    css = theme.load_css()
    # A keyframes block holds steps such as "from { ... }", so one level of inner braces is allowed.
    keyframes = re.findall(r"@keyframes [\w-]+ \{((?:[^{}]*\{[^{}]*\})+)\s*\}", css)
    assert keyframes
    for block in keyframes:
        properties = re.findall(r"([a-z-]+):", block)
        assert set(properties) <= {"opacity", "transform"}


def test_glass_is_mixed_again_for_dark_mode():
    # A token built from other tokens is worked out where it is written. If the glass were
    # only defined once, the top bar would stay light in dark mode and hide the tab names.
    css = theme.load_css()
    dark_block = css[css.index(".dark {"):]
    dark_block = dark_block[:dark_block.index("\n}")]
    assert "--glass:" in dark_block
    assert "--glass-line:" in dark_block


def test_scroll_linked_styles_are_not_inside_a_supports_block():
    # Gradio drops rules inside a nested @supports block, so these are switched on with a
    # class that static/app.js adds only where the browser can run them.
    css = theme.load_css()
    assert "@supports" not in css
    assert ".landing.scroll-linked .hero" in css
    assert 'CSS.supports("animation-timeline: view()")' in theme.load_js()


def test_launch_options_include_script_and_font_folder():
    options = app.launch_options()
    assert options["js"] == theme.load_js()
    assert str(theme.STATIC) in options["allowed_paths"]


def test_header_has_a_labelled_theme_toggle():
    assert 'class="theme-toggle"' in app.HEADER_HTML
    assert "aria-label" in app.HEADER_HTML
