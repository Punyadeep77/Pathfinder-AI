"""Trusted visual system and Plotly template for the presentation layer."""

import plotly.graph_objects as go
import streamlit as st

PALETTE = {"bone": "#F5F0E6", "surface": "#FBF8F1", "ink": "#1D2433", "indigo": "#27357E", "madder": "#B4463A", "turmeric": "#D8A21C", "moss": "#52613A", "line": "#D9D1BF", "grey": "#81796D"}


def plotly_template() -> go.layout.Template:
    """Return the shared, network-free chart treatment."""
    return go.layout.Template(layout=go.Layout(
        paper_bgcolor=PALETTE["surface"], plot_bgcolor=PALETTE["surface"],
        font={"family": "IBM Plex Sans, system-ui, sans-serif", "color": PALETTE["ink"]},
        colorway=[PALETTE["indigo"], PALETTE["madder"], PALETTE["turmeric"], PALETTE["moss"]],
        margin={"l": 28, "r": 20, "t": 42, "b": 28},
        xaxis={"gridcolor": PALETTE["line"], "linecolor": PALETTE["line"]}, yaxis={"gridcolor": PALETTE["line"], "linecolor": PALETTE["line"]},
    ))


def apply_theme() -> None:
    """Apply static CSS only; untrusted content is never interpolated here."""
    st.markdown("""<style>
    :root { --bone:#F5F0E6; --surface:#FBF8F1; --ink:#1D2433; --indigo:#27357E; --madder:#B4463A; --turmeric:#D8A21C; --moss:#52613A; --line:#D9D1BF; --grey:#81796D; }
    .stApp { background:var(--bone); color:var(--ink); font-family:"IBM Plex Sans",system-ui,sans-serif; }.block-container { max-width:1180px; padding-top:1.7rem; padding-bottom:4rem; }
    h1,h2,h3 { color:var(--indigo); font-family:Fraunces,Georgia,serif; letter-spacing:-.025em; } h1 { font-size:2.35rem!important; } h2 { border-bottom:1px solid var(--line); padding-bottom:.45rem; }
    .pf-brand { border-top:3px solid var(--indigo); border-bottom:1px solid var(--line); padding:.65rem 0 .8rem; margin-bottom:1.3rem; }.pf-kicker { color:var(--madder); font-size:.72rem; font-weight:700; letter-spacing:.15em; text-transform:uppercase; }
    .pf-muted { color:#625d54; }.pf-entry { max-width:560px; margin:7vh auto; text-align:center; }.pf-rule { border:0; border-top:1px solid var(--line); margin:1.5rem 0; }
    .pf-map-rule { height:8px; border-top:1px solid var(--line); border-bottom:1px solid var(--line); background:repeating-linear-gradient(90deg,var(--bone) 0 10px,var(--turmeric) 10px 12px,var(--bone) 12px 20px); margin:1.35rem 0; }
    .pf-card { background:var(--surface); border:1px solid var(--line); border-radius:2px; padding:1.1rem; margin:.65rem 0; animation:pf-in .34s ease-out; }.pf-badge { display:inline-block; padding:.18rem .55rem; border:1px solid currentColor; font-size:.72rem; font-weight:700; letter-spacing:.06em; text-transform:uppercase; }
    .pf-ind { color:var(--indigo); }.pf-moss { color:var(--moss); }.pf-tur { color:#8D6700; }.pf-mad { color:var(--madder); }.pf-grey { color:var(--grey); text-decoration:line-through; }.pf-ring { width:86px; height:86px; border-radius:50%; border:7px solid var(--indigo); display:flex; align-items:center; justify-content:center; font-family:Fraunces,Georgia,serif; font-size:1.25rem; color:var(--indigo); }
    .pf-source { display:inline-block; padding:.15rem .45rem; margin:.1rem .2rem .1rem 0; border:1px solid var(--line); color:#625d54; font-size:.75rem; } [data-testid="stChatMessage"], div[data-testid="stMetric"] { background:var(--surface); border:1px solid var(--line); border-radius:2px; } div[data-testid="stMetric"] { padding:.65rem; } [data-testid="stChatInput"] { border:1px solid var(--indigo); border-radius:2px; background:var(--surface); }.stButton>button { border-radius:2px; border-color:var(--indigo); color:var(--indigo); background:var(--surface); }.stButton>button[kind="primary"] { background:var(--indigo); color:var(--surface); } button[data-baseweb="tab"] { font-family:Fraunces,Georgia,serif; color:var(--ink); }
    @keyframes pf-in { from { opacity:0; transform:translateY(5px) } to { opacity:1; transform:translateY(0) } } @media(max-width:700px) { .block-container { padding:1rem .8rem 3rem; } h1 { font-size:1.8rem!important; } .pf-ring { width:68px; height:68px; font-size:1rem; } }
    </style>""", unsafe_allow_html=True)
