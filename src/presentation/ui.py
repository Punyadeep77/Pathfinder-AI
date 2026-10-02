"""Streamlit renderers. They consume view models and contain no decision rules."""

import streamlit as st
from src.presentation.branding import render_branding
from src.presentation.view_models import VerdictView, verdict_view


def render_entry() -> bool:
    st.markdown('<div class="pf-entry">', unsafe_allow_html=True); render_branding()
    st.markdown("## Find where you actually fit.")
    st.markdown("<p class='pf-muted'>Evidence-driven career intelligence based on your real situation.</p>", unsafe_allow_html=True)
    st.button("Continue with Google — Coming soon", disabled=True, use_container_width=True)
    st.button("Continue with Email — Coming soon", disabled=True, use_container_width=True)
    st.markdown("<hr class='pf-rule'>", unsafe_allow_html=True)
    entered = st.button("Skip for now", type="primary", use_container_width=True); st.caption("Continue as Guest")
    st.markdown("</div>", unsafe_allow_html=True); return entered


def render_header() -> bool:
    render_branding(compact=True); return st.button("Start a new analysis", key="new_analysis")


def render_conversation(messages: list[tuple[str, str]]) -> None:
    for role, text in messages:
        with st.chat_message(role): st.write(text)


def render_analysis_state() -> None:
    with st.status("PATHFINDER IS ANALYZING", expanded=True) as status:
        st.write("✓ Building your career profile"); st.write("✓ Matching your skills"); st.write("✓ Checking constraints")
        st.write("✓ Evaluating preparation timeline"); st.write("● Generating career verdicts")
        status.update(label="Career verdicts ready", state="complete", expanded=False)


def _evidence(view: VerdictView, primary: bool) -> None:
    title = "Why Pathfinder recommends this" if primary else "Why this isn't a primary recommendation"
    with st.expander(title):
        if view.reasons: st.markdown("**Evidence**"); st.write("\n".join(f"• {item}" for item in view.reasons))
        if view.strengths: st.markdown("**Strengths**"); st.write("\n".join(f"• {item}" for item in view.strengths))
        if view.missing_skills: st.markdown("**Missing skills**"); st.write(" · ".join(view.missing_skills))
        if view.portfolio_required: st.write(f"Portfolio requirement: {view.portfolio_required}")
        if view.limitations or view.risks: st.markdown("**Limitations and risks**"); st.write("\n".join(f"• {item}" for item in (*view.limitations, *view.risks)))


def render_primary(verdicts: list) -> None:
    st.markdown("## Your career match")
    if not verdicts:
        st.warning("No primary career recommendation currently meets Pathfinder's recommendation criteria. Review the evaluated options below for the evidence and constraints."); return
    st.write(f"Pathfinder found {len(verdicts)} strong career match{'es' if len(verdicts) != 1 else ''}.")
    for index, verdict in enumerate(verdicts, start=1):
        view = verdict_view(verdict)
        with st.container(border=True):
            st.caption(f"{index:02d}"); st.subheader(view.role_name); st.caption(view.verdict.upper()); st.metric("Pathfinder score", f"{view.score:.1f}")
            columns = st.columns(4)
            for column, (label, value) in zip(columns, view.metrics): column.metric(label, value)
            if view.missing_skills: st.markdown("**Missing skills**"); st.write(" · ".join(view.missing_skills))
            _evidence(view, primary=True)


def render_exploration(verdicts: list) -> None:
    st.markdown("## Explore more options"); st.caption("Careers Pathfinder evaluated but did not select as primary recommendations for your current profile.")
    if not verdicts: st.info("There are no additional evaluated options for this profile."); return
    limit = 8; visible = verdicts if st.session_state.get("show_all_exploration") else verdicts[:limit]
    for verdict in visible:
        view = verdict_view(verdict)
        with st.container(border=True): st.subheader(view.role_name); st.caption(view.verdict.upper()); st.write(view.short_explanation); _evidence(view, primary=False)
    if len(verdicts) > limit and not st.session_state.get("show_all_exploration") and st.button("Show more options"):
        st.session_state.show_all_exploration = True; st.rerun()
