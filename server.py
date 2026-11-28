"""Serve the Kage landing page at "/", the planner at "/app" and a custom 404 page.

Run:  python server.py
Then open http://127.0.0.1:8000

The landing page files are not part of this repository. Copy them in first with
tools/setup_landing.py (see the README). Without them, "/" goes straight to the planner.
"""

from pathlib import Path

import gradio as gr
import uvicorn
from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

from planner.app import build_demo, launch_options

ROOT = Path(__file__).resolve().parent
VENDOR = ROOT / "landing" / "vendor"
ASSETS = VENDOR / "secret-pathways-assets"
NOT_FOUND_PAGE = ROOT / "static" / "404.html"

# Text content only: (text in the original page, text shown instead).
TEXT_CHANGES = [
    ("<title>Kage — Where stillness reveals the unseen</title>",
     "<title>Kage Study Planner — Find your quiet before the exams</title>"),
    ("<span>Where stillness</span>", "<span>Find your quiet</span>"),
    ("<span>reveals the</span>", "<span>before the</span>"),
    ("<span>unseen.</span>", "<span>exams.</span>"),
    (("Enter Kyoto through its quiet thresholds, where ritual,\n"
      "      craft, and memory shape the path."),
     "A free study planner. No sign-up. Works on your phone."),
    ("<span>Begin the walk</span>", "<span>Open the planner</span>"),
]
# The call to action now opens the planner.
LINK_CHANGES = [('<a class="cta" href="#top"', '<a class="cta" href="/app"')]

# The stylesheet ThreeUI's KageLandingPage component adds as the last item in <head> for:
# headingFont="onest" bodyFont="onest" headingWeight="400" bodyWeight="300"
# primaryColor="#e0231c" headingSize=46 bodySize=17 headingLetterSpacing=-0.012
TYPOGRAPHY_STYLE = """<style id="threeui-page-typography">
:root {
  --vermilion: #e0231c;
  --ember: #ff5a3c;
}
body { font-family: 'Onest', system-ui, -apple-system, 'Helvetica Neue', sans-serif; }
body, .body, .body-lg, .num { font-weight: 300; }
h1:not(.jp), h2:not(.jp), h3:not(.jp), .display:not(.jp) {
  font-family: 'Onest', system-ui, -apple-system, 'Helvetica Neue', sans-serif;
  font-weight: 400;
}
.display { letter-spacing: -0.012em; }
.h-hero { font-size: clamp(26px, 3.05vw, 46px); }
.h-sec { font-size: clamp(30px, 4vw, 60px); }
.body-lg { font-size: clamp(14px, 1.02vw, 17px); }
.body { font-size: 14px; }
</style>
"""


def landing_html() -> str:
    """Return the Kage page with our text, the planner link and the typography style.

    The file in landing/vendor/ is never changed; the changes are made to a copy in memory.
    """
    html = (VENDOR / "kage.html").read_text(encoding="utf-8")
    for old, new in TEXT_CHANGES + LINK_CHANGES:
        html = html.replace(old, new)
    return html.replace("</head>", TYPOGRAPHY_STYLE + "</head>")


def create_app() -> FastAPI:
    """Build the web server: landing page, planner and 404 page."""
    app = FastAPI()

    @app.get("/", response_class=HTMLResponse)
    def landing():
        """Show the landing page, or go to the planner if its files are not installed."""
        if not (VENDOR / "kage.html").exists():
            return RedirectResponse("/app")
        return HTMLResponse(landing_html())

    @app.exception_handler(HTTPException)
    def not_found(request, error):
        """Show the custom page for an unknown address."""
        if error.status_code == 404:
            return HTMLResponse(NOT_FOUND_PAGE.read_text(encoding="utf-8"), status_code=404)
        return HTMLResponse(str(error.detail), status_code=error.status_code)

    @app.get("/favicon.ico")
    def favicon():
        """Send the tab icon."""
        return FileResponse(ROOT / "static" / "favicon.png")

    if ASSETS.exists():
        app.mount("/secret-pathways-assets", StaticFiles(directory=ASSETS), name="landing-assets")
    options = launch_options()
    # Gradio only uses favicon_path when it is mounted at "/", so the route above serves it.
    options.pop("favicon_path")
    return gr.mount_gradio_app(app, build_demo(), path="/app", **options)


app = create_app()

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
