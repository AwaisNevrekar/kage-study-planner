"""The look of the app: a Gradio theme plus the stylesheet in static/app.css.

The colours, sizes and spacing are CSS variables ("tokens") defined once in
static/app.css. The theme below points Gradio's own settings at those tokens.
"""

import re
from pathlib import Path

import gradio as gr

STATIC = Path(__file__).resolve().parent.parent / "static"

# Gradio setting -> value. Each value is a token from static/app.css or a plain CSS value.
LOOK = {
    "body_background_fill": "var(--bg)",
    "body_text_color": "var(--ink)",
    "body_text_size": "var(--fs-body)",
    "background_fill_primary": "var(--bg)",
    "background_fill_secondary": "var(--surface-2)",
    "border_color_primary": "var(--line)",
    "border_color_accent": "var(--ink)",
    "color_accent": "var(--ink)",
    "color_accent_soft": "var(--surface-2)",
    "link_text_color": "var(--ink)",
    "loader_color": "var(--ink-2)",
    "shadow_drop": "none",
    "shadow_drop_lg": "none",
    "layout_gap": "var(--s4)",
    "block_background_fill": "transparent",
    "block_border_width": "0px",
    "block_shadow": "none",
    "block_padding": "0px",
    "block_radius": "var(--r)",
    "container_radius": "var(--r)",
    "embed_radius": "var(--r)",
    "panel_background_fill": "transparent",
    "panel_border_width": "0px",
    "block_label_background_fill": "transparent",
    "block_label_border_width": "0px",
    "block_label_text_color": "var(--ink-2)",
    "block_label_text_size": "var(--fs-sm)",
    "block_title_text_color": "var(--ink-2)",
    "block_title_text_size": "var(--fs-sm)",
    "block_title_text_weight": "400",
    "block_info_text_color": "var(--ink-2)",
    "block_info_text_size": "var(--fs-sm)",
    "input_background_fill": "var(--bg)",
    "input_background_fill_focus": "var(--bg)",
    "input_border_color": "var(--line-strong)",
    "input_border_color_focus": "var(--ink)",
    "input_border_width": "1px",
    "input_radius": "var(--r)",
    "input_shadow": "none",
    "input_shadow_focus": "0 0 0 2px var(--ink)",
    "input_padding": "var(--s3) var(--s4)",
    "input_text_size": "var(--fs-body)",
    "input_placeholder_color": "var(--ink-2)",
    "button_border_width": "1px",
    "button_large_radius": "var(--r)",
    "button_medium_radius": "var(--r)",
    "button_primary_background_fill": "var(--accent)",
    "button_primary_background_fill_hover": "var(--accent)",
    "button_primary_border_color": "var(--accent-ink)",
    "button_primary_border_color_hover": "var(--accent-ink)",
    "button_primary_text_color": "var(--accent-ink)",
    "button_primary_text_color_hover": "var(--accent-ink)",
    "button_primary_shadow": "none",
    "button_primary_shadow_hover": "none",
    "button_primary_shadow_active": "none",
    "button_secondary_background_fill": "transparent",
    "button_secondary_background_fill_hover": "var(--surface-2)",
    "button_secondary_border_color": "var(--line-strong)",
    "button_secondary_border_color_hover": "var(--ink)",
    "button_secondary_text_color": "var(--ink)",
    "button_secondary_text_color_hover": "var(--ink)",
    "button_secondary_shadow": "none",
    "button_secondary_shadow_hover": "none",
    "button_secondary_shadow_active": "none",
    "checkbox_background_color": "var(--bg)",
    "checkbox_background_color_selected": "var(--ink)",
    "checkbox_border_color": "var(--line-strong)",
    "checkbox_border_color_focus": "var(--ink)",
    "checkbox_border_color_selected": "var(--ink)",
    "checkbox_label_background_fill": "transparent",
    "checkbox_label_background_fill_hover": "var(--surface-2)",
    "checkbox_label_background_fill_selected": "var(--surface-2)",
    "checkbox_label_border_color": "var(--line-strong)",
    "checkbox_label_border_color_hover": "var(--ink)",
    "checkbox_label_border_color_selected": "var(--ink)",
    "checkbox_label_border_width": "1px",
    "checkbox_label_text_color": "var(--ink)",
    "checkbox_label_text_color_selected": "var(--ink)",
    "checkbox_label_shadow": "none",
    "table_even_background_fill": "var(--bg)",
    "table_odd_background_fill": "var(--bg)",
    "table_border_color": "var(--line)",
    "table_radius": "var(--r)",
    "table_text_color": "var(--ink)",
    "error_background_fill": "var(--danger-bg)",
    "error_border_color": "var(--line)",
    "error_text_color": "var(--ink)",
    "prose_text_size": "var(--fs-body)",
    "prose_header_text_weight": "400",
}


