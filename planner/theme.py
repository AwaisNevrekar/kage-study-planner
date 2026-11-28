"""The look of the app: a Gradio theme plus the stylesheet in static/app.css.

The colours, sizes and spacing are CSS variables ("tokens") defined once in
static/app.css. The theme below points Gradio's own settings at those tokens.
"""

from pathlib import Path

import gradio as gr

STATIC = Path(__file__).resolve().parent.parent / "static"

# Gradio setting -> value. Each value is a token from static/app.css or a plain CSS value.
LOOK = {
    "body_background_fill": "var(--paper)",
    "body_text_color": "var(--ink)",
    "body_text_size": "var(--fs-body)",
    "background_fill_primary": "var(--paper)",
    "background_fill_secondary": "var(--paper-2)",
    "border_color_primary": "var(--line)",
    "border_color_accent": "var(--accent)",
    "color_accent": "var(--accent)",
    "color_accent_soft": "var(--paper-2)",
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
    "input_background_fill": "var(--paper)",
    "input_background_fill_focus": "var(--paper)",
    "input_border_color": "var(--ink-2)",
    "input_border_color_focus": "var(--accent)",
    "input_border_width": "1px",
    "input_radius": "var(--r)",
    "input_shadow": "none",
    "input_shadow_focus": "0 0 0 2px var(--accent)",
    "input_padding": "var(--s3) var(--s4)",
    "input_text_size": "var(--fs-body)",
    "input_placeholder_color": "var(--ink-2)",
    "button_border_width": "1px",
    "button_large_radius": "var(--r)",
    "button_medium_radius": "var(--r)",
    "button_primary_background_fill": "var(--accent)",
    "button_primary_background_fill_hover": "var(--accent)",
    "button_primary_border_color": "var(--accent)",
    "button_primary_border_color_hover": "var(--accent)",
    "button_primary_text_color": "var(--accent-ink)",
    "button_primary_text_color_hover": "var(--accent-ink)",
    "button_primary_shadow": "none",
    "button_primary_shadow_hover": "none",
    "button_primary_shadow_active": "none",
    "button_secondary_background_fill": "transparent",
    "button_secondary_background_fill_hover": "var(--paper-2)",
    "button_secondary_border_color": "var(--ink)",
    "button_secondary_border_color_hover": "var(--ink)",
    "button_secondary_text_color": "var(--ink)",
    "button_secondary_text_color_hover": "var(--ink)",
    "button_secondary_shadow": "none",
    "button_secondary_shadow_hover": "none",
    "button_secondary_shadow_active": "none",
    "checkbox_background_color": "var(--paper)",
    "checkbox_background_color_selected": "var(--ink)",
    "checkbox_border_color": "var(--ink-2)",
    "checkbox_border_color_focus": "var(--accent)",
    "checkbox_border_color_selected": "var(--ink)",
    "checkbox_label_background_fill": "transparent",
    "checkbox_label_background_fill_hover": "var(--paper-2)",
    "checkbox_label_background_fill_selected": "var(--paper-2)",
    "checkbox_label_border_color": "var(--ink-2)",
    "checkbox_label_border_color_hover": "var(--ink)",
    "checkbox_label_border_color_selected": "var(--ink)",
    "checkbox_label_border_width": "1px",
    "checkbox_label_text_color": "var(--ink)",
    "checkbox_label_text_color_selected": "var(--ink)",
    "checkbox_label_shadow": "none",
    "table_even_background_fill": "var(--paper)",
    "table_odd_background_fill": "var(--paper-2)",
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
    """Return the Gradio theme: Onest font, no card chrome, paper and ink colours.

    The same token is used for light and dark mode, because the tokens themselves
    change value in dark mode (see static/app.css).
    """
    theme = gr.themes.Base(font=[gr.themes.GoogleFont("Onest"), "ui-sans-serif", "sans-serif"])
    known_settings = theme.to_dict()["theme"]
    values = {}
    for name, value in LOOK.items():
        values[name] = value
        if name + "_dark" in known_settings:
            values[name + "_dark"] = value
    return theme.set(**values)


def load_css() -> str:
    """Return the text of static/app.css, or an empty string if the file is missing."""
    css_file = STATIC / "app.css"
    if css_file.exists():
        return css_file.read_text(encoding="utf-8")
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


def favicon_path():
    """Return the path of the favicon, or None if the file is missing."""
    favicon_file = STATIC / "favicon.png"
    if favicon_file.exists():
        return str(favicon_file)
    return None
