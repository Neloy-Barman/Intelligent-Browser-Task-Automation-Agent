# Frontend Plan

Frontend-only plan and progress tracker for the Streamlit app
(`frontend/app.py`). This file intentionally covers only frontend work.

## Overview

The frontend is a chat-style interface: the user submits a browser automation
task, watches the agent work through live events, and reads the final answer in
the conversation area above the input.

## Current Layout

- Page configuration: centered layout with the title "Browser Automation Agent".
- Conversation area above the input: previous messages are rendered from the
  current chat JSON.
- User messages appear in a bubble in the right half of the screen.
- Agent responses take the full width of the conversation area.
- Live status and event messages render inside the current assistant bubble.
- Input row pinned to the bottom of the screen using `st.bottom`.
- Task text input with its label hidden (`label_visibility="collapsed"`); only
  the placeholder is shown.
- Run button placed in the same row as the input, to its right, aligned to the
  bottom.

## Run Flow

1. Validate that the task is not empty; an empty task raises a notice instead of
   starting a run.
2. Create `BrowserAutomationCrew`; this also starts the MCP server adapter.
3. Create a thread-safe queue and attach it to `CustomEventListener.on_event`.
4. Append the user message to the current chat and persist it.
5. Run the crew in a background thread and store the run state (crew, queue,
   thread, events, result) in `st.session_state.active_runs` keyed by chat id.
6. An `st.fragment(run_every=0.5)` polls the thread and drains queued listener
   events into the live assistant bubble.
7. On natural completion, append the agent answer (or error) to the chat
   messages, close the MCP adapter, clear the run state, and rerun the app.

## New Requirements

This section captures the new UI/UX features to implement.

1. **Event cards**: Tool events are shown as cards with a loading spinner when
   running, a tick + plain-text result when completed, and a cross + error when
   failed. Agent and task events are shown as simple status lines without
   expandable details. Each tool card has a dropdown to hide/show details, and
   the whole events section has a global hide/show toggle. Execution steps are
   stored inside the user message that triggered the run, so they remain visible
   even after sending follow-up messages in the same chat.
2. **Markdown result**: Once the agent run completes, the final response must be
   rendered as markdown.
3. **Error toaster**: Errors must appear as a bottom-right toast notification
   that auto-dismisses. The failing card must also show a failed state.
4. **Chat history sidebar**: Conversations must be listed in a left sidebar like
   a typical AI chat interface.
5. **New chat button**: A "New chat" button at the top of the sidebar starts a
   fresh conversation.
6. **Chat navigation**: Clicking a previous chat in the sidebar must restore it
   exactly as it was, including messages and any visible run progress.
7. **JSON persistence**: Chat history must be saved to JSON files so it survives
   page refreshes.
8. **Frontend modularization**: The single `frontend/app.py` file must be split
   into focused modules under `frontend/`.
9. **Chat title from first message**: The chat's display title (and therefore
   the saved JSON file's human-readable reference) is derived from the first
   user message.
10. **Empty history state**: When there are no saved conversations, the sidebar
    shows "No conversations yet" instead of auto-creating a chat.
11. **Persist on first Run**: A chat JSON file is created only after the user
    types a message and clicks Run. Clicking New chat alone starts an unsaved
    draft view and does not add a "New chat" entry to the sidebar.

## Implementation Approach

- Use native Streamlit widgets where they are sufficient.
- Fall back to custom HTML/CSS (`frontend/styles/custom.css`) for cards, toast
  positioning, and sidebar styling, because Streamlit native components cannot
  deliver the exact requested UX.
- Persist each chat as a JSON file under `frontend/chat_history/`.
- Centralize session state in `frontend/state.py`.
- Split UI components into:
  - `frontend/components/chat_sidebar.py`
  - `frontend/components/event_cards.py`
  - `frontend/components/toast.py`
- Keep `frontend/app.py` as a thin orchestrator.

## Implemented

- [x] Basic Streamlit UI: title, task input, Run button, result display.
- [x] Live event streaming from `CustomEventListener` into a status container.
- [x] Display only the final agent answer string, not the `CrewOutput` object.
- [x] Run `BrowserAutomationCrew` from the frontend.
- [x] Close the MCP server adapter after each run and recreate the crew on the
  next run.
- [x] Move the input to the bottom of the page.
- [x] Put the Run button in the same row as the input, to its right.
- [x] Pin the input row to the bottom of the screen with `st.bottom`.
- [x] Hide the "Task" label above the input.
- [x] Chat-style conversation history stored in the current chat JSON.
- [x] User messages shown as bubbles in the right half.
- [x] Agent responses shown as full-width bubbles.
- [x] Non-blocking run flow: the script finishes after starting the worker, and a
  fragment polls the run state, so the UI updates live.

## Pending / Next

- [x] Frontend modularization.
  - [x] Create `frontend/components/` package.
  - [x] Create `frontend/state.py` for all session-state logic.
  - [x] Create `frontend/components/chat_sidebar.py`.
  - [x] Create `frontend/components/event_cards.py`.
  - [x] Create `frontend/components/toast.py`.
  - [x] Add `frontend/styles/custom.css`.
  - [x] Refactor `frontend/app.py` to orchestrate the modules.
- [x] JSON persistence for chat history.
- [x] Left sidebar with chat list and New chat button.
- [x] Restore previous chats on sidebar click.
- [x] Event cards with loading/tick/cross states and per-card dropdowns.
- [x] Global hide/show toggle for the events section.
- [x] Render final agent result as markdown.
- [x] Bottom-right auto-dismissing error toaster.
- [ ] Add scrolling support for long conversations.
- [ ] Add CSS styling and theming (colors, spacing, typography).
- [ ] Add example task presets.
- [ ] Responsive layout polish.
- [ ] Test end-to-end with a sample task.

## Notes

- `st.bottom`, `st.fragment(run_every=...)` and `st.rerun(scope="app")` require
  Streamlit 1.67 or newer.
- The event listener instance is stored in `st.session_state`.
- The crew is created per run and closed after each run.
- Chat history will be persisted to JSON files under `frontend/chat_history/`.
- Run state lives in `st.session_state.active_runs`, keyed by chat id (crew,
  event queue, thread, collected events, result, error, finalized flag).
- `PYTHONIOENCODING=utf-8` is set at the top of `frontend/app.py` so CrewAI
  telemetry can upload traces reliably on Windows terminals without disabling
  tracing.
