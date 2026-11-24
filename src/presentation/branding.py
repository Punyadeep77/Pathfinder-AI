"""Reusable, developer-controlled Pathfinder identity."""

import streamlit as st


LOGO_SVG = """<svg width="42" height="42" viewBox="0 0 42 42" fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="Pathfinder logo"><path d="M10 33V9h12.5a8.5 8.5 0 010 17H16" stroke="#167C80" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/><path d="M17 29c5-1 8-5 10-10" stroke="#12263A" stroke-width="3" stroke-linecap="round"/><path d="M25 17h4v4" stroke="#BA862D" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>"""

def render_branding(compact: bool = False) -> None:
    """Render the unmodified logo in a lockup; theme.py owns visual treatment."""
    suffix = " pf-lockup-compact" if compact else ""
    st.markdown(
        f'<div class="pf-lockup{suffix}">{LOGO_SVG}<div class="pf-wordmark">PATHFINDER</div>'
        '<div class="pf-tagline">Career Intelligence</div><span class="pf-route" aria-hidden="true"></span></div>',
        unsafe_allow_html=True,
    )
