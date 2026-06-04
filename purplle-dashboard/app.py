import sys
from pathlib import Path

# Make sure pages/ is importable
sys.path.insert(0, str(Path(__file__).parent))

import streamlit as st

# ── Page config (must be first Streamlit call) ─────────────────────────────
st.set_page_config(
    page_title="Store Intelligence — Purplle Tech Challenge 2026",
    page_icon="⬡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Sidebar nav ────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Ubuntu:wght@400;700&display=swap');
    [data-testid="stSidebar"] { background:#0d0d0d !important; }
    </style>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div style="padding: 24px 0 4px;
                font-family:'Ubuntu',monospace;
                font-size:13px;font-weight:700;
                letter-spacing:0.14em;color:#e8e8e8">
        <span style="color:#f5a623">(</span>STORE INTEL<span style="color:#f5a623">)</span>
    </div>
    <div style="font-family:'Ubuntu',monospace;font-size:8px;
                letter-spacing:0.16em;color:#333;
                text-transform:uppercase;margin-bottom:20px">
        Purplle Tech Challenge 2026
    </div>
    """, unsafe_allow_html=True)

    page = st.radio(
        "Navigate",
        options=["🏠  Overview", "📊  Dashboard"],
        label_visibility="collapsed",
    )

    st.markdown("""
    <div style="position:absolute;bottom:24px;left:0;right:0;padding:0 16px;
                font-family:'Ubuntu',monospace;font-size:9px;
                letter-spacing:0.1em;color:#2a2a2a;text-align:center">
        
    </div>
    """, unsafe_allow_html=True)
st.markdown("""
<style>
[data-testid="stSidebarNav"] {
    display: none;
}
</style>
""", unsafe_allow_html=True)
# ── Route ──────────────────────────────────────────────────────────────────
if "Overview" in page:
    from pages.landing import show
    show()
else:
    from pages.dashboard import show
    show()
