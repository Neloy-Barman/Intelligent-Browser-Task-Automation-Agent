"""Bottom-right toast notifications for the Streamlit frontend."""

from typing import List

import streamlit as st


def render_toasts(toasts: List[dict]) -> None:
    """Render queued toast messages as bottom-right notifications.

    Each toast must be a dict with keys `message` and `kind`
    (`error`, `success`, or `info`).
    """
    if not toasts:
        return

    toast_html = []
    for toast in toasts:
        kind = toast.get("kind", "info")
        message = toast.get("message", "")
        toast_html.append(
            f'<div class="toast {kind}">{_escape_html(message)}</div>'
        )

    html = (
        '<div id="toast-container">'
        + "".join(toast_html)
        + "</div>"
    )
    st.markdown(html, unsafe_allow_html=True)


def _escape_html(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
