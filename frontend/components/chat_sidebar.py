"""Left sidebar with chat history and new-chat button."""

from typing import Dict, Optional

import streamlit as st


def render_sidebar(
    chats: Dict[str, Dict],
    current_chat_id: Optional[str],
) -> str:
    """Render the left sidebar and return the selected chat id.

    Returns the id of the chat that should be active. If the user clicks
    "New chat", a new chat id is returned. If no interaction happens, the
    original `current_chat_id` is returned.
    """
    with st.sidebar:
        st.markdown('<div class="sidebar-header">', unsafe_allow_html=True)
        st.title("Browser Agent")
        st.markdown("</div>", unsafe_allow_html=True)

        new_chat_clicked = st.button(
            "➕ New chat",
            use_container_width=True,
            key="new_chat_button",
        )
        if new_chat_clicked:
            return "__new__"

        st.divider()
        st.markdown("<p class='sidebar-section-title'>Recent chats</p>", unsafe_allow_html=True)

        if not chats:
            st.caption("No conversations yet")
            return current_chat_id

        selected_chat_id = current_chat_id
        for chat_id, chat in _sorted_chats(chats):
            is_active = chat_id == current_chat_id
            title = chat.get("title") or "New chat"

            clicked = st.button(
                title,
                use_container_width=True,
                key=f"chat_btn_{chat_id}",
                type="secondary" if is_active else "tertiary",
            )
            if clicked:
                selected_chat_id = chat_id

        return selected_chat_id


def _sorted_chats(chats: Dict[str, Dict]):
    """Yield chats sorted by most recently updated first."""
    return sorted(
        chats.items(),
        key=lambda item: item[1].get("updated_at", ""),
        reverse=True,
    )
