"""Session-state management and JSON persistence for the Streamlit frontend."""

import json
import os
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import streamlit as st


CHAT_HISTORY_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chat_history")


def _ensure_chat_history_dir() -> None:
    os.makedirs(CHAT_HISTORY_DIR, exist_ok=True)


def _chat_file_path(chat_id: str) -> str:
    _ensure_chat_history_dir()
    return os.path.join(CHAT_HISTORY_DIR, f"{chat_id}.json")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _default_chat_title(messages: Optional[List[Dict[str, Any]]] = None) -> str:
    if messages:
        for message in messages:
            if message.get("role") == "user" and message.get("content"):
                return message["content"][:40] + ("..." if len(message["content"]) > 40 else "")
    return "New chat"


def _new_chat(chat_id: Optional[str] = None) -> Dict[str, Any]:
    chat_id = chat_id or str(uuid.uuid4())
    return {
        "id": chat_id,
        "title": "New chat",
        "created_at": _now_iso(),
        "updated_at": _now_iso(),
        "messages": [],
    }


def _migrate_chat(chat: Dict[str, Any]) -> Dict[str, Any]:
    """Migrate older chat JSONs to the per-message events format."""
    if "events" not in chat and "run_status" not in chat:
        return chat

    # Old top-level events/run_status belonged to the most recent user message.
    legacy_events = chat.pop("events", [])
    legacy_status = chat.pop("run_status", "idle")
    legacy_result = chat.pop("final_result", None)
    legacy_error = chat.pop("error_message", None)

    messages = chat.get("messages", [])
    last_user_index = -1
    for idx in range(len(messages) - 1, -1, -1):
        if messages[idx].get("role") == "user":
            last_user_index = idx
            break

    if last_user_index >= 0 and legacy_events:
        user_msg = messages[last_user_index]
        user_msg.setdefault("events", [])
        # Avoid duplicating events if they were already migrated.
        existing_ids = {e.get("id") for e in user_msg["events"] if "id" in e}
        for event in legacy_events:
            if event.get("id") not in existing_ids:
                user_msg["events"].append(event)
        user_msg["run_status"] = legacy_status
        if legacy_result is not None:
            user_msg["final_result"] = legacy_result
        if legacy_error is not None:
            user_msg["error_message"] = legacy_error

    return chat


def _load_chat(chat_id: str) -> Optional[Dict[str, Any]]:
    path = _chat_file_path(chat_id)
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as file:
            chat = json.load(file)
        chat = _migrate_chat(chat)
        return chat
    except (json.JSONDecodeError, OSError) as error:
        print(f"Warning: failed to load chat {chat_id}: {error}")
        return None


def _load_all_chats() -> Dict[str, Dict[str, Any]]:
    _ensure_chat_history_dir()
    chats: Dict[str, Dict[str, Any]] = {}
    for filename in os.listdir(CHAT_HISTORY_DIR):
        if not filename.endswith(".json"):
            continue
        chat_id = filename[:-5]
        chat = _load_chat(chat_id)
        if chat is not None:
            chats[chat_id] = chat
    return chats


def _save_chat(chat: Dict[str, Any]) -> None:
    chat["updated_at"] = _now_iso()
    path = _chat_file_path(chat["id"])
    with open(path, "w", encoding="utf-8") as file:
        json.dump(chat, file, ensure_ascii=False, indent=2, default=str)


def init_session_state() -> None:
    """Create the session keys the app relies on, once per browser session."""
    if "chats" not in st.session_state:
        st.session_state.chats = _load_all_chats()

    if "current_chat_id" not in st.session_state:
        if st.session_state.chats:
            st.session_state.current_chat_id = max(
                st.session_state.chats,
                key=lambda chat_id: st.session_state.chats[chat_id].get("updated_at", ""),
            )
        else:
            st.session_state.current_chat_id = None

    # One listener instance shared across runs; its callback is rewired per run.
    if "event_listener" not in st.session_state:
        st.session_state.event_listener = None

    # Active run state (non-serializable) lives only in memory.
    if "active_runs" not in st.session_state:
        st.session_state.active_runs = {}

    # One-shot message shown above the input row after the next rerun.
    if "notice" not in st.session_state:
        st.session_state.notice = None

    # Pending toast messages to render on the next script run.
    if "toasts" not in st.session_state:
        st.session_state.toasts = []


