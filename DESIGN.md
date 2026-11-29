# Kage Study Planner: design system

The idea: **a printed exam timetable and one highlighter.** The page is paper and ink. The
highlighter marks what matters now: the next exam, the action to take, the total. Everything else
is space, type and thin rules. The home page adds one more colour, a deep green, for its two
large panels, so the first screen has weight and the amber stands out against it.

All values are CSS variables in `static/app.css`. Nothing in the styles uses a raw value.

## Colour

One accent (amber). It is a fill, never a text or line colour, so its text is always ink.
One second colour (deep green), used only for the hero and closing panels of the home page.

| Token | Light | Dark | Use |
|---|---|---|---|
| `--bg` | `#fbfbf8` | `#111214` | page |
| `--surface-2` | `#f0f0ea` | `#1c1e21` | status box, table header, loading block |
| `--ink` | `#15171a` | `#f1f1ee` | text, focus ring, button outline |
| `--ink-2` | `#4d5158` | `#a9acb3` | secondary text |
| `--line` | `#e1e1da` | `#2a2c30` | hairlines |
| `--line-strong` | `#73767d` | `#7c8089` | input borders |
| `--accent` | `#f5b82e` | `#f5b82e` | primary action, selected tab, next exam, highlighted total |
| `--accent-ink` | `#15171a` | `#15171a` | text on the accent |
| `--green` | `#0f3d2e` | `#0f3d2e` | home page panels only |
| `--green-ink` / `--green-ink-2` | `#f6f4ea` / `#bcd0c6` | same | text and quiet text on the green panels |
| `--danger-bg` | `#fdeceb` | `#3a1a1c` | error status background |
| `--danger-line` | `#b3261e` | `#ff8a80` | error status border (with an icon and words) |

Contrast is measured, not estimated: `python tools/check_contrast.py` reads these tokens and fails
if any pair is under 4.5 (text) or 3.0 (borders). Run it after any colour change.

## Type

Onest only, served from `static/fonts`. Weight does the work, not colour.

| Token | Value | Use |
|---|---|---|
| `--fs-h1` | `clamp(40px, 7vw + 8px, 88px)` | landing headline, weight 600, tracking -0.04em, centred |
| `--fs-h2` | `clamp(24px, 2vw + 16px, 36px)` | section headings, planner title |
| `--fs-lg` | `20px` | lede, summary lines |
| `--fs-body` | `clamp(16px, 0.3vw + 15px, 17px)` | everything else |
| `--fs-sm` | `14px` | labels, captions |

Body text is at most 68 characters wide. The landing headline and section headings are centred;
forms and tables are left-aligned because that is how they are read.

## Space, shape, depth

- One spacing scale: `--s1` 4, `--s2` 8, `--s3` 12, `--s4` 16, `--s5` 24, `--s6` 32, `--s7` 48,
  `--s8` 72, `--s9` 120. Tight inside a group, wide between groups.
- Corners: `--r` 10px for controls, `--r-lg` 28px for the home page panels, and a pill
  (`--r-pill`) for the top bar, the tabs and the home page's main links. Round things (radio
  dots, the toggle) are circles.
- No cards and no shadows. Areas are separated by space and a hairline.
- The page is squared paper: a grid of faint dots is drawn behind every tab (a canvas fixed to
  the screen). Around the pointer the dots grow, turn amber and glow, on the page and inside
  the green hero. On touch screens and with reduced motion the dots are still.
- Glass is used once: the top bar. It is liquid glass: thin (`--glass-alpha` 40%), strongly
  blurred, with bright rims inside its edge (`--glass-edge`) and a soft light that follows the
  pointer along it (`--glass-sheen`, `--bar-x`). It is one rounded bar that floats at the top of the screen
  with the name, the tabs and the theme switch in it, and the page shows through it, blurred,
  as it scrolls underneath (`--glass`, `--glass-blur`, a soft `--glass-shadow`). Nothing else is
  translucent and nothing else has a shadow. On a phone the name and the switch sit in their own
  row above, so the bar has room for the tabs.
- A token built from other tokens (`--glass`, `--glass-line`) must be written again inside
  `.dark`, or it keeps the light value.

## Icons

Lucide SVG files in `static/icons`, 1.75 stroke, drawn in the text colour. Never emoji or text
symbols.

## Photos

Real photographs only, in `static/photos`, with their source and licence in
`static/photos/CREDITS.md`. If a photo file is missing, its place is simply left out: no grey box.

## Motion

Motion is quick: 120 ms for feedback, 200 ms for moves, 420 ms for the largest entrances.
Motion explains something or it is removed. Keyframes only move transform and opacity; the
photo on the home page is uncovered with a clip-path transition.

| Moment | What it shows |
|---|---|
| A button dips while pressed, then a ring spreads from it | The click registered |
| Every control lifts or tints a little under the pointer (buttons, tabs, the theme switch, the difficulty choices, text boxes) | This can be pressed |
| The highlighter under the open tab slides to the tab you open, and the new page fades in | Where you were and where you are now |
| The dots behind the hero grow and turn amber around the pointer, then settle | The page answers you; the highlighter follows your hand |
| When the page opens, the highlighter is drawn across the word "today" | What the product is about |
| Scroll-linked (where the browser can): the hero draws back and dims as it leaves, the closing panel grows as it arrives, a thin amber line along the top bar shows how far down you are | Where you are in the page |
| Scrolling down the home page, each section arrives its own way: the day strip fills in, the photo is uncovered left to right, the three rules follow one after another, the last line rises | Where you are in the page, and that the plan is built day by day |
| The day strip on the landing page fills in, day by day | Hours being shared out across the days |
| Summary hours count up when a plan is built | The plan was just calculated |
| Results rise in one after another | Reading order: summary, chart, schedule, download |

With reduced motion, all of these become a plain fade or nothing, and the dots are still. On a
touch screen the dots are still too. With no script, the home page is simply visible: the hidden
starting states and the scroll-linked effects are only switched on by `static/app.js` (classes
`reveal-on` and `scroll-linked` on the landing element). Gradio drops rules inside a nested
`@supports` block, so do not use one.

## Month grid

One month as a table, Monday first, a hairline around each day. Each day lists what is on it in
words (Exam, Reminder, Done), never by colour. Today's number sits on the highlighter and is also
marked "today" for screen readers. On a phone a day shows a count; the words are in the list beside it.

## States

| State | Design |
|---|---|
| Empty, no plan | Dashed outline: "Your plan will appear here." and what to do first |
| Empty, no subjects | "No subjects yet." with an example to type |
| Empty, no activities or reminders | "Nothing saved yet." / "No reminders yet." with an example to type |
| Loading | The button reads "Building your plan…" and is disabled; the outline becomes a quiet pulsing block |
| Error | Status box with an alert icon, a red border and words that say how to fix it |
| Unexpected error | "Something went wrong while building your plan. Your subjects are safe. Please try again." |
| Page not found | Its own page in the same style, with a link back to the planner |

## Browser details

Text selection is the highlighter. The caret and radio dots are ink. Focus is a 2 px ink outline
with a 2 px gap. Links are underlined with an offset. Table numbers use tabular figures.
