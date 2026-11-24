"""Streamlit renderers. They consume view models and contain no decision rules."""

import plotly.graph_objects as go
import streamlit as st
from src.presentation.branding import render_branding
from src.presentation.theme import PALETTE, plotly_template
from src.presentation.view_models import VerdictView, career_detail_view, comparison_views, verdict_view
from src.services.discussion_service import EvidenceDiscussionService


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
    lockup, navigation = st.columns([7, 3], vertical_alignment="center")
    with lockup:
        render_branding(compact=True)
    with navigation:
        first, second = st.columns(2, gap="small")
        start = first.button("Start a new analysis", key="new_analysis", use_container_width=True)
        explore = second.button("Explore market careers", key="open_explorer", use_container_width=True)
    st.markdown("<div class='pf-shell-rule'></div>", unsafe_allow_html=True)
    return start, explore


def render_conversation(messages: list[tuple[str, str]]) -> None:
    for role, text in messages:
        avatar = "assets/logo/pathfinder-mark.svg" if role == "assistant" else None
        with st.chat_message(role, avatar=avatar):
            st.write(text)


def _set_example_prompt(value: str) -> None:
    st.session_state["profile_input"] = value


def render_analysis_hero() -> None:
    """Render the static natural-language analysis introduction."""
    st.markdown("# Let’s find where you actually fit.")
    st.markdown("<p class='pf-muted'>Describe your situation in your own words. Pathfinder checks evidence, constraints, and preparation reality before it recommends anything.</p>", unsafe_allow_html=True)
    st.markdown("<div class='pf-steps'><span class='pf-step pf-step-active'>1 · Profile</span><span class='pf-step'>2 · Evidence</span><span class='pf-step'>3 · Verdict</span><span class='pf-step'>4 · Blueprint</span></div>", unsafe_allow_html=True)


def render_profile_input() -> str | None:
    """Render a natural-language entry card; examples are valid pipeline inputs."""
    examples = (
        ("Data Analyst fresher", "I am a third-year student with Python, SQL, Pandas, NumPy, and basic data analysis. I have no professional experience, want Data Analytics, can prepare for 8 months at 20 hours per week, and have no major career restrictions."),
        ("Career switcher", "I have 2 years of customer support experience and know Excel, SQL, and basic Python. I want to switch into Business Analysis, can study 15 hours a week for 6 months, and do not want night shifts or frequent travel."),
        ("Non-IT student", "I am a final-year mechanical engineering student with AutoCAD, SolidWorks, and manufacturing basics. I have 6 months to prepare at 15 hours a week and want an entry-level mechanical design career with day shifts."),
    )
    st.markdown("<div class='pf-input-card'>", unsafe_allow_html=True)
    entered = st.text_area("Your situation", key="profile_input", height=150, placeholder="Education, skills, experience, interests, timeline, study hours, and anything you do not want in a career…")
    st.markdown("<p class='pf-example-label'>Or begin with a real example:</p>", unsafe_allow_html=True)
    columns = st.columns(3)
    for index, (label, value) in enumerate(examples):
        columns[index].button(label, key=f"example_prompt_{index}", on_click=_set_example_prompt, args=(value,), use_container_width=True)
    submitted = st.button("Analyze my fit", type="primary", key="profile_submit")
    st.markdown("</div>", unsafe_allow_html=True)
    return entered.strip() if submitted and entered.strip() else None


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
            st.write(f"Estimated compensation: **₹{view.predicted_salary_lpa:.1f} LPA** (model range: ₹{view.salary_range_lpa[0]:.1f} – ₹{view.salary_range_lpa[1]:.1f} LPA · Confidence: {view.salary_model_confidence or 'Not available'})")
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
        with st.container(border=False):
            badge = _verdict_style(view.verdict)
            left, middle, right = st.columns([1, 5, 3], vertical_alignment="center")
            with left: st.markdown(f'<div class="pf-ring">{view.score:.0f}</div>', unsafe_allow_html=True)
            with middle:
                st.caption(f"PRIMARY PATH · {index:02d}"); st.subheader(view.role_name)
                st.markdown(f'<span class="pf-badge {badge}">{view.verdict}</span>', unsafe_allow_html=True)
            with right:
                if view.predicted_salary_lpa > 0:
                    st.metric("Predicted compensation", f"₹{view.predicted_salary_lpa:.1f} LPA", f"{view.salary_model_confidence or 'confidence unavailable'} confidence")
                else: st.caption("Compensation: not enough model data")
            columns = st.columns(4)
            for column, (label, value) in zip(columns, view.metrics): column.metric(label, value)
            if view.missing_skills: st.markdown("**Missing skills**"); st.write(" · ".join(view.missing_skills))
            _evidence(view, primary=True)


