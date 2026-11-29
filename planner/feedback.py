"""Small helpers every callback uses to answer the user: a status message, or 'no change'."""

import gradio as gr


def status_ok(message: str) -> dict:
    """Return a Status box update for a success message."""
    return gr.update(value=message, elem_classes=["status", "status-ok"])


def status_error(message: str) -> dict:
    """Return a Status box update for an error message (shown with the error style)."""
    return gr.update(value=message, elem_classes=["status", "status-error"])


def unchanged(count: int) -> tuple:
    """Return 'leave this output as it is' for a number of outputs."""
    return (gr.skip(),) * count