def build_theme() -> gr.themes.Base:
    """Return the Gradio theme: Onest font, no card chrome, light and calm colours.

    The same token is used for light and dark mode, because the tokens themselves
    change value in dark mode (see static/app.css). The font is served from
    static/fonts, so the page makes no request to any other website.
    """
    # gr.themes.Font names a font without loading it from anywhere; the file comes from static/fonts.
    theme = gr.themes.Base(font=[gr.themes.Font("Onest"), "ui-sans-serif", "system-ui", "sans-serif"])
    known_settings = theme.to_dict()["theme"]
    values = {}
    for name, value in LOOK.items():
        values[name] = value
        if name + "_dark" in known_settings:
            values[name + "_dark"] = value
    return theme.set(**values)


def font_url() -> str:
    """Return the address Gradio serves the Onest font file from.

    The static folder is listed in allowed_paths (see launch_options in app.py), so
    Gradio serves its files under /gradio_api/file=.
    """
    font_file = STATIC / "fonts" / "Onest.ttf"
    return "/gradio_api/file=" + font_file.as_posix()


def load_css() -> str:
    """Return the text of static/app.css, or an empty string if the file is missing.

    The placeholder __FONT_URL__ in the file is replaced by the font's address.
    """
    css_file = STATIC / "app.css"
    if css_file.exists():
        return css_file.read_text(encoding="utf-8").replace("__FONT_URL__", font_url())
    return ""


def load_js() -> str:
    """Return the text of static/app.js, or an empty string if the file is missing.

    The script adds the theme toggle, pointer movement and number count-up. The app
    works without it.
    """
    js_file = STATIC / "app.js"
    if js_file.exists():
        return js_file.read_text(encoding="utf-8")
    return ""


def icon_path(name: str):
    """Return the path of an icon in static/icons, or None if the file is missing.

    Input: the icon name, for example 'play'. Returning None lets the app still
    run (without icons) when the static folder has not been copied.
    """
    icon_file = STATIC / "icons" / f"{name}.svg"
    if icon_file.exists():
        return str(icon_file)
    return None


def icon_svg(name: str) -> str:
    """Return an icon from static/icons as inline SVG text, or '' if the file is missing.

    Inline SVG is drawn in the colour of the text around it, so one icon file works
    in light and dark mode. The icon is decoration, so screen readers skip it.
    """
    icon_file = STATIC / "icons" / f"{name}.svg"
    if not icon_file.exists():
        return ""
    text = icon_file.read_text(encoding="utf-8")
    # Keep only the drawing: drop the licence comment in front and the file's own class.
    text = text[text.index("<svg"):]
    text = re.sub(r'\s+class="[^"]*"', "", text, count=1)
    return text.replace("<svg", '<svg class="icon" aria-hidden="true"', 1).strip()


def favicon_path():
    """Return the path of the favicon, or None if the file is missing."""
    favicon_file = STATIC / "favicon.png"
    if favicon_file.exists():
        return str(favicon_file)
    return None
