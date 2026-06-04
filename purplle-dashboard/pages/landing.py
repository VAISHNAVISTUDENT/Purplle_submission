import streamlit as st

def show():
    # ── Custom CSS: mirrors the HTML reference aesthetic ──────────────────────
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Ubuntu:wght@400;700&family=Instrument+Serif:ital,wght@0,400;1,400&display=swap');

    :root {
      --bg:        #0a0a0a;
      --amber:     #f5a623;
      --amber-dim: #b97a18;
      --amber-glow:rgba(245,166,35,0.18);
      --cyan:      #00d4ff;
      --text:      #e8e8e8;
      --muted:     #666;
    }

    /* hide default streamlit chrome */
    #MainMenu, footer, header { visibility: hidden; }
    .block-container { padding-top: 0 !important; max-width: 100% !important; }
    [data-testid="stAppViewContainer"] {
        background: #0a0a0a;
        background-image:
            linear-gradient(rgba(255,255,255,0.025) 1px, transparent 1px),
            linear-gradient(90deg, rgba(255,255,255,0.025) 1px, transparent 1px);
        background-size: 64px 64px;
    }
    [data-testid="stSidebar"] { background: #0d0d0d !important; border-right: 1px solid rgba(255,255,255,0.07); }

    /* ── NAV ── */
    .top-nav {
        position: sticky; top: 0; z-index: 999;
        background: rgba(10,10,10,0.85);
        backdrop-filter: blur(16px);
        border-bottom: 1px solid rgba(255,255,255,0.07);
        padding: 18px 48px;
        display: flex; align-items: center; justify-content: space-between;
        margin: 0 -1rem;
    }
    .nav-logo {
        font-family: 'Ubuntu', monospace;
        font-weight: 700; font-size: 13px;
        letter-spacing: 0.15em; color: #e8e8e8;
    }
    .logo-bracket { color: #f5a623; }
    .nav-links { display: flex; gap: 28px; }
    .nav-links a {
        font-family: 'Ubuntu', monospace;
        font-size: 10px; letter-spacing: 0.12em;
        text-transform: uppercase; color: #666;
        text-decoration: none; transition: color 0.2s;
    }

    /* ── HERO ── */
    .hero-section {
        min-height: 90vh;
        display: flex; flex-direction: column;
        align-items: center; justify-content: center;
        text-align: center;
        padding: 80px 24px 60px;
        position: relative;
        overflow: hidden;
    }
    .hero-section::before {
        content: '';
        position: absolute;
        width: 600px; height: 600px; border-radius: 50%;
        background: radial-gradient(circle, rgba(245,166,35,0.13) 0%, transparent 70%);
        top: 5%; left: 50%; transform: translateX(-50%);
        pointer-events: none; animation: blob 8s ease-in-out infinite alternate;
    }
    @keyframes blob {
        from { transform: translateX(-50%) scale(1); opacity: 0.6; }
        to   { transform: translateX(-50%) scale(1.2) translateY(-20px); opacity: 1; }
    }

    .hero-pill {
        display: inline-flex; align-items: center; gap: 8px;
        font-family: 'Ubuntu', monospace;
        font-size: 9px; letter-spacing: 0.18em; color: #f5a623;
        border: 1px solid rgba(245,166,35,0.3);
        padding: 6px 14px; margin-bottom: 40px;
        animation: fadeUp 0.8s ease both;
    }
    .blink-dot {
        display: inline-block; width: 6px; height: 6px;
        border-radius: 50%; background: #f5a623;
        animation: blink 2s ease-in-out infinite;
    }
    @keyframes blink {
        0%,100% { opacity:1; } 50% { opacity:0.2; }
    }

    .hero-title-small {
        font-family: 'Instrument Serif', serif;
        font-size: clamp(44px, 5vw, 72px);
        color: #555; letter-spacing: 0.02em; line-height: 0.9;
        display: block; animation: fadeUp 0.8s 0.1s ease both;
    }
    .hero-title-big {
        font-family: 'Instrument Serif', serif;
        font-size: clamp(72px, 13vw, 160px);
        background: linear-gradient(135deg, #ffffff 30%, #f5a623 70%, #00d4ff 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        line-height: 0.9; letter-spacing: 0.01em;
        animation: fadeUp 0.8s 0.15s ease both;
    }
    .hero-sub {
        max-width: 500px;
        font-family: 'Ubuntu', sans-serif;
        font-size: 14px; color: #777;
        line-height: 1.8; margin-top: 28px;
        animation: fadeUp 0.8s 0.25s ease both;
    }

    /* CTA row */
    .cta-row {
        display: flex; gap: 16px; margin-top: 40px; justify-content: center;
        animation: fadeUp 0.8s 0.35s ease both;
    }
    .btn-primary {
        display: inline-flex; align-items: center; gap: 8px;
        background: #f5a623; color: #000;
        font-family: 'Ubuntu', monospace; font-size: 11px;
        font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase;
        padding: 13px 26px; text-decoration: none;
        transition: transform 0.2s, box-shadow 0.2s;
    }
    .btn-primary:hover { transform: translateY(-2px); box-shadow: 0 8px 32px rgba(245,166,35,0.35); }
    .btn-ghost {
        display: inline-flex; align-items: center;
        font-family: 'Ubuntu', monospace; font-size: 10px;
        letter-spacing: 0.1em; color: #666;
        border: 1px solid rgba(255,255,255,0.09);
        padding: 13px 22px; text-decoration: none;
        transition: color 0.2s, border-color 0.2s;
    }
    .btn-ghost:hover { color: #e8e8e8; border-color: rgba(255,255,255,0.2); }

    /* Metrics strip */
    .metrics-strip {
        display: flex; margin-top: 68px;
        border: 1px solid rgba(255,255,255,0.07);
        animation: fadeUp 0.8s 0.5s ease both;
    }
    .metric-block {
        display: flex; flex-direction: column; align-items: center;
        padding: 20px 44px; gap: 4px;
        background: rgba(255,255,255,0.02);
    }
    .metric-block:not(:last-child) { border-right: 1px solid rgba(255,255,255,0.07); }
    .metric-val {
        font-family: 'Instrument Serif', serif;
        font-size: 38px; line-height: 1; color: #e8e8e8;
    }
    .metric-unit { font-size: 18px; color: #f5a623; }
    .metric-lbl {
        font-family: 'Ubuntu', monospace;
        font-size: 9px; letter-spacing: 0.14em;
        text-transform: uppercase; color: #555;
    }

    @keyframes fadeUp {
        from { opacity: 0; transform: translateY(22px); }
        to   { opacity: 1; transform: translateY(0); }
    }

    /* ── SECTION: What We Built ── */
    .section-wrap {
        max-width: 1100px; margin: 0 auto;
        padding: 100px 48px;
    }
    .section-tag {
        font-family: 'Ubuntu', monospace;
        font-size: 10px; letter-spacing: 0.18em; color: #f5a623;
        display: block; margin-bottom: 16px;
    }
    .section-title {
        font-family: 'Instrument Serif', serif;
        font-size: clamp(42px, 5vw, 68px);
        line-height: 0.95; letter-spacing: 0.01em;
        color: #e8e8e8;
    }
    .section-title em {
        font-style: normal;
        background: linear-gradient(135deg, #f5a623, #00d4ff);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        background-clip: text;
    }

    /* feature cards */
    .feat-grid {
        display: grid; grid-template-columns: repeat(3, 1fr); gap: 1px;
        margin-top: 56px; border: 1px solid rgba(255,255,255,0.07);
    }
    .feat-card {
        background: rgba(255,255,255,0.02);
        padding: 32px 28px;
        border-right: 1px solid rgba(255,255,255,0.05);
        transition: background 0.2s;
    }
    .feat-card:hover { background: rgba(245,166,35,0.04); }
    .feat-icon { font-size: 28px; color: #f5a623; line-height: 1; margin-bottom: 12px; }
    .feat-title {
        font-family: 'Instrument Serif', serif;
        font-size: 22px; color: #e8e8e8; margin-bottom: 8px;
    }
    .feat-desc { font-size: 13px; color: #666; line-height: 1.7; }

    /* Pipeline diagram */
    .pipeline {
        display: flex; align-items: center; gap: 0;
        border: 1px solid rgba(255,255,255,0.07);
        margin-top: 56px; overflow: hidden;
    }
    .pipe-step {
        flex: 1; padding: 28px 20px;
        background: rgba(255,255,255,0.02);
        text-align: center;
        border-right: 1px solid rgba(255,255,255,0.07);
        position: relative;
    }
    .pipe-step:last-child { border-right: none; }
    .pipe-emoji { font-size: 28px; display: block; margin-bottom: 10px; }
    .pipe-label {
        font-family: 'Ubuntu', monospace;
        font-size: 10px; letter-spacing: 0.12em;
        text-transform: uppercase; color: #f5a623;
    }
    .pipe-desc { font-size: 11px; color: #555; margin-top: 6px; line-height: 1.5; }

    /* anomaly callout */
    .anom-strip {
        display: flex; gap: 0;
        border: 1px solid rgba(245,166,35,0.25);
        margin-top: 56px;
    }
    .anom-block { flex: 1; padding: 28px 24px; border-right: 1px solid rgba(255,255,255,0.05); }
    .anom-block:last-child { border-right: none; }
    .anom-sev-crit { color: #ff4d4d; font-size: 10px; letter-spacing: 0.15em; font-family: 'Ubuntu', monospace; }
    .anom-sev-warn { color: #f5a623; font-size: 10px; letter-spacing: 0.15em; font-family: 'Ubuntu', monospace; }
    .anom-sev-info { color: #00d4ff; font-size: 10px; letter-spacing: 0.15em; font-family: 'Ubuntu', monospace; }
    .anom-title { font-family: 'Instrument Serif', serif; font-size: 18px; color: #e8e8e8; margin: 8px 0 6px; }
    .anom-body { font-size: 12px; color: #555; line-height: 1.6; }

    /* contact / footer */
    .contact-section {
        border-top: 1px solid rgba(255,255,255,0.07);
        text-align: center; padding: 100px 48px 60px;
        position: relative;
    }
    .contact-section::before {
        content: '';
        position: absolute; inset: 0;
        background: radial-gradient(ellipse 50% 60% at 50% 100%, rgba(0,212,255,0.06), transparent 70%);
        pointer-events: none;
    }
    .footer-bar {
        margin-top: 60px; padding-top: 24px;
        border-top: 1px solid rgba(255,255,255,0.06);
        font-family: 'Ubuntu', monospace; font-size: 11px; color: #333;
        text-align: center;
    }
    </style>
    """, unsafe_allow_html=True)

    # ── NAV ──────────────────────────────────────────────────────────────────
    st.markdown("""
    <div class="top-nav">
      <div class="nav-logo">
        <span class="logo-bracket">(</span>STORE INTELLIGENCE<span class="logo-bracket">)</span>
      </div>
      <div class="nav-links">
        <a href="#">Pipeline</a>
        <a href="#">API</a>
        <a href="#">Dashboard</a>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # ── HERO ─────────────────────────────────────────────────────────────────
    st.markdown("""
    <section class="hero-section">
      <div class="hero-pill">
        <span class="blink-dot"></span>
        CCTV → EVENTS · REAL-TIME · RETAIL INTELLIGENCE
      </div>

      <span class="hero-title-small">OFFLINE STORE</span>
      <span class="hero-title-big">INTELLIGENCE<br/>API</span>

      <p class="hero-sub">
        Raw CCTV footage → structured behavioural events → live retail analytics.<br/>
        Conversion rate. Queue depth. Zone dwell. All in real time.
      </p>

      <div class="cta-row">
        <a class="btn-primary" href="#">→ Open Dashboard</a>
        <a class="btn-ghost" href="#">VIEW PIPELINE ↓</a>
      </div>

      <div class="metrics-strip">
        <div class="metric-block">
          <span class="metric-val">5<span class="metric-unit">+</span></span>
          <span class="metric-lbl">Stores Live</span>
        </div>
        <div class="metric-block">
          <span class="metric-val">1454<span class="metric-unit"></span></span>
          <span class="metric-lbl">Visitors Today</span>
        </div>
        <div class="metric-block">
          <span class="metric-val">29.2<span class="metric-unit">%</span></span>
          <span class="metric-lbl">Avg Conversion</span>
        </div>
        <div class="metric-block">
          <span class="metric-val">100<span class="metric-unit">ms</span></span>
          <span class="metric-lbl">Event Latency</span>
        </div>
      </div>
    </section>
    """, unsafe_allow_html=True)

    # ── PIPELINE SECTION ─────────────────────────────────────────────────────
    st.markdown("""
    <div class="section-wrap">
      <span class="section-tag">// ARCHITECTURE</span>
      <h2 class="section-title">End-to-end from<br/><em>frame to insight</em></h2>

      <div class="pipeline">
        <div class="pipe-step">
          <span class="pipe-emoji">📹</span>
          <div class="pipe-label">CCTV Clips</div>
          <div class="pipe-desc">1080p 15fps<br/>3 angles/store<br/>Face-blurred</div>
        </div>
        <div class="pipe-step">
          <span class="pipe-emoji">🔍</span>
          <div class="pipe-label">Detection</div>
          <div class="pipe-desc">YOLOv8 + ByteTrack<br/>Re-ID per session<br/>Staff exclusion</div>
        </div>
        <div class="pipe-step">
          <span class="pipe-emoji">⚡</span>
          <div class="pipe-label">Event Stream</div>
          <div class="pipe-desc">Structured JSONL<br/>ENTRY/EXIT/DWELL<br/>Queue depth</div>
        </div>
        <div class="pipe-step">
          <span class="pipe-emoji">🧠</span>
          <div class="pipe-label">Intelligence API</div>
          <div class="pipe-desc">FastAPI + PostgreSQL<br/>Real-time metrics<br/>Anomaly detection</div>
        </div>
        <div class="pipe-step">
          <span class="pipe-emoji">📊</span>
          <div class="pipe-label">Dashboard</div>
          <div class="pipe-desc">Live funnel<br/>Zone heatmap<br/>Alerts feed</div>
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # ── CAPABILITIES ─────────────────────────────────────────────────────────
    st.markdown("""
    <div class="section-wrap" style="padding-top:0">
      <span class="section-tag">// CAPABILITIES</span>
      <h2 class="section-title">Built for<br/><em>real operations</em></h2>

      <div class="feat-grid">
        <div class="feat-card">
          <div class="feat-icon">⬡</div>
          <div class="feat-title">Visitor Counting</div>
          <p class="feat-desc">
            Per-person tracking with Re-ID tokens. Group entry splits into individual counts.
            Staff excluded automatically via uniform classification.
          </p>
        </div>
        <div class="feat-card">
          <div class="feat-icon">⬡</div>
          <div class="feat-title">Conversion Funnel</div>
          <p class="feat-desc">
            Entry → Zone Engagement → Billing Queue → Purchase. Drop-off at each stage.
            POS correlation by time window — no customer ID required.
          </p>
        </div>
        <div class="feat-card">
          <div class="feat-icon">⬡</div>
          <div class="feat-title">Zone Heatmap</div>
          <p class="feat-desc">
            Visit frequency and avg dwell per zone, normalised 0–100. Identifies dead zones
            and high-engagement areas instantly.
          </p>
        </div>
        <div class="feat-card">
          <div class="feat-icon">⬡</div>
          <div class="feat-title">Anomaly Detection</div>
          <p class="feat-desc">
            Queue spikes, conversion drops vs 7-day baseline, stale camera feeds.
            Severity levels: INFO / WARN / CRITICAL with suggested actions.
          </p>
        </div>
        <div class="feat-card">
          <div class="feat-icon">⬡</div>
          <div class="feat-title">Re-entry Handling</div>
          <p class="feat-desc">
            Same physical person re-entering emits a REENTRY event — not a second
            ENTRY. Solves a known vendor inflation problem at source.
          </p>
        </div>
        <div class="feat-card">
          <div class="feat-icon">⬡</div>
          <div class="feat-title">Production Ready</div>
          <p class="feat-desc">
            Containerised with Docker Compose. Structured logging. Idempotent ingest.
            Graceful degradation. &gt;70% test coverage. Runs on <code style="color:#f5a623">docker compose up</code>.
          </p>
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # ── LIVE ANOMALIES PREVIEW ────────────────────────────────────────────────
    st.markdown("""
    <div class="section-wrap" style="padding-top:0">
      <span class="section-tag">// LIVE ANOMALIES</span>
      <h2 class="section-title">Active alerts<br/><em>right now</em></h2>

      <div class="anom-strip">
        <div class="anom-block">
          <div class="anom-sev-crit">● CRITICAL</div>
          <div class="anom-title">Queue Spike — Mumbai</div>
          <div class="anom-body">Queue depth 7, sustained 22 min. Abandonment 28% above baseline. Open express counter immediately.</div>
        </div>
        <div class="anom-block">
          <div class="anom-sev-warn">● WARN</div>
          <div class="anom-title">Conversion Drop — Mumbai</div>
          <div class="anom-body">Rate 28.1% vs 7-day avg 34.2%. Review checkout friction and billing layout for current shift.</div>
        </div>
        <div class="anom-block">
          <div class="anom-sev-warn">● WARN</div>
          <div class="anom-title">Stale Camera — Delhi</div>
          <div class="anom-body">CAM_FLOOR_01 offline 13 min. Feed lag 830s. Data confidence reduced for floor metrics.</div>
        </div>
        <div class="anom-block">
          <div class="anom-sev-info">● INFO</div>
          <div class="anom-title">Dead Zone — Bangalore</div>
          <div class="anom-body">FRAGRANCES zone zero visits for 38 min. Check signage visibility or add promotional placement.</div>
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # ── CONTACT / FOOTER ─────────────────────────────────────────────────────
    st.markdown("""
    <div class="contact-section">
      <span class="section-tag">// PURPLLE TECH CHALLENGE — ROUND 2</span>
      <h2 class="section-title" style="margin-top:16px">
        Built end-to-end.<br/><em>Backed by data.</em>
      </h2>
      <p style="font-family:'Ubuntu',sans-serif;font-size:14px;color:#555;margin-top:20px;line-height:1.8">
        CCTV detection pipeline · Behavioural event stream · Real-time Intelligence API · Live dashboard
      </p>
      <div class="footer-bar">
        © 2026 Store Intelligence — Purplle Tech Challenge 2026 · Round 2
      </div>
    </div>
    """, unsafe_allow_html=True)
