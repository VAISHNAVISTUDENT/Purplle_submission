import json
import time
import math
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from pathlib import Path
from datetime import datetime

# ── load data ──────────────────────────────────────────────────────────────
DATA_PATH = Path(__file__).parent.parent / "data" / "fake_data.json"

@st.cache_data(ttl=30)
def load_data():
    with open(DATA_PATH) as f:
        return json.load(f)

# ── colour palette ──────────────────────────────────────────────────────────
AMBER       = "#f5a623"
CYAN        = "#00d4ff"
RED_CRIT    = "#ff4d4d"
GREEN_OK    = "#00e676"
BG          = "#0a0a0a"
SURFACE     = "#111111"
BORDER      = "rgba(255,255,255,0.07)"
TEXT        = "#e8e8e8"
MUTED       = "#555"
PLOTLY_TMPL = dict(
    layout=go.Layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Ubuntu, monospace", color=TEXT, size=11),
        xaxis=dict(gridcolor="rgba(255,255,255,0.05)", zerolinecolor="rgba(255,255,255,0.07)"),
        yaxis=dict(gridcolor="rgba(255,255,255,0.05)", zerolinecolor="rgba(255,255,255,0.07)"),
        margin=dict(l=12, r=12, t=28, b=12),
    )
)


def severity_color(sev: str) -> str:
    return {"CRITICAL": RED_CRIT, "WARN": AMBER, "INFO": CYAN}.get(sev, TEXT)


def severity_icon(sev: str) -> str:
    return {"CRITICAL": "🔴", "WARN": "🟡", "INFO": "🔵"}.get(sev, "⚪")


