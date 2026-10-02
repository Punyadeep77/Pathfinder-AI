"""Thin Streamlit entry point for the Pathfinder demo presentation."""

import streamlit as st

from src.context.context_engine import ContextEngine
from src.exceptions.recommendation_exceptions import RecommendationError
from src.presentation.theme import apply_theme
from src.presentation.ui import (
    render_analysis_state, render_conversation, render_entry, render_exploration,
    render_header, render_primary,
)
from src.services.recommendation_service import RecommendationService


st.set_page_config(page_title="Pathfinder", page_icon="🧭", layout="wide")
apply_theme()


def _initialize_state() -> None:
    defaults = {"guest_mode": False, "messages": [], "context": None,
                "recommendations": None, "show_all_exploration": False}
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def _reset() -> None:
    for key in ("messages", "context", "recommendations", "show_all_exploration"):
        st.session_state.pop(key, None)
    _initialize_state()


def _add_message(role: str, text: str) -> None:
    st.session_state.messages.append((role, text))


def _analyze(context) -> None:
    render_analysis_state()
    st.session_state.recommendations = RecommendationService().recommend(
        ContextEngine().build_identity(context)
    )
    _add_message("assistant", "Your evidence-based career results are ready.")


def _handle_input(text: str) -> None:
    _add_message("user", text)
    engine = ContextEngine()
    try:
        if st.session_state.context is None:
            context = engine.understand(text)
        else:
            constraint = st.session_state.context.missing_required_constraints[0]
            context = engine.resolve_missing_constraints(st.session_state.context, {constraint: text})
        st.session_state.context = context
        if context.has_missing_constraints():
            _add_message("assistant", engine.get_clarification(context))
        else:
            _add_message("assistant", "Perfect. I have enough information. I’m analyzing your career fit now.")
            _analyze(context)
    except (ValueError, RecommendationError):
        st.error("Pathfinder could not analyze this profile right now. Please start a new analysis and try again.")


_initialize_state()
if not st.session_state.guest_mode:
    if render_entry():
        st.session_state.guest_mode = True
        _add_message("assistant", "Let’s find where you actually fit.")
        st.rerun()
    st.stop()

if render_header():
    _reset()
    st.rerun()

st.markdown("# Let’s find where you actually fit.")
st.caption("Tell me about your education, skills, experience, goals, timeline and anything you don't want in your career.")
if not st.session_state.messages:
    st.info("Try: “I’m a third-year student with Python and SQL, and I have eight months to prepare.”")
render_conversation(st.session_state.messages)

if st.session_state.recommendations is None:
    prompt = st.chat_input("Share your current situation" if st.session_state.context is None else "Answer Pathfinder's question")
    if prompt and prompt.strip():
        _handle_input(prompt.strip())
        st.rerun()
else:
    primary, exploration = RecommendationService.split_primary_and_exploration(st.session_state.recommendations)
    render_primary(primary)
    render_exploration(exploration)
