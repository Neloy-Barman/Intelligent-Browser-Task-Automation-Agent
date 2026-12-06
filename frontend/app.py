# Run command: streamlit run frontend/app.py

import os
import queue
import sys
import threading

# Help CrewAI telemetry upload traces reliably on Windows terminals.
os.environ.setdefault("PYTHONIOENCODING", "utf-8")

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st

from browser_automation_crew import BrowserAutomationCrew
from event_listener import CustomEventListener

from frontend import state
from frontend.components.chat_sidebar import render_sidebar
from frontend.components.event_cards import render_event_cards
from frontend.components.toast import render_toasts
from frontend.styles import load_custom_css

st.set_page_config(page_title="Browser Automation Agent", layout="wide")

POLL_INTERVAL = 0.5


def _merge_event(events, event):
    """Merge a newly emitted event into the existing list by id."""
    for existing in events:
        if existing.get("id") == event.get("id"):
            existing.update({
                "status": event.get("status", existing.get("status")),
                "output": event.get("output", existing.get("output")),
                "error": event.get("error", existing.get("error")),
                "name": event.get("name", existing.get("name")),
                "type": event.get("type", existing.get("type")),
            })
            return
    events.append(dict(event))


def start_run(chat, user_message):
    """Create the crew, start the worker thread and register the run state."""
    try:
        crew = BrowserAutomationCrew()
    except Exception as exc:
        state.queue_toast(f"Failed to start the agent: {exc}", kind="error")
        return

    event_queue = queue.Queue()
    listener = st.session_state.event_listener
    if listener is None:
        listener = CustomEventListener()
        st.session_state.event_listener = listener
    listener.on_event = event_queue.put

    user_msg = state.add_user_message(user_message)
    user_msg["events"] = []
    user_msg["run_status"] = "running"
    user_msg["final_result"] = None
    user_msg["error_message"] = None
    state.save_current_chat()

    run = {
        "crew": crew,
        "event_queue": event_queue,
        "result": None,
        "error": None,
        "finalized": False,
    }

    def worker():
        try:
            run["result"] = crew.run(user_message)
        except Exception as exc:
            run["error"] = exc

    run["thread"] = threading.Thread(target=worker, daemon=True)
    run["thread"].start()

    state.set_active_run(run)


def drain_events(run, user_msg):
    """Move every queued listener event into the user message's event list."""
    while True:
        try:
            event = run["event_queue"].get_nowait()
            _merge_event(user_msg["events"], event)
        except queue.Empty:
            return


def finalize_run(run, chat):
    """Close the MCP adapter and clear the in-memory run state."""
    if run["finalized"]:
        return
    run["finalized"] = True
    try:
        run["crew"].close()
    except Exception as exc:
        print(f"Warning: failed to close crew: {exc}")
    state.set_active_run(None)


def render_active_run(chat):
    """Poll the running crew and render its live status."""
    if chat is None:
        return
    run = state.get_active_run()
    if run is None:
        return

    user_msg = state.get_last_user_message(chat)
    if user_msg is None:
        return

    @st.fragment(run_every=POLL_INTERVAL)
    def live_run():
        run = state.get_active_run()
        if run is None:
            return

        chat = state.get_current_chat()
        user_msg = state.get_last_user_message(chat) if chat else None
        if chat is None or user_msg is None:
            return

        drain_events(run, user_msg)

        finished = not run["thread"].is_alive()

        status_label = "Running agent..."
        if run["error"] is not None:
            status_label = "Failed"
        elif finished:
            status_label = "Done"

        with st.chat_message("assistant"):
            if finished:
                finalize_run(run, chat)

                # Execution steps are shown at the top of the agent response.
                render_event_cards(
                    user_msg["events"],
                    section_label="Execution steps",
                    default_expanded=False,
                )

                if run["error"] is not None:
                    error_text = f"Error: {run['error']}"
                    user_msg["run_status"] = "error"
                    user_msg["error_message"] = error_text
                    state.queue_toast(error_text, kind="error")
                    state.add_assistant_message(error_text)
                    st.error(error_text)
                else:
                    result_text = str(run["result"])
                    user_msg["run_status"] = "completed"
                    user_msg["final_result"] = result_text
                    state.add_assistant_message(result_text)
                    st.markdown(result_text)
            else:
                render_event_cards(
                    user_msg["events"],
                    section_label=status_label,
                    default_expanded=True,
                )

            state.save_current_chat()
            if finished:
                st.rerun(scope="app")

    live_run()


def _render_message_events(message: dict) -> None:
    """Render execution steps attached to a user message, if any."""
    events = message.get("events")
    if not events:
        return

    status = message.get("run_status", "completed")
    label_map = {
        "completed": "Execution steps",
        "error": "Execution failed",
    }
    label = label_map.get(status, "Execution steps")
    expanded = status == "error"
    render_event_cards(events, section_label=label, default_expanded=expanded)


def render_history(chat):
    """Render the stored transcript for the current chat."""
    if chat is None:
        return

    for message in chat["messages"]:
        if message["role"] == "user":
            left_col, right_col = st.columns([1, 1])
            with right_col:
                st.markdown(
                    f'<div class="user-bubble-container">'
                    f'<div class="user-bubble">{_escape_html(message["content"])}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
            _render_message_events(message)
        else:
            with st.chat_message("assistant"):
                if message["content"].startswith("Error:"):
                    st.error(message["content"])
                else:
                    st.markdown(message["content"])


def _escape_html(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


# ---------- App entry ----------
state.init_session_state()
load_custom_css()

if "task_input" not in st.session_state:
    st.session_state.task_input = ""

selected_chat_id = render_sidebar(st.session_state.chats, st.session_state.current_chat_id)
if selected_chat_id == "__new__":
    st.session_state.current_chat_id = None
    st.session_state.task_input = ""
    st.rerun()
elif selected_chat_id != st.session_state.current_chat_id:
    state.switch_chat(selected_chat_id)
    st.session_state.task_input = ""
    st.rerun()

chat = state.get_current_chat()

st.title("Browser Automation Agent")

if chat is None:
    st.markdown(
        "<div class='welcome-message'>Start a new chat to automate a browser task.</div>",
        unsafe_allow_html=True,
    )
else:
    render_history(chat)
    render_active_run(chat)

notice = st.session_state.pop("notice", None)
if notice:
    st.warning(notice)

render_toasts(state.drain_toasts())

with st.bottom:
    input_col, button_col = st.columns([5, 1], vertical_alignment="bottom")
    with input_col:
        task = st.text_input(
            "Task",
            value=st.session_state.task_input,
            key="task_input",
            placeholder="e.g. Visit https://example.com and report the page title.",
            label_visibility="collapsed",
        )
    with button_col:
        run_clicked = st.button("Run", use_container_width=True)

if run_clicked:
    if not task.strip():
        st.session_state.notice = "Please enter a task."
    else:
        chat = state.ensure_chat_exists()
        start_run(chat, task.strip())
    st.rerun()