def get_current_chat() -> Optional[Dict[str, Any]]:
    """Return the currently selected chat object, or None if none is selected."""
    chat_id = st.session_state.get("current_chat_id")
    if chat_id is None:
        return None
    return st.session_state.chats.get(chat_id)


def create_new_chat() -> str:
    """Create a new chat, save it, and return its id."""
    new_chat = _new_chat()
    st.session_state.chats[new_chat["id"]] = new_chat
    st.session_state.current_chat_id = new_chat["id"]
    _save_chat(new_chat)
    return new_chat["id"]


def switch_chat(chat_id: str) -> bool:
    """Switch to an existing chat if it exists."""
    if chat_id not in st.session_state.chats:
        chat = _load_chat(chat_id)
        if chat is None:
            return False
        st.session_state.chats[chat_id] = chat
    st.session_state.current_chat_id = chat_id
    return True


def save_current_chat() -> None:
    """Persist the current chat to disk."""
    chat = get_current_chat()
    if chat is not None:
        _save_chat(chat)


def update_current_chat(**updates: Any) -> None:
    """Apply updates to the current chat and persist it."""
    chat = get_current_chat()
    if chat is None:
        return
    chat.update(updates)
    if "messages" in updates:
        chat["title"] = _default_chat_title(chat["messages"])
    _save_chat(chat)


def ensure_chat_exists() -> Dict[str, Any]:
    """Return the current chat, creating one if necessary."""
    chat = get_current_chat()
    if chat is not None:
        return chat
    return st.session_state.chats[create_new_chat()]


def get_active_run(chat_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Return the in-memory run state for the given chat, if any."""
    chat_id = chat_id or st.session_state.current_chat_id
    if chat_id is None:
        return None
    return st.session_state.active_runs.get(chat_id)


def set_active_run(run: Optional[Dict[str, Any]], chat_id: Optional[str] = None) -> None:
    """Set or clear the in-memory run state for the given chat."""
    chat_id = chat_id or st.session_state.current_chat_id
    if chat_id is None:
        return
    if run is None:
        st.session_state.active_runs.pop(chat_id, None)
    else:
        st.session_state.active_runs[chat_id] = run


def add_user_message(content: str) -> Dict[str, Any]:
    """Append a user message to the current chat and persist.

    Creates a chat automatically if none exists. Returns the added message.
    """
    chat = ensure_chat_exists()
    message = {"role": "user", "content": content}
    chat["messages"].append(message)
    chat["title"] = _default_chat_title(chat["messages"])
    _save_chat(chat)
    return message


def add_assistant_message(content: str) -> None:
    """Append an assistant message to the current chat and persist."""
    chat = get_current_chat()
    if chat is None:
        return
    chat["messages"].append({"role": "assistant", "content": content})
    _save_chat(chat)


def derive_chat_title(messages: List[Dict[str, Any]]) -> str:
    """Derive a display title from the first user message."""
    return _default_chat_title(messages)


def get_last_user_message(chat: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Return the most recent user message in the chat, if any."""
    for message in reversed(chat.get("messages", [])):
        if message.get("role") == "user":
            return message
    return None


def queue_toast(message: str, kind: str = "error") -> None:
    """Queue a toast notification to be shown on the next script run."""
    st.session_state.toasts.append({"message": message, "kind": kind})


def drain_toasts() -> List[Dict[str, str]]:
    """Return and clear pending toasts."""
    toasts = list(st.session_state.toasts)
    st.session_state.toasts = []
    return toasts
