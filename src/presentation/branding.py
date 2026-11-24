"""Reusable, developer-controlled Pathfinder identity."""

import streamlit as st

def render_branding(compact: bool = False) -> None:
    """Render identity with content only; theme.py owns its visual treatment."""
    title = "PATHFINDER" if compact else "PATHFINDER / CAREER INTELLIGENCE"
    st.markdown(f'<div class="pf-brand"><span class="pf-kicker">Survey map · local evidence</span><h3>{title}</h3></div>', unsafe_allow_html=True)
