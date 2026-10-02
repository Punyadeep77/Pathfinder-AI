"""Trusted, static visual system for the Streamlit presentation layer."""

import streamlit as st


def apply_theme() -> None:
    """Apply static CSS only; untrusted content is never interpolated here."""
    st.markdown("""<style>
    :root { --ink:#12263a; --teal:#167c80; --gold:#ba862d; --stone:#f7f4ee; --line:#dce3df; }
    .stApp { background: var(--stone); color: var(--ink); }
    .block-container { max-width: 1080px; padding-top: 2.4rem; padding-bottom: 4rem; }
    h1, h2, h3 { color: var(--ink); letter-spacing: -0.035em; }
    [data-testid="stChatMessage"] { background: #fffdf9; border: 1px solid var(--line); border-radius: 12px; padding: .4rem .8rem; }
    [data-testid="stChatInput"] { border: 1px solid #b9cbc7; border-radius: 12px; background: #fffdf9; }
    div[data-testid="stMetric"] { background:#fffdf9; border:1px solid var(--line); border-radius:10px; padding:.7rem; }
    .pf-muted { color:#58706f; } .pf-entry { max-width:550px; margin:8vh auto; text-align:center; }
    .pf-rule { border:0; border-top:1px solid var(--line); margin:1.5rem 0; }
    </style>""", unsafe_allow_html=True)