def _verdict_style(verdict: str) -> str:
    return {"Highly Recommended": "pf-ind", "Recommended": "pf-moss", "Neutral": "pf-tur", "High Risk": "pf-mad"}.get(verdict, "pf-grey")


def render_analysis_charts(verdict) -> None:
    """Render charts solely from a selected evaluated verdict's stored evidence."""
    view = verdict_view(verdict)
    st.markdown("<div class='pf-map-rule'></div>", unsafe_allow_html=True)
    st.markdown("## Evidence map")
    first, second = st.columns(2)
    radar_labels = ["Skill", "Interest", "Timeline", *[item[0] for item in view.market_dimensions]]
    radar_values = [verdict.skill_match, verdict.career_interest_match, verdict.timeline_match_score, *[item[1] for item in view.market_dimensions]]
    with first:
        fig = go.Figure(go.Scatterpolar(r=radar_values + radar_values[:1], theta=radar_labels + radar_labels[:1], fill="toself", line_color=PALETTE["teal"], fillcolor="rgba(30,111,106,.18)"))
        fig.update_layout(template=plotly_template(), title="Fit & market evidence", polar={"radialaxis": {"visible": True, "range": [0, 100], "gridcolor": PALETTE["line"]}})
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    with second:
        if view.component_scores:
            labels, values, weights = zip(*view.component_scores)
            fig = go.Figure(go.Bar(x=[value * weight / 100 for value, weight in zip(values, weights)], y=labels, orientation="h", marker_color=PALETTE["teal"], customdata=list(zip(values, weights)), hovertemplate="%{y}: %{customdata[0]:.0f}/100 × %{customdata[1]:.0f}%<extra></extra>"))
            fig.update_layout(template=plotly_template(), title="Actual final-score contributions", xaxis_title="Weighted points", yaxis={"autorange": "reversed"})
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        else: st.info("Not enough stored component evidence to chart the final score.")
    third, fourth = st.columns(2)
    with third:
        if view.predicted_salary_lpa > 0 and view.salary_range_lpa[1] >= view.salary_range_lpa[0]:
            low, high = view.salary_range_lpa
            fig = go.Figure(go.Bar(x=[high - low], y=["Model range"], base=[low], orientation="h", marker_color=PALETTE["madder"], hovertemplate="₹" + f"{low:.1f}–{high:.1f} LPA" + "<extra></extra>"))
            fig.add_vline(x=view.predicted_salary_lpa, line_color=PALETTE["teal"], line_width=3)
            fig.update_layout(template=plotly_template(), title="Predicted compensation range", xaxis_title="LPA", showlegend=False)
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
            st.caption("Range is the predictor's profile uncertainty interval; a cross-validation error band is not available at runtime.")
        else: st.info("Not enough salary-model data for this role.")
    with fourth:
        available = 0
        if st.session_state.get("context") is not None:
            identity = st.session_state.get("identity")
            if identity: available = identity.timeline_months * 4 * identity.learning_hours_week
        required = max(0, available + verdict.timeline_gap_months * 4 * (st.session_state.get("identity").learning_hours_week if st.session_state.get("identity") else 0))
        if available:
            fig = go.Figure(go.Indicator(mode="gauge+number", value=min(100, verdict.timeline_match_score), number={"suffix": "%"}, title={"text": f"Timeline feasibility · {available} available hrs"}, gauge={"axis": {"range": [0, 100]}, "bar": {"color": PALETTE["moss"] if verdict.timeline_feasible else PALETTE["madder"]}, "steps": [{"range": [0, 50], "color": "#E7D7D0"}, {"range": [50, 100], "color": "#E4E8D9"}]}))
            fig.update_layout(template=plotly_template())
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
            st.caption(f"Required preparation time is assessed by the engine; current gap: {verdict.timeline_gap_months:g} month(s).")
        else: st.info("Timeline capacity is unavailable until an analysis is complete.")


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
    st.markdown("## Career Blueprint")
    st.caption(f"Sequenced preparation strategy for **{blueprint.role_name}** calibrated to your {blueprint.target_timeline_months}-month deadline.")

    columns = st.columns(3)
    columns[0].metric("Timeline Pace", blueprint.feasibility_status)
    columns[1].metric("Available Study Time", f"{blueprint.total_study_hours} hrs ({blueprint.weekly_hours_available} hrs/wk)")
    columns[2].metric("Estimated Prep Effort", f"~{blueprint.estimated_required_hours} hrs")

    st.markdown("### Four-phase field plan")
    for milestone in blueprint.milestones:
        with st.expander(f"{milestone.phase_name} ({milestone.duration_weeks} weeks · ~{milestone.estimated_hours} hrs)", expanded=(milestone.phase_number == 1)):
            st.markdown(f"**Focus Skills**: {', '.join(milestone.focus_skills)}")
            st.markdown(f"**Target Deliverable**: {milestone.milestone_deliverable}")
            if milestone.suggested_project:
                st.info(f"Milestone project: {milestone.suggested_project}")
            st.markdown("**Actionable Objectives**:")
            for objective_index, obj in enumerate(milestone.key_objectives):
                key = f"blueprint_{blueprint.role_name}_{milestone.phase_number}_{objective_index}"
                st.checkbox(obj, key=key)

    checked = sum(bool(st.session_state.get(f"blueprint_{blueprint.role_name}_{m.phase_number}_{i}")) for m in blueprint.milestones for i, _ in enumerate(m.key_objectives))
    total = sum(len(m.key_objectives) for m in blueprint.milestones)
    st.progress(checked / total if total else 0, text=f"{checked} of {total} milestone actions completed")

    tabs = st.tabs(["Portfolio strategy", "Interview preparation", "Resume action items", "Certifications"])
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


