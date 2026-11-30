"""Custom CSS loader for the Streamlit frontend."""

import os

import streamlit as st


_CSS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "custom.css")


def load_custom_css() -> None:
    """Inject the custom stylesheet into the Streamlit app."""
    if not os.path.exists(_CSS_PATH):
        return
    with open(_CSS_PATH, "r", encoding="utf-8") as file:
        css = file.read()
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