# ── CSS injection ───────────────────────────────────────────────────────────
def inject_css():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Ubuntu:wght@400;700&family=Instrument+Serif:ital,wght@0,400;1,400&display=swap');

    #MainMenu, footer, header { visibility: hidden; }
    .block-container { padding-top: 0 !important; padding-bottom: 0 !important; }
    [data-testid="stAppViewContainer"] {
        background: #0a0a0a !important;
        background-image:
            linear-gradient(rgba(255,255,255,0.018) 1px, transparent 1px),
            linear-gradient(90deg, rgba(255,255,255,0.018) 1px, transparent 1px) !important;
        background-size: 64px 64px !important;
    }
    [data-testid="stSidebar"] {
        background: #0d0d0d !important;
        border-right: 1px solid rgba(255,255,255,0.06) !important;
    }
    [data-testid="stSidebar"] * { color: #888 !important; }
    [data-testid="stSidebar"] .stSelectbox label,
    [data-testid="stSidebar"] .stRadio label { color: #666 !important; font-family: 'Ubuntu', monospace !important; font-size: 11px !important; letter-spacing: 0.1em !important; }

    /* ── Dashboard top bar ── */
    .dash-topbar {
        background: rgba(10,10,10,0.9);
        backdrop-filter: blur(16px);
        border-bottom: 1px solid rgba(255,255,255,0.07);
        padding: 14px 32px;
        display: flex; align-items: center; justify-content: space-between;
        position: sticky; top: 0; z-index: 999;
        margin: 0 -1rem 0 -1rem;
    }
    .dash-logo { font-family: 'Ubuntu', monospace; font-weight: 700; font-size: 12px; letter-spacing: 0.14em; color: #e8e8e8; }
    .dash-logo span { color: #f5a623; }
    .dash-store-tag { font-family: 'Ubuntu', monospace; font-size: 10px; letter-spacing: 0.12em; color: #555; }
    .dash-clock { font-family: 'Ubuntu', monospace; font-size: 11px; color: #f5a623; letter-spacing: 0.1em; }

    /* ── KPI cards ── */
    .kpi-row { display: flex; gap: 0; border: 1px solid rgba(255,255,255,0.07); margin-bottom: 24px; }
    .kpi-block {
        flex: 1; padding: 22px 20px;
        border-right: 1px solid rgba(255,255,255,0.05);
        background: rgba(255,255,255,0.02);
        transition: background 0.2s;
    }
    .kpi-block:last-child { border-right: none; }
    .kpi-block:hover { background: rgba(245,166,35,0.04); }
    .kpi-label { font-family: 'Ubuntu', monospace; font-size: 9px; letter-spacing: 0.16em; text-transform: uppercase; color: #444; margin-bottom: 6px; }
    .kpi-value { font-family: 'Instrument Serif', serif; font-size: 34px; line-height: 1; color: #e8e8e8; }
    .kpi-unit  { font-size: 16px; color: #f5a623; }
    .kpi-delta { font-family: 'Ubuntu', monospace; font-size: 10px; margin-top: 4px; }
    .kpi-delta.up   { color: #00e676; }
    .kpi-delta.down { color: #ff4d4d; }
    .kpi-delta.neu  { color: #555; }

    /* ── Section headers ── */
    .dash-section-hdr {
        display: flex; align-items: baseline; gap: 12px;
        margin: 28px 0 16px;
    }
    .dash-section-tag {
        font-family: 'Ubuntu', monospace; font-size: 9px;
        letter-spacing: 0.18em; color: #f5a623; text-transform: uppercase;
    }
    .dash-section-title {
        font-family: 'Instrument Serif', serif; font-size: 22px; color: #e8e8e8;
    }
    .dash-section-line { flex: 1; height: 1px; background: rgba(255,255,255,0.06); }

    /* ── Plot containers ── */
    .chart-box {
        border: 1px solid rgba(255,255,255,0.07);
        background: rgba(255,255,255,0.015);
        padding: 20px 16px 12px;
        position: relative;
    }
    .chart-corner { position: absolute; width: 10px; height: 10px; border-color: rgba(245,166,35,0.4); border-style: solid; }
    .chart-corner.tl { top:6px;left:6px; border-width:1px 0 0 1px; }
    .chart-corner.tr { top:6px;right:6px; border-width:1px 1px 0 0; }
    .chart-corner.bl { bottom:6px;left:6px; border-width:0 0 1px 1px; }
    .chart-corner.br { bottom:6px;right:6px; border-width:0 1px 1px 0; }
    .chart-title { font-family:'Ubuntu',monospace; font-size:10px; letter-spacing:0.14em; color:#555; text-transform:uppercase; margin-bottom:10px; }

    /* ── Funnel bars ── */
    .funnel-stage {
        margin-bottom: 14px;
    }
    .funnel-label-row { display:flex; justify-content:space-between; margin-bottom:4px; }
    .funnel-lbl { font-family:'Ubuntu',monospace; font-size:10px; letter-spacing:0.1em; color:#888; text-transform:uppercase; }
    .funnel-count { font-family:'Instrument Serif',serif; font-size:16px; color:#e8e8e8; }
    .funnel-drop { font-family:'Ubuntu',monospace; font-size:9px; color:#ff4d4d; }
    .funnel-bar-track { height:6px; background:rgba(255,255,255,0.05); position:relative; }
    .funnel-bar-fill  { height:100%; background: linear-gradient(90deg,#f5a623,#00d4ff); transition:width 0.8s ease; }

    /* ── Anomaly cards ── */
    .anom-card {
        border: 1px solid; padding: 16px 18px; margin-bottom: 10px;
        background: rgba(255,255,255,0.015);
        position: relative;
    }
    .anom-card-header { display:flex; justify-content:space-between; align-items:center; margin-bottom:6px; }
    .anom-type { font-family:'Ubuntu',monospace; font-size:9px; letter-spacing:0.15em; text-transform:uppercase; }
    .anom-sev  { font-family:'Ubuntu',monospace; font-size:9px; letter-spacing:0.12em; }
    .anom-desc { font-size:12px; color:#888; line-height:1.6; margin-bottom:6px; }
    .anom-action { font-family:'Ubuntu',monospace; font-size:10px; color:#f5a623; }

    /* ── Health indicators ── */
    .health-row { display:flex; gap:0; border:1px solid rgba(255,255,255,0.07); margin-bottom:10px; }
    .health-cell { flex:1; padding:14px 16px; border-right:1px solid rgba(255,255,255,0.05); background:rgba(255,255,255,0.015); }
    .health-cell:last-child { border-right:none; }
    .health-cell-lbl { font-family:'Ubuntu',monospace; font-size:9px; letter-spacing:0.13em; color:#444; text-transform:uppercase; }
    .health-cell-val { font-family:'Instrument Serif',serif; font-size:18px; margin-top:2px; }

    /* ── AI insight box ── */
    .ai-box {
        border: 1px solid rgba(245,166,35,0.25);
        background: rgba(245,166,35,0.04);
        padding: 18px 20px;
        margin-top: 8px;
    }
    .ai-box-header { font-family:'Ubuntu',monospace; font-size:9px; letter-spacing:0.16em; color:#f5a623; margin-bottom:10px; }
    .ai-box-body { font-size:13px; color:#aaa; line-height:1.8; white-space:pre-wrap; }

    /* ── Heatmap grid ── */
    .heatmap-grid { display:grid; grid-template-columns:repeat(3,1fr); gap:8px; }
    .hz-cell { padding:16px 14px; text-align:center; border:1px solid rgba(255,255,255,0.06); transition:transform 0.2s; }
    .hz-cell:hover { transform:translateY(-2px); }
    .hz-zone { font-family:'Ubuntu',monospace; font-size:9px; letter-spacing:0.14em; color:#666; text-transform:uppercase; margin-bottom:6px; }
    .hz-score { font-family:'Instrument Serif',serif; font-size:28px; line-height:1; }
    .hz-sub { font-size:10px; color:#555; margin-top:3px; }

    /* ── Tabs ── */
    .stTabs [data-baseweb="tab-list"] { background:transparent; border-bottom:1px solid rgba(255,255,255,0.07); gap:0; }
    .stTabs [data-baseweb="tab"] { background:transparent; color:#555; font-family:'Ubuntu',monospace; font-size:10px; letter-spacing:0.12em; text-transform:uppercase; border:none; padding:10px 20px; }
    .stTabs [aria-selected="true"] { color:#f5a623; border-bottom:2px solid #f5a623 !important; background:rgba(245,166,35,0.05); }

    /* ── Scrollbar ── */
    ::-webkit-scrollbar { width:4px; }
    ::-webkit-scrollbar-track { background:#0a0a0a; }
    ::-webkit-scrollbar-thumb { background:#222; }
    </style>
    """, unsafe_allow_html=True)


# ── Chart helpers ────────────────────────────────────────────────────────────

def make_bar_chart(labels, values, color=AMBER, title=""):
    fig = go.Figure(go.Bar(
        x=labels, y=values,
        marker=dict(
            color=values,
            colorscale=[[0, "rgba(245,166,35,0.3)"], [1, AMBER]],
            line=dict(width=0),
        ),
        text=[f"{v}" for v in values],
        textposition="outside",
        textfont=dict(size=10, color=TEXT),
    ))
    fig.update_layout(**PLOTLY_TMPL["layout"].to_plotly_json(), height=260, title=dict(text=title.upper(), font=dict(size=9, color=MUTED), x=0))
    return fig


def make_line_chart(x, y, color=AMBER, title="", y_format=None):
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=x, y=y, mode="lines+markers",
        line=dict(color=color, width=2),
        marker=dict(size=5, color=color),
        fill="tozeroy",
        fillcolor=f"rgba({int(color[1:3],16)},{int(color[3:5],16)},{int(color[5:7],16)},0.08)",
    ))
    fig.update_layout(**PLOTLY_TMPL["layout"].to_plotly_json(), height=220,
                      title=dict(text=title.upper(), font=dict(size=9, color=MUTED), x=0))
    if y_format == "percent":
        fig.update_yaxes(tickformat=".0%")
    return fig


def make_gauge(value, max_val, color=AMBER, label=""):
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        number=dict(font=dict(color=TEXT, size=28, family="Instrument Serif, serif")),
        gauge=dict(
            axis=dict(range=[0, max_val], tickcolor=MUTED, tickfont=dict(size=9, color=MUTED)),
            bar=dict(color=color, thickness=0.6),
            bgcolor="rgba(0,0,0,0)",
            borderwidth=1, bordercolor="rgba(255,255,255,0.07)",
            steps=[dict(range=[0, max_val], color="rgba(255,255,255,0.03)")],
            threshold=dict(line=dict(color=CYAN, width=2), thickness=0.75, value=max_val * 0.75),
        ),
        title=dict(text=label.upper(), font=dict(size=9, color=MUTED, family="Ubuntu, monospace")),
    ))
    fig.update_layout(**PLOTLY_TMPL["layout"].to_plotly_json(), height=200)
    return fig


def make_radar(zones, scores):
    fig = go.Figure(go.Scatterpolar(
        r=scores + [scores[0]],
        theta=zones + [zones[0]],
        fill="toself",
        fillcolor="rgba(245,166,35,0.1)",
        line=dict(color=AMBER, width=2),
        marker=dict(color=AMBER, size=5),
    ))
    # ✅ Do NOT unpack PLOTLY_TMPL here — it injects xaxis/yaxis which
    #    conflict with the polar config and kills the layout call
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Ubuntu, monospace", color=TEXT, size=11),
        margin=dict(l=12, r=12, t=28, b=12),
        polar=dict(
            bgcolor="rgba(0,0,0,0)",
            radialaxis=dict(
                visible=True,
                range=[0, 100],
                gridcolor="rgba(255,255,255,0.08)",
                tickfont=dict(size=8),
            ),
            angularaxis=dict(
                gridcolor="rgba(255,255,255,0.08)",
                tickfont=dict(size=9, color=TEXT),
            ),
        ),
        height=300,
    )
    return fig


# ── Main dashboard ────────────────────────────────────────────────────────────

def show():
    inject_css()
    data = load_data()

    # ── Sidebar ──────────────────────────────────────────────────────────────
    with st.sidebar:
        st.markdown("""
        <div style="padding:20px 0 12px; font-family:'Ubuntu',monospace; font-size:9px;
             letter-spacing:0.16em; color:#444; text-transform:uppercase;">
          // STORE SELECT
        </div>
        """, unsafe_allow_html=True)

        store_options = {
            sid: f"{info['name']} ({info['city']})"
            for sid, info in data["stores"].items()
        }
        selected_store = st.selectbox(
            "Store", list(store_options.keys()),
            format_func=lambda x: store_options[x],
            label_visibility="collapsed",
        )

        st.markdown("---")
        st.markdown("""
        <div style="font-family:'Ubuntu',monospace; font-size:9px; letter-spacing:0.14em; color:#333; text-transform:uppercase; padding-top:8px;">
          // DATA FEED
        </div>
        """, unsafe_allow_html=True)

        health = data["health"][selected_store]
        status_color = GREEN_OK if health["status"] == "HEALTHY" else (AMBER if health["status"] == "DEGRADED" else RED_CRIT)
        st.markdown(f"""
        <div style="margin-top:10px;padding:12px;border:1px solid rgba(255,255,255,0.06);background:rgba(255,255,255,0.02);">
          <div style="font-family:'Ubuntu',monospace;font-size:10px;color:{status_color};letter-spacing:0.12em;">
            ● {health['status']}
          </div>
          <div style="font-size:11px;color:#555;margin-top:4px;">
            Lag: {health['feed_lag_seconds']}s &nbsp;|&nbsp; Cams: {health['cameras_online']}/{health['cameras_total']}
          </div>
          <div style="font-size:10px;color:#444;margin-top:3px;">
            Events/hr: {health['events_last_hour']}
          </div>
        </div>
        """, unsafe_allow_html=True)

        if health.get("stale_feed"):
            st.markdown(f"""
            <div style="margin-top:8px;padding:10px;border:1px solid rgba(255,77,77,0.3);background:rgba(255,77,77,0.05);">
              <div style="font-family:'Ubuntu',monospace;font-size:9px;letter-spacing:0.12em;color:#ff4d4d;">
                ⚠ STALE FEED
              </div>
              <div style="font-size:10px;color:#555;margin-top:3px;">
                {health.get('stale_camera','Unknown camera')} offline
              </div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("---")
        st.markdown("""
        <div style="font-family:'Ubuntu',monospace; font-size:9px; letter-spacing:0.14em; color:#333; text-transform:uppercase; padding-top:4px; padding-bottom:8px;">
          // AI INSIGHTS
        </div>
        """, unsafe_allow_html=True)
        enable_ai = st.checkbox("Enable AI Analysis", value=False)
        st.markdown("""
        <div style="font-size:10px;color:#333;margin-top:4px;line-height:1.6">
          Requires GROK_API_KEY env var. Gracefully degrades offline.
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")
        if st.button("🔄  Refresh Data", use_container_width=True):
            st.cache_data.clear()
            st.rerun()

    # ── Top bar ───────────────────────────────────────────────────────────────
    store_info = data["stores"][selected_store]
    now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")

    st.markdown(f"""
    <div class="dash-topbar">
      <div class="dash-logo">
        <span>(</span>STORE INTELLIGENCE<span>)</span>
      </div>
      <div class="dash-store-tag">
        {selected_store} · {store_info['name']} · {store_info['city'].upper()}
      </div>
      <div class="dash-clock">⬡ {now_str}</div>
    </div>
    """, unsafe_allow_html=True)

    # ── Pull data for selected store ──────────────────────────────────────────
    metrics   = data["metrics"][selected_store]
    funnel    = data["funnel"][selected_store]
    heatmap_d = data["heatmap"][selected_store]["zones"]
    anomalies = data["anomalies"].get(selected_store, [])
    hourly    = data["hourly_traffic"].get(selected_store, [])
    conv7d    = data["seven_day_conversion"].get(selected_store, [])

    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

    # ── KPI strip ─────────────────────────────────────────────────────────────
    cr_pct   = metrics["conversion_rate"] * 100
    ab_pct   = metrics["abandonment_rate"] * 100
    rev_k    = metrics["revenue_inr"] / 1000

    st.markdown(f"""
    <div class="kpi-row">
      <div class="kpi-block">
        <div class="kpi-label">Unique Visitors</div>
        <div class="kpi-value">{metrics['unique_visitors']}<span class="kpi-unit"></span></div>
        <div class="kpi-delta neu">Today so far</div>
      </div>
      <div class="kpi-block">
        <div class="kpi-label">Conversion Rate</div>
        <div class="kpi-value">{cr_pct:.1f}<span class="kpi-unit">%</span></div>
        <div class="kpi-delta {'up' if cr_pct >= 28 else 'down'}">
          {'▲ above' if cr_pct >= 28 else '▼ below'} 28% threshold
        </div>
      </div>
      <div class="kpi-block">
        <div class="kpi-label">Queue Depth</div>
        <div class="kpi-value">{metrics['current_queue_depth']}<span class="kpi-unit"></span></div>
        <div class="kpi-delta {'down' if metrics['current_queue_depth'] > 5 else 'up'}">
          {'▼ HIGH — action needed' if metrics['current_queue_depth'] > 5 else '▲ within range'}
        </div>
      </div>
      <div class="kpi-block">
        <div class="kpi-label">Abandonment Rate</div>
        <div class="kpi-value">{ab_pct:.1f}<span class="kpi-unit">%</span></div>
        <div class="kpi-delta {'down' if ab_pct > 20 else 'neu'}">
          {'▼ elevated' if ab_pct > 20 else '● nominal'}
        </div>
      </div>
      <div class="kpi-block">
        <div class="kpi-label">Revenue Today</div>
        <div class="kpi-value">₹{rev_k:.0f}<span class="kpi-unit">K</span></div>
        <div class="kpi-delta neu">{metrics['converted_visitors']} transactions</div>
      </div>
      <div class="kpi-block">
        <div class="kpi-label">Active Staff</div>
        <div class="kpi-value">{metrics['staff_count_active']}<span class="kpi-unit"></span></div>
        <div class="kpi-delta neu">Excluded from metrics</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Tabs ──────────────────────────────────────────────────────────────────
    tab_metrics, tab_funnel, tab_heatmap, tab_anomalies, tab_health = st.tabs([
        "// METRICS", "// FUNNEL", "// HEATMAP", "// ANOMALIES", "// HEALTH"
    ])

    # ════════════════════════════════════════════════════════════════════════
    # TAB 1 — METRICS
    # ════════════════════════════════════════════════════════════════════════
    with tab_metrics:
        col_l, col_r = st.columns([3, 2], gap="medium")

        with col_l:
            st.markdown("""
            <div class="dash-section-hdr">
              <span class="dash-section-tag">// 01</span>
              <span class="dash-section-title">Hourly Traffic</span>
              <span class="dash-section-line"></span>
            </div>
            """, unsafe_allow_html=True)
            if hourly:
                fig = make_line_chart(
                    [h["hour"] for h in hourly],
                    [h["visitors"] for h in hourly],
                    color=AMBER,
                    title="Visitors per hour"
                )
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
            else:
                st.markdown("<div style='color:#444;font-size:12px;padding:20px'>No hourly data available.</div>", unsafe_allow_html=True)

            st.markdown("""
            <div class="dash-section-hdr">
              <span class="dash-section-tag">// 02</span>
              <span class="dash-section-title">Zone Dwell Time</span>
              <span class="dash-section-line"></span>
            </div>
            """, unsafe_allow_html=True)
            dwell_zones = list(metrics["avg_dwell_per_zone"].keys())
            dwell_vals  = list(metrics["avg_dwell_per_zone"].values())
            fig_dwell = make_bar_chart(dwell_zones, dwell_vals, title="Avg dwell seconds per zone")
            st.plotly_chart(fig_dwell, use_container_width=True, config={"displayModeBar": False})

        with col_r:
            st.markdown("""
            <div class="dash-section-hdr">
              <span class="dash-section-tag">// 03</span>
              <span class="dash-section-title">7-Day Conversion</span>
              <span class="dash-section-line"></span>
            </div>
            """, unsafe_allow_html=True)
            if conv7d:
                fig_7d = make_line_chart(
                    [c["date"][-5:] for c in conv7d],
                    [c["rate"] for c in conv7d],
                    color=CYAN,
                    title="Conversion rate trend",
                    y_format="percent",
                )
                st.plotly_chart(fig_7d, use_container_width=True, config={"displayModeBar": False})
            else:
                st.markdown("<div style='color:#444;font-size:12px;padding:20px'>7-day data available for BLR/MUM stores.</div>", unsafe_allow_html=True)

            st.markdown("""
            <div class="dash-section-hdr">
              <span class="dash-section-tag">// 04</span>
              <span class="dash-section-title">Conversion Gauge</span>
              <span class="dash-section-line"></span>
            </div>
            """, unsafe_allow_html=True)
            fig_gauge = make_gauge(cr_pct, 60, color=AMBER if cr_pct >= 25 else RED_CRIT, label="Conversion %")
            st.plotly_chart(fig_gauge, use_container_width=True, config={"displayModeBar": False})

        if enable_ai:
            st.markdown("""
            <div class="dash-section-hdr">
              <span class="dash-section-tag">// AI</span>
              <span class="dash-section-title">Metric Insights</span>
              <span class="dash-section-line"></span>
            </div>
            """, unsafe_allow_html=True)
            with st.spinner("Querying Grok..."):
                from pages.ai_analysis import analyse_metrics
                insight = analyse_metrics(metrics, store_info["name"])
            st.markdown(f"""
            <div class="ai-box">
              <div class="ai-box-header">⬡ GROK AI — METRIC ANALYSIS</div>
              <div class="ai-box-body">{insight}</div>
            </div>
            """, unsafe_allow_html=True)

    # ════════════════════════════════════════════════════════════════════════
    # TAB 2 — FUNNEL
    # ════════════════════════════════════════════════════════════════════════
    with tab_funnel:
        col_fl, col_fr = st.columns([2, 3], gap="medium")

        with col_fl:
            st.markdown("""
            <div class="dash-section-hdr">
              <span class="dash-section-tag">// FUNNEL</span>
              <span class="dash-section-title">Conversion Stages</span>
              <span class="dash-section-line"></span>
            </div>
            """, unsafe_allow_html=True)

            top_count = funnel["stages"][0]["count"]
            for stage in funnel["stages"]:
                bar_w = int(stage["count"] / top_count * 100)
                drop_html = f'<span class="funnel-drop">▼ {stage["dropoff_pct"]:.1f}% drop</span>' if stage["dropoff_pct"] > 0 else ""
                st.markdown(f"""
                <div class="funnel-stage">
                  <div class="funnel-label-row">
                    <span class="funnel-lbl">{stage['label']}</span>
                    <span>{drop_html}&nbsp;<span class="funnel-count">{stage['count']}</span></span>
                  </div>
                  <div class="funnel-bar-track">
                    <div class="funnel-bar-fill" style="width:{bar_w}%"></div>
                  </div>
                </div>
                """, unsafe_allow_html=True)

            st.markdown(f"""
            <div style="margin-top:20px;border:1px solid rgba(255,255,255,0.06);padding:14px;">
              <div style="font-family:'Ubuntu',monospace;font-size:9px;letter-spacing:0.14em;color:#444;text-transform:uppercase;margin-bottom:8px">
                Session Stats
              </div>
              <div style="display:flex;gap:20px">
                <div>
                  <div style="font-family:'Ubuntu',monospace;font-size:9px;color:#555">RE-ENTRIES</div>
                  <div style="font-family:'Instrument Serif',serif;font-size:24px;color:#f5a623">{funnel['reentry_count']}</div>
                </div>
                <div>
                  <div style="font-family:'Ubuntu',monospace;font-size:9px;color:#555">AVG SESSION</div>
                  <div style="font-family:'Instrument Serif',serif;font-size:24px;color:#e8e8e8">{funnel['avg_session_duration_min']:.1f}<span style="font-size:14px;color:#555"> min</span></div>
                </div>
              </div>
            </div>
            """, unsafe_allow_html=True)

        with col_fr:
            st.markdown("""
            <div class="dash-section-hdr">
              <span class="dash-section-tag">// VISUAL</span>
              <span class="dash-section-title">Funnel Chart</span>
              <span class="dash-section-line"></span>
            </div>
            """, unsafe_allow_html=True)
            stages = funnel["stages"]
            fig_funnel = go.Figure(go.Funnel(
                y=[s["label"] for s in stages],
                x=[s["count"] for s in stages],
                textinfo="value+percent initial",
                marker=dict(
                    color=[AMBER, "#d4891f", "#a0671a", "#6b4212"],
                    line=dict(width=0),
                ),
                connector=dict(line=dict(color="rgba(255,255,255,0.06)", width=1)),
                textfont=dict(family="Ubuntu, monospace", size=11, color=BG),
            ))
            fig_funnel.update_layout(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Ubuntu, monospace", color=TEXT, size=11),
    margin=dict(l=12, r=12, t=28, b=12),
    height=320,
)

            fig_funnel.update_yaxes(
                autorange="reversed"
            )
            st.plotly_chart(fig_funnel, use_container_width=True, config={"displayModeBar": False})

        if enable_ai:
            from pages.ai_analysis import analyse_funnel
            with st.spinner("Querying Grok..."):
                insight = analyse_funnel(funnel, store_info["name"])
            st.markdown(f"""
            <div class="ai-box">
              <div class="ai-box-header">⬡ GROK AI — FUNNEL ANALYSIS</div>
              <div class="ai-box-body">{insight}</div>
            </div>
            """, unsafe_allow_html=True)

    # ════════════════════════════════════════════════════════════════════════
    # TAB 3 — HEATMAP
    # ════════════════════════════════════════════════════════════════════════
    with tab_heatmap:
        col_hl, col_hr = st.columns([2, 3], gap="medium")

        with col_hl:
            st.markdown("""
            <div class="dash-section-hdr">
              <span class="dash-section-tag">// ZONES</span>
              <span class="dash-section-title">Zone Heatmap</span>
              <span class="dash-section-line"></span>
            </div>
            """, unsafe_allow_html=True)

            cells_html = ""
            # for zone in heatmap_d:
            #     score = zone["normalized_score"]
            #     # intensity mapped to amber alpha
            #     alpha = 0.05 + (score / 100) * 0.45
            #     bg = f"rgba(245,166,35,{alpha:.2f})"
            #     conf_clr = CYAN if zone["data_confidence"] == "HIGH" else AMBER
            #     cells_html += f"""
            #     <div class="hz-cell" style="background:{bg}">
            #       <div class="hz-zone">{zone['zone_id']}</div>
            #       <div class="hz-score" style="color:#{'f5a623' if score > 60 else 'e8e8e8'}">{score}</div>
            #       <div class="hz-sub">{zone['visit_frequency']} visits · {zone['avg_dwell_sec']}s</div>
            #       <div style="font-size:8px;color:{conf_clr};margin-top:3px;font-family:'Ubuntu',monospace;letter-spacing:0.1em">
            #         {zone['data_confidence']}
            #       </div>
            #     </div>
            #     """
                
            st.markdown(f'<div class="heatmap-grid">{cells_html}</div>', unsafe_allow_html=True)
            st.markdown("""
            <div style="margin-top:10px;font-family:'Ubuntu',monospace;font-size:9px;color:#333;letter-spacing:0.1em">
              Score 0–100 normalised · CYAN = high confidence · AMBER = &lt;20 sessions
            </div>
            """, unsafe_allow_html=True)

        with col_hr:
            st.markdown("""
            <div class="dash-section-hdr">
              <span class="dash-section-tag">// RADAR</span>
              <span class="dash-section-title">Zone Radar</span>
              <span class="dash-section-line"></span>
            </div>
            """, unsafe_allow_html=True)
            zone_names  = [z["zone_id"] for z in heatmap_d]
            zone_scores = [z["normalized_score"] for z in heatmap_d]
            fig_radar   = make_radar(zone_names, zone_scores)
            st.plotly_chart(fig_radar, use_container_width=True, config={"displayModeBar": False})

            st.markdown("""
            <div class="dash-section-hdr" style="margin-top:0">
              <span class="dash-section-tag">// DWELL</span>
              <span class="dash-section-title">Visit vs Dwell</span>
              <span class="dash-section-line"></span>
            </div>
            """, unsafe_allow_html=True)
            fig_scatter = go.Figure(go.Scatter(
                x=[z["visit_frequency"] for z in heatmap_d],
                y=[z["avg_dwell_sec"] for z in heatmap_d],
                mode="markers+text",
                text=[z["zone_id"] for z in heatmap_d],
                textposition="top center",
                textfont=dict(size=9, color=TEXT),
                marker=dict(
                    size=[z["normalized_score"] / 4 + 8 for z in heatmap_d],
                    color=[z["normalized_score"] for z in heatmap_d],
                    colorscale=[[0, "rgba(245,166,35,0.3)"], [1, AMBER]],
                    line=dict(width=0),
                ),
            ))
            fig_scatter.update_layout(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Ubuntu, monospace", color=TEXT, size=11),
    margin=dict(l=12, r=12, t=28, b=12),
    xaxis=dict(title="Visit Frequency", gridcolor="rgba(255,255,255,0.05)"),
    yaxis=dict(title="Avg Dwell (s)", gridcolor="rgba(255,255,255,0.05)"),
    height=240,
)
            st.plotly_chart(fig_scatter, use_container_width=True, config={"displayModeBar": False})

        if enable_ai:
            from pages.ai_analysis import analyse_heatmap
            with st.spinner("Querying Grok..."):
                insight = analyse_heatmap(heatmap_d, store_info["name"])
            st.markdown(f"""
            <div class="ai-box">
              <div class="ai-box-header">⬡ GROK AI — ZONE ANALYSIS</div>
              <div class="ai-box-body">{insight}</div>
            </div>
            """, unsafe_allow_html=True)

    # ════════════════════════════════════════════════════════════════════════
    # TAB 4 — ANOMALIES
    # ════════════════════════════════════════════════════════════════════════
    with tab_anomalies:
        st.markdown("""
        <div class="dash-section-hdr">
          <span class="dash-section-tag">// ALERTS</span>
          <span class="dash-section-title">Active Anomalies</span>
          <span class="dash-section-line"></span>
        </div>
        """, unsafe_allow_html=True)

        if not anomalies:
            st.markdown(f"""
            <div style="border:1px solid rgba(0,230,118,0.25);background:rgba(0,230,118,0.04);
                        padding:24px;text-align:center">
              <div style="font-size:28px;margin-bottom:8px">✅</div>
              <div style="font-family:'Ubuntu',monospace;font-size:11px;letter-spacing:0.14em;color:{GREEN_OK}">
                NO ACTIVE ANOMALIES
              </div>
              <div style="font-size:12px;color:#444;margin-top:6px">
                All metrics within expected ranges for {store_info['name']}
              </div>
            </div>
            """, unsafe_allow_html=True)
        else:
            for anom in anomalies:
                sev_color = severity_color(anom["severity"])
                icon = severity_icon(anom["severity"])
                resolved = anom.get("resolved", False)
                opacity = "0.5" if resolved else "1"
                st.markdown(f"""
                <div class="anom-card" style="border-color:{sev_color}33;opacity:{opacity}">
                  <div class="anom-card-header">
                    <div>
                      <span class="anom-type" style="color:{sev_color}">{icon} {anom['type'].replace('_',' ')}</span>
                      &nbsp;&nbsp;
                      <span style="font-family:'Ubuntu',monospace;font-size:9px;color:#333">
                        {anom['detected_at'][11:16]} UTC
                      </span>
                    </div>
                    <span class="anom-sev" style="color:{sev_color}">
                      {'✓ RESOLVED' if resolved else anom['severity']}
                    </span>
                  </div>
                  <div class="anom-desc">{anom['description']}</div>
                  <div class="anom-action">→ {anom['suggested_action']}</div>
                </div>
                """, unsafe_allow_html=True)

        if enable_ai:
            from pages.ai_analysis import analyse_anomalies
            with st.spinner("Querying Grok..."):
                insight = analyse_anomalies(anomalies, store_info["name"])
            st.markdown(f"""
            <div class="ai-box" style="margin-top:20px">
              <div class="ai-box-header">⬡ GROK AI — ANOMALY PRIORITISATION</div>
              <div class="ai-box-body">{insight}</div>
            </div>
            """, unsafe_allow_html=True)

    # ════════════════════════════════════════════════════════════════════════
    # TAB 5 — HEALTH
    # ════════════════════════════════════════════════════════════════════════
    with tab_health:
        st.markdown("""
        <div class="dash-section-hdr">
          <span class="dash-section-tag">// SERVICE</span>
          <span class="dash-section-title">Feed Health</span>
          <span class="dash-section-line"></span>
        </div>
        """, unsafe_allow_html=True)

        all_health = data["health"]
        for sid, h in all_health.items():
            sname = data["stores"][sid]["name"]
            status_c = GREEN_OK if h["status"] == "HEALTHY" else (AMBER if h["status"] == "DEGRADED" else RED_CRIT)
            lag_c    = GREEN_OK if h["feed_lag_seconds"] < 60 else (AMBER if h["feed_lag_seconds"] < 300 else RED_CRIT)
            st.markdown(f"""
            <div class="health-row" style="border-left:2px solid {status_c}33">
              <div class="health-cell" style="min-width:220px">
                <div class="health-cell-lbl">Store</div>
                <div class="health-cell-val" style="color:{status_c};font-size:14px">{sname}</div>
                <div style="font-family:'Ubuntu',monospace;font-size:9px;color:#333;margin-top:2px">{sid}</div>
              </div>
              <div class="health-cell">
                <div class="health-cell-lbl">Status</div>
                <div class="health-cell-val" style="color:{status_c};font-size:16px">● {h['status']}</div>
              </div>
              <div class="health-cell">
                <div class="health-cell-lbl">Feed Lag</div>
                <div class="health-cell-val" style="color:{lag_c}">{h['feed_lag_seconds']}s</div>
              </div>
              <div class="health-cell">
                <div class="health-cell-lbl">Cameras</div>
                <div class="health-cell-val">{h['cameras_online']}<span style="font-size:13px;color:#444">/{h['cameras_total']}</span></div>
              </div>
              <div class="health-cell">
                <div class="health-cell-lbl">Events / hr</div>
                <div class="health-cell-val">{h['events_last_hour']}</div>
              </div>
              <div class="health-cell">
                <div class="health-cell-lbl">Stale</div>
                <div class="health-cell-val" style="color:{'#ff4d4d' if h['stale_feed'] else GREEN_OK}">
                  {'⚠ YES' if h['stale_feed'] else '✓ NO'}
                </div>
              </div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("""
        <div class="dash-section-hdr" style="margin-top:28px">
          <span class="dash-section-tag">// NETWORK</span>
          <span class="dash-section-title">Cross-Store Events</span>
          <span class="dash-section-line"></span>
        </div>
        """, unsafe_allow_html=True)
        store_ids = list(all_health.keys())
        events    = [all_health[s]["events_last_hour"] for s in store_ids]
        fig_events = make_bar_chart(
            [data["stores"][s]["city"] for s in store_ids],
            events, color=CYAN, title="Events per hour by store"
        )
        st.plotly_chart(fig_events, use_container_width=True, config={"displayModeBar": False})

        if enable_ai:
            from pages.ai_analysis import analyse_cross_store
            with st.spinner("Querying Grok..."):
                all_m = {sid: data["metrics"][sid] for sid in store_ids}
                insight = analyse_cross_store(all_m)
            st.markdown(f"""
            <div class="ai-box" style="margin-top:16px">
              <div class="ai-box-header">⬡ GROK AI — CROSS-STORE PERFORMANCE</div>
              <div class="ai-box-body">{insight}</div>
            </div>
            """, unsafe_allow_html=True)

    # ── Footer ────────────────────────────────────────────────────────────────
    st.markdown("""
    <div style="margin-top:48px;padding-top:16px;border-top:1px solid rgba(255,255,255,0.05);
                font-family:'Ubuntu',monospace;font-size:10px;color:#222;text-align:center;
                letter-spacing:0.1em">
      STORE INTELLIGENCE API · PURPLLE TECH CHALLENGE 2026 · ROUND 2 ·
      DATA REFRESHES EVERY 30s
    </div>
    """, unsafe_allow_html=True)