def render_discussion(verdict, user, blueprint) -> None:
    """Render the existing grounded discussion service and visible source labels."""
    st.markdown("## Evidence & Chat")
    st.caption("Questions are answered from the selected verdict and local retrieved evidence. They do not change the recommendation.")
    question = st.text_input("Ask about this career", key="discussion_question", placeholder="What should I prioritise in the first month?")
    if st.button("Ask Pathfinder", key="ask_discussion", disabled=not question.strip()):
        try:
            answer = EvidenceDiscussionService().discuss(question.strip(), verdict, user, blueprint)
            st.session_state["discussion_answer"] = answer
        except Exception:
            st.session_state["discussion_error"] = "Evidence discussion is unavailable right now. Your verified career result remains available."
    if st.session_state.get("discussion_error"):
        st.warning(st.session_state["discussion_error"])
    answer = st.session_state.get("discussion_answer")
    if answer:
        if answer.generator_mode == "deterministic_fallback":
            st.info("Offline fallback is active: Ollama was not available, so Pathfinder used its deterministic evidence template.")
        st.markdown(answer.answer_text)
        if answer.citations:
            st.caption("Sources")
            for source in answer.citations:
                st.caption(f"Source · {source}")


def render_compare(verdicts: list) -> None:
    """Offer a read-only comparison of already evaluated careers."""
    st.markdown("## Compare evaluated careers")
    if len(verdicts) < 2:
        st.info("At least two evaluated careers are needed for comparison.")
        return
    names = [item.role_name for item in verdicts]
    selected_names = st.multiselect("Choose two or three careers", names, default=names[:min(3, len(names))], max_selections=3)
    selected = [item for item in verdicts if item.role_name in selected_names]
    if len(selected) < 2:
        st.info("Select at least two careers to compare.")
        return
    views = comparison_views(selected)
    st.dataframe({"Career": [v.role_name for v in views], "Verdict": [v.verdict for v in views], "Score": [v.score for v in views], "Skill match": [v.metrics[0][1] for v in views], "Timeline": [v.metrics[2][1] for v in views], "Predicted salary": [f"₹{v.predicted_salary_lpa:.1f} LPA" if v.predicted_salary_lpa else "Not enough data" for v in views]}, hide_index=True, use_container_width=True)
    labels = ["Skill", "Interest", "Timeline", "Demand", "Growth", "Competition advantage", "Automation resilience"]
    fig = go.Figure()
    for item in selected:
        dims = dict(verdict_view(item).market_dimensions)
        values = [item.skill_match, item.career_interest_match, item.timeline_match_score, dims["Demand"], dims["Growth"], dims["Competition advantage"], dims["Automation resilience"]]
        fig.add_trace(go.Scatterpolar(r=values + values[:1], theta=labels + labels[:1], name=item.role_name, fill="toself", opacity=.25))
    fig.update_layout(template=plotly_template(), title="Evidence profile comparison", polar={"radialaxis": {"visible": True, "range": [0, 100], "gridcolor": PALETTE["line"]}})
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

