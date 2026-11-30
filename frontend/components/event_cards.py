"""Event card rendering for the browser automation frontend."""

from typing import Any, Dict, List

import streamlit as st


def render_event_cards(
    events: List[Dict[str, Any]],
    section_label: str = "Agent execution steps",
    default_expanded: bool = True,
) -> None:
    """Render a list of structured events as cards with hide/show support.

    Each event must have keys: `id`, `type`, `name`, `status`, plus optional
    `output` and `error`. Status values: `running`, `completed`, `failed`,
    `stopped`.

    Agent and task events are shown as simple status lines without expandable
    details. Tool events are shown as cards with plain-text output/error and a
    dropdown to hide/show details.
    """
    if not events:
        return

    open_attr = "open" if default_expanded else ""
    cards_html = []
    for event in events:
        cards_html.append(_event_card_html(event))

    section_html = (
        f'<details class="events-section" {open_attr}>'
        f'<summary class="events-header">'
        f'<span class="events-header-title">{_escape_html(section_label)}</span>'
        f'<span class="events-header-toggle">▼</span>'
        f'</summary>'
        f'<div class="events-body">'
        f'{"".join(cards_html)}'
        f'</div>'
        f'</details>'
    )
    st.markdown(section_html, unsafe_allow_html=True)


def _event_card_html(event: Dict[str, Any]) -> str:
    status = event.get("status", "running")
    event_type = event.get("type", "unknown")

    # Agent and task events are shown as plain status lines.
    if event_type in ("agent", "task"):
        return _simple_status_html(event_type, status)

    # Tool events are shown as cards with optional details.
    name = event.get("name", "Unknown")
    output = event.get("output")
    error = event.get("error")
    has_body = bool(output) or bool(error)

    body_html = ""
    if has_body:
        body_content = ""
        if output:
            body_content += (
                f'<div class="event-card-output">'
                f'{_escape_html(str(output))}'
                f'</div>'
            )
        if error:
            body_content += (
                f'<div class="event-card-output event-card-error">'
                f'{_escape_html(str(error))}'
                f'</div>'
            )
        body_html = (
            f'<div class="event-card-body">'
            f'{body_content}'
            f'</div>'
        )

    if has_body:
        return (
            f'<details class="event-card" open>'
            f'<summary class="event-card-header">'
            f'<div class="event-card-title">'
            f'{_status_icon_html(status)}'
            f'<span>Tool: {_escape_html(name)}</span>'
            f'</div>'
            f'<div class="event-card-status {_status_css_class(status)}">'
            f'{_status_label(status)}'
            f'</div>'
            f'</summary>'
            f'{body_html}'
            f'</details>'
        )

    return (
        f'<div class="event-card">'
        f'<div class="event-card-header">'
        f'<div class="event-card-title">'
        f'{_status_icon_html(status)}'
        f'<span>Tool: {_escape_html(name)}</span>'
        f'</div>'
        f'<div class="event-card-status {_status_css_class(status)}">'
        f'{_status_label(status)}'
        f'</div>'
        f'</div>'
        f'</div>'
    )


def _simple_status_html(event_type: str, status: str) -> str:
    label = _simple_status_label(event_type, status)
    return (
        f'<div class="event-status-line">'
        f'{_status_icon_html(status)}'
        f'<span class="event-status-text">{_escape_html(label)}</span>'
        f'</div>'
    )


def _simple_status_label(event_type: str, status: str) -> str:
    labels = {
        ("agent", "running"): "Agent execution has started.",
        ("agent", "completed"): "Agent execution completed.",
        ("agent", "failed"): "Agent execution failed.",
        ("agent", "stopped"): "Agent execution stopped.",
        ("task", "running"): "Task execution has started.",
        ("task", "completed"): "Task execution completed.",
        ("task", "failed"): "Task execution failed.",
        ("task", "stopped"): "Task execution stopped.",
    }
    return labels.get((event_type, status), f"{event_type.capitalize()} {status}")


def _status_icon_html(status: str) -> str:
    if status == "running":
        return '<span class="status-icon status-running"><div class="spinner"></div></span>'
    if status == "completed":
        return '<span class="status-icon status-completed">✅</span>'
    if status == "failed":
        return '<span class="status-icon status-failed">❌</span>'
    if status == "stopped":
        return '<span class="status-icon status-stopped">⏸</span>'
    return '<span class="status-icon">⏳</span>'


def _status_label(status: str) -> str:
    return {
        "running": "Running...",
        "completed": "Completed",
        "failed": "Failed",
        "stopped": "Stopped",
    }.get(status, status.capitalize())


def _status_css_class(status: str) -> str:
    return {
        "running": "status-running",
        "completed": "status-completed",
        "failed": "status-failed",
        "stopped": "status-stopped",
    }.get(status, "")


def _escape_html(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
