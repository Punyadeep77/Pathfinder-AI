"""Streamlit renderers. They consume view models and contain no decision rules."""

import streamlit as st
from src.presentation.branding import render_branding
from src.presentation.view_models import VerdictView, career_detail_view, verdict_view


def render_entry() -> str | None:
    st.markdown('<div class="pf-entry">', unsafe_allow_html=True); render_branding()
    st.markdown("## Find where you actually fit.")
    st.markdown("<p class='pf-muted'>Evidence-driven career intelligence based on your real situation.</p>", unsafe_allow_html=True)
    st.button("Continue with Google — Coming soon", disabled=True, use_container_width=True)
    st.button("Continue with Email — Coming soon", disabled=True, use_container_width=True)
    st.markdown("<hr class='pf-rule'>", unsafe_allow_html=True)
    entered = st.button("Skip for now", type="primary", use_container_width=True); st.caption("Continue as Guest")
    explore = st.button("Explore the market", use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)
    return "guest" if entered else "explorer" if explore else None


def render_header() -> tuple[bool, bool]:
    render_branding(compact=True)
    first, second = st.columns(2)
    return first.button("Start a new analysis", key="new_analysis"), second.button("Explore market careers", key="open_explorer")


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
        if view.predicted_salary_lpa > 0:
            st.markdown("**Empirical ML Salary Estimate**")
            st.write(f"Estimated compensation: **₹{view.predicted_salary_lpa:.1f} LPA** (Range: ₹{view.salary_range_lpa[0]:.1f} – ₹{view.salary_range_lpa[1]:.1f} LPA · Confidence: {view.salary_model_confidence or 'Medium'})")
        if view.strengths: st.markdown("**Strengths**"); st.write("\n".join(f"• {item}" for item in view.strengths))
        if view.missing_skills: st.markdown("**Missing skills**"); st.write(" · ".join(view.missing_skills))
        if view.portfolio_required: st.write(f"Portfolio requirement: {view.portfolio_required}")
        if view.limitations or view.risks: st.markdown("**Limitations and risks**"); st.write("\n".join(f"• {item}" for item in (*view.limitations, *view.risks)))
        st.markdown("**Decision quality**")
        st.write(f"Confidence: {view.confidence} · Evidence completeness: {view.evidence_completeness:g}%")
        if view.counterfactuals: st.markdown("**What would change the verdict?**"); st.write("\n".join(f"• {item}" for item in view.counterfactuals))
        if view.best_alternative: st.write(f"Best realistic alternative: {view.best_alternative}")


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


def render_excluded(verdicts: list) -> None:
    if not verdicts:
        return
    st.markdown("## Excluded careers")
    st.caption("These paths were excluded before ranking because they conflict with your stated hard preferences.")
    for verdict in verdicts:
        with st.container(border=True):
            st.subheader(verdict.role_name)
            st.write("\n".join(f"• {reason}" for reason in verdict.exclusion_reasons))


def _detail_list(label: str, values: tuple[str, ...]) -> None:
    if values:
        st.markdown(f"**{label}**"); st.write(" · ".join(values))


def render_market_explorer(roles: list, service) -> bool:
    """Render database-backed discovery; no recommendation data is involved."""
    st.markdown("# Market Explorer"); st.caption("Explore careers across the market.")
    search = st.text_input("Search careers", placeholder="Search by career name")
    domains = service.domains(roles)
    selected_industry = st.selectbox("Domain", ["All", *domains])
    subdomains = service.subdomains(roles, None if selected_industry == "All" else selected_industry)
    selected_domain = st.selectbox("Subdomain", ["All", *subdomains])
    matches = service.filter_roles(
        roles, search, None if selected_industry == "All" else selected_industry,
        None if selected_domain == "All" else selected_domain,
    )
    st.caption(f"{len(matches)} careers found")
    if not matches:
        st.info("No careers match these filters. Try a different search or filter.")
    for role in matches:
        view = career_detail_view(role)
        with st.container(border=True):
            st.subheader(view.role_name); st.caption(f"{view.industry} · {view.domain}")
            if view.description: st.write(view.description)
            _detail_list("Required skills", view.required_skills)
            metrics = st.columns(3)
            if view.average_salary_lpa is not None: metrics[0].metric("Average salary", f"₹{view.average_salary_lpa:g} LPA")
            if view.market_demand_score is not None: metrics[1].metric("Market demand", f"{view.market_demand_score:g}/100")
            if view.growth_score is not None: metrics[2].metric("Growth", f"{view.growth_score:g}/100")
            with st.expander("Career details"):
                _detail_list("Role characteristics", view.characteristics); _detail_list("Required skills", view.required_skills)
                _detail_list("Preferred skills", view.preferred_skills); _detail_list("Recommended certifications", view.certifications)
                _detail_list("Future growth", view.future_growth_roles)
                st.write(f"Minimum experience: {view.minimum_experience_years if view.minimum_experience_years is not None else 'Not available'} years")
                st.write(f"Competition: {view.competition_score if view.competition_score is not None else 'Not available'}/100")
                st.write(f"Automation risk: {view.automation_risk_score if view.automation_risk_score is not None else 'Not available'}/100")
                st.write(f"Portfolio requirement: {view.portfolio_required}")
    return st.button("Start a personal analysis", type="primary")


def render_blueprint(blueprint) -> None:
    """Render the personalized learning roadmap and career blueprint."""
    if not blueprint:
        return
    st.markdown("## 🗺️ Personalized Career Blueprint")
    st.caption(f"Sequenced preparation strategy for **{blueprint.role_name}** calibrated to your {blueprint.target_timeline_months}-month deadline.")

    columns = st.columns(3)
    columns[0].metric("Timeline Pace", blueprint.feasibility_status)
    columns[1].metric("Available Study Time", f"{blueprint.total_study_hours} hrs ({blueprint.weekly_hours_available} hrs/wk)")
    columns[2].metric("Estimated Prep Effort", f"~{blueprint.estimated_required_hours} hrs")

    st.markdown("### 📅 Milestone Roadmap")
    for milestone in blueprint.milestones:
        with st.expander(f"{milestone.phase_name} ({milestone.duration_weeks} weeks · ~{milestone.estimated_hours} hrs)", expanded=(milestone.phase_number == 1)):
            st.markdown(f"**Focus Skills**: {', '.join(milestone.focus_skills)}")
            st.markdown(f"**Target Deliverable**: {milestone.milestone_deliverable}")
            if milestone.suggested_project:
                st.info(f"💡 **Milestone Project**: {milestone.suggested_project}")
            st.markdown("**Actionable Objectives**:")
            for obj in milestone.key_objectives:
                st.write(f"• {obj}")

    tabs = st.tabs(["💼 Portfolio Strategy", "🎯 Interview Preparation", "📝 Resume Action Items", "📜 Recommended Certifications"])
    with tabs[0]:
        for item in blueprint.portfolio_strategy:
            st.write(f"• {item}")
    with tabs[1]:
        for item in blueprint.interview_prep_strategy:
            st.write(f"• {item}")
    with tabs[2]:
        for item in blueprint.resume_action_items:
            st.write(f"• {item}")
    with tabs[3]:
        for cert in blueprint.recommended_certifications:
            st.write(f"• {cert}")

