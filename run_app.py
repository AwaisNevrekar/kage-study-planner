"""Start the Kage Study Planner on its own.

Run:  python run_app.py
Then open the address that is printed (http://127.0.0.1:7860 by default).
"""

from planner.app import build_demo, launch_options


def main() -> None:
    """Build the Gradio app and open it in the browser."""
    demo = build_demo()
    demo.launch(inbrowser=True, **launch_options())


if __name__ == "__main__":
    main()
