"""Measure the WCAG contrast of every text and control colour pair in static/app.css.

Usage (from the project root):
    python tools/check_contrast.py

Reads the colour tokens from the :root block (light) and the .dark block (dark), measures
each pair that the app really uses, prints a table and stops with an error if any pair
is below its minimum: 4.5 for body text, 3.0 for large text, borders and icons.
"""

import re
import sys
from pathlib import Path

CSS_FILE = Path(__file__).resolve().parent.parent / "static" / "app.css"
TEXT = 4.5
GRAPHIC = 3.0

# (foreground token, background token, minimum, what it is)
PAIRS = [
    ("ink", "bg", TEXT, "body text on the page"),
    ("ink-2", "bg", TEXT, "quiet text on the page"),
    ("ink", "surface-2", TEXT, "text on a soft panel"),
    ("ink-2", "surface-2", TEXT, "quiet text on a soft panel"),
    ("accent-ink", "accent", TEXT, "text on the highlighter (button, tab, total)"),
    ("ink", "danger-bg", TEXT, "error text on its panel"),
    ("ink", "bg", GRAPHIC, "focus ring and button outline on the page"),
    ("line-strong", "bg", GRAPHIC, "input border on the page"),
    ("danger-line", "bg", GRAPHIC, "error border on the page"),
    ("danger-line", "danger-bg", GRAPHIC, "error border on its panel"),
    ("green-ink", "green", TEXT, "text on the green home page panels"),
    ("green-ink-2", "green", TEXT, "quiet text on the green panels"),
    ("accent", "green", GRAPHIC, "highlighter on the green panels"),
]


def read_tokens(block_start: str) -> dict:
    """Return {token name: '#rrggbb'} from the CSS block that starts with block_start."""
    css = CSS_FILE.read_text(encoding="utf-8")
    start = css.index(block_start)
    end = css.index("\n}", start)
    tokens = {}
    for name, value in re.findall(r"--([a-z0-9-]+):\s*([^;]+);", css[start:end]):
        tokens[name] = value.strip()
    return tokens


def to_rgb(hex_colour: str) -> tuple:
    """Turn '#rrggbb' into (red, green, blue) numbers from 0 to 255."""
    text = hex_colour.lstrip("#")
    return (int(text[0:2], 16), int(text[2:4], 16), int(text[4:6], 16))


def channel_light(value: float) -> float:
    """Return one colour channel's relative light, as the WCAG formula defines it."""
    value = value / 255
    if value <= 0.03928:
        return value / 12.92
    return ((value + 0.055) / 1.055) ** 2.4


def luminance(rgb: tuple) -> float:
    """Return the relative luminance of an (r, g, b) colour."""
    red, green, blue = rgb
    return 0.2126 * channel_light(red) + 0.7152 * channel_light(green) + 0.0722 * channel_light(blue)


def ratio(first: tuple, second: tuple) -> float:
    """Return the contrast ratio between two (r, g, b) colours, from 1 to 21."""
    light = max(luminance(first), luminance(second))
    dark = min(luminance(first), luminance(second))
    return (light + 0.05) / (dark + 0.05)



def blend(top: tuple, bottom: tuple, alpha: float) -> tuple:
    """Return the colour you see when 'top' is drawn over 'bottom' at the given opacity."""
    mixed = []
    for top_value, bottom_value in zip(top, bottom):
        mixed.append(round(top_value * alpha + bottom_value * (1 - alpha)))
    return tuple(mixed)


def glass_row(mode: str, tokens: dict) -> tuple:
    """Measure the tab names on the glass top bar when the green panel is right behind it.

    The bar is the page colour at part opacity, so over green it is at its darkest (light
    mode) or its least even. The tab names must still pass there.
    """
    alpha = int(tokens["glass-alpha"].rstrip("%")) / 100
    behind = blend(to_rgb(tokens["bg"]), to_rgb(tokens["green"]), alpha)
    measured = ratio(to_rgb(tokens["ink"]), behind)
    return (mode, "tab names on the glass bar over green", "ink", "glass", measured, TEXT)


def check_mode(mode: str, tokens: dict) -> list:
    """Measure every pair for one mode. Returns rows: (mode, what, fg, bg, ratio, minimum)."""
    rows = []
    for foreground, background, minimum, what in PAIRS:
        measured = ratio(to_rgb(tokens[foreground]), to_rgb(tokens[background]))
        rows.append((mode, what, foreground, background, measured, minimum))
    rows.append(glass_row(mode, tokens))
    return rows


def main() -> None:
    """Print the table and exit with status 1 if any pair fails."""
    light = read_tokens(":root {")
    dark = dict(light)
    dark.update(read_tokens(".dark {"))
    rows = check_mode("light", light) + check_mode("dark", dark)
    failed = 0
    print("| Mode | Pair | Foreground | Background | Ratio | Minimum | Result |")
    print("|---|---|---|---|---|---|---|")
    for mode, what, foreground, background, measured, minimum in rows:
        result = "pass" if measured >= minimum else "FAIL"
        if result == "FAIL":
            failed += 1
        print(f"| {mode} | {what} | {foreground} | {background} | {measured:.2f} | {minimum} | {result} |")
    print(f"\n{len(rows) - failed} of {len(rows)} pairs pass.")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
