# Store Intelligence Dashboard
### Purplle Tech Challenge 2026 — Round 2

A Streamlit-based analytics dashboard for the Apex Retail Store Intelligence pipeline.
Visualises real-time metrics from the detection API: visitors, conversion funnel, zone heatmap, anomalies, and feed health.

---

## Quick Start (5 commands)

```bash
git clone <repo-url> && cd purplle-dashboard

# Build and run
docker compose up --build

# Open in browser
open http://localhost:8501
```

Or run locally without Docker:

```bash
pip install -r requirements.txt
streamlit run app.py
```

---

## Enabling AI Insights (Grok)

The dashboard integrates with xAI's Grok API for contextual store analysis.
If the key is absent, it gracefully shows: *"No analysis available offline"*.

```bash
# With Docker:
GROK_API_KEY=your-key docker compose up

# Local:
GROK_API_KEY=your-key streamlit run app.py
```

---

## Pages

| Page | Description |
|------|-------------|
| **Overview** | Landing page — pipeline architecture, live anomaly preview, feature overview |
| **Dashboard** | Full analytics: KPIs, hourly traffic, funnel, zone heatmap, anomalies, feed health |

---

## Data

`data/fake_data.json` contains simulated API responses matching the schemas defined in the challenge:

- `GET /stores/{id}/metrics` → KPIs, dwell, conversion
- `GET /stores/{id}/funnel`  → 4-stage funnel with drop-off
- `GET /stores/{id}/heatmap` → Zone visit frequency + dwell scores
- `GET /stores/{id}/anomalies` → Active alerts with severity + suggested actions
- `GET /health`              → Per-store camera + feed status

---

## Project Structure

```
purplle-dashboard/
├── app.py                  # Streamlit entrypoint + page router
├── pages/
│   ├── landing.py          # Overview / landing page
│   ├── dashboard.py        # Analytics dashboard
│   └── ai_analysis.py      # Grok AI integration (with offline fallback)
├── data/
│   └── fake_data.json      # Simulated store API responses
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

---

© 2026 Store Intelligence — Purplle Tech Challenge Round 2
# purplle-Dashboard
