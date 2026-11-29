"""Thin Streamlit entry point for the Pathfinder demo presentation."""

import streamlit as st

from src.context.context_engine import ContextEngine
from src.exceptions.recommendation_exceptions import RecommendationError
from src.presentation.theme import apply_theme
from src.presentation.ui import (
    render_analysis_charts, render_analysis_state, render_blueprint, render_compare, render_conversation,
    render_discussion, render_entry, render_excluded, render_exploration, render_header, render_market_explorer,
    render_reachable_with_preparation,
    render_primary,
)
from src.services.market_explorer_service import MarketExplorerService
from src.services.recommendation_service import RecommendationService


st.set_page_config(page_title="Pathfinder", page_icon="P", layout="wide")
apply_theme()


def _initialize_state() -> None:
    defaults = {"guest_mode": False, "messages": [], "context": None,
                "recommendations": None, "show_all_exploration": False, "screen": "analysis", "identity": None,
                "discussion_answer": None, "discussion_error": None}
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def _reset() -> None:
    analysis_keys = {
        "messages", "context", "recommendations", "show_all_exploration", "identity",
        "discussion_answer", "discussion_error", "discussion_question", "ask_discussion",
    }
    analysis_keys.update(key for key in st.session_state if key.startswith("blueprint_"))
    for key in analysis_keys:
        st.session_state.pop(key, None)
    _initialize_state()


def _add_message(role: str, text: str) -> None:
    st.session_state.messages.append((role, text))


def _analyze(context) -> None:
    render_analysis_state()
    st.session_state.identity = ContextEngine().build_identity(context)
    st.session_state.recommendations = RecommendationService().recommend(st.session_state.identity)
    _add_message("assistant", "Your evidence-based career results are ready.")


def _has_pending_clarification() -> bool:
    context = st.session_state.context
    return context is not None and context.has_missing_constraints()


def _handle_input(text: str) -> None:
    if st.session_state.context is not None and not _has_pending_clarification():
        _reset()
    _add_message("user", text)
    engine = ContextEngine()
    try:
        if _has_pending_clarification():
            constraint = st.session_state.context.missing_required_constraints[0]
            context = engine.resolve_missing_constraints(st.session_state.context, {constraint: text})
        else:
            context = engine.understand(text)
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
    entry_action = render_entry()
    if entry_action == "guest":
        st.session_state.guest_mode = True
        _add_message("assistant", "Let’s find where you actually fit.")
        st.rerun()
    if entry_action == "explorer":
        st.session_state.guest_mode = True
        st.session_state.screen = "explorer"
        st.rerun()
    st.stop()

new_analysis, open_explorer = render_header()
if new_analysis:
    _reset()
    st.rerun()
if open_explorer:
    st.session_state.screen = "explorer"
    st.rerun()

if st.session_state.screen == "explorer":
    catalogue = MarketExplorerService()
    if render_market_explorer(catalogue.load_roles(), catalogue):
        st.session_state.screen = "analysis"
        st.rerun()
    st.stop()

st.markdown("# Let’s find where you actually fit.")
st.caption("Tell me about your education, skills, experience, goals, timeline and anything you don't want in your career.")
if not st.session_state.messages:
    st.info("Try: “I’m a third-year student with Python and SQL, and I have eight months to prepare.”")
render_conversation(st.session_state.messages)

prompt = st.chat_input("Answer Pathfinder's question" if _has_pending_clarification() else "Share your current situation")
if prompt and prompt.strip():
    _handle_input(prompt.strip())
    st.rerun()

if st.session_state.recommendations is not None:
    primary, exploration = RecommendationService.split_primary_and_exploration(st.session_state.recommendations)
    reachable = RecommendationService.reachable_with_preparation(st.session_state.recommendations)
    focus_verdict = primary[0] if primary else (reachable[0] if reachable else (exploration[0] if exploration else None))
    blueprint = (RecommendationService().generate_blueprint_for_verdict(st.session_state.identity, focus_verdict)
                 if focus_verdict and st.session_state.identity else None)
    analysis_tab, blueprint_tab, evidence_tab, compare_tab, explorer_tab = st.tabs([
        "Analysis", "Career Blueprint", "Evidence & Chat", "Compare", "Market Explorer"
    ])
    with analysis_tab:
        render_primary(primary)
        if focus_verdict:
            render_analysis_charts(focus_verdict)
        render_excluded(RecommendationService.excluded(st.session_state.recommendations))
        render_reachable_with_preparation(reachable)
        render_exploration(exploration)
    with blueprint_tab:
        if blueprint:
            render_blueprint(blueprint)
        else:
            st.info("A personalized blueprint needs at least one evaluated career and a complete profile.")
    with evidence_tab:
        if focus_verdict and st.session_state.identity:
            render_discussion(focus_verdict, st.session_state.identity, blueprint)
        else:
            st.info("Evidence discussion becomes available after a career is evaluated.")
    with compare_tab:
        render_compare(st.session_state.recommendations)
    with explorer_tab:
        catalogue = MarketExplorerService()
        render_market_explorer(catalogue.load_roles(), catalogue)
