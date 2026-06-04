"""
AI Analysis module — uses Groq API when available,
falls back to "No analysis available offline" gracefully.
"""
import os
import json

try:
    import httpx
    _HTTPX_AVAILABLE = True
except ImportError:
    _HTTPX_AVAILABLE = False


GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.3-70b-versatile"

_OFFLINE_MSG = "⚡ No analysis available offline — set GROQ_API_KEY to enable AI insights."


def _call_grok(prompt: str, max_tokens: int = 400) -> str:
    if not _HTTPX_AVAILABLE:
        return _OFFLINE_MSG
    if not GROQ_API_KEY:
        return _OFFLINE_MSG
    try:
        headers = {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": GROQ_MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a retail analytics expert. "
                        "Provide concise, actionable insights from store data. "
                        "Use bullet points. Be specific. Max 5 bullets."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "max_tokens": max_tokens,
            "temperature": 0.4,
        }
        resp = httpx.post(GROQ_API_URL, headers=headers, json=payload, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"].strip()
    except Exception as e:
        return f"⚡ Analysis unavailable: {e}"


def analyse_metrics(metrics: dict, store_name: str) -> str:
    prompt = f"""
Store: {store_name}
Unique visitors: {metrics['unique_visitors']}
Conversion rate: {metrics['conversion_rate']*100:.1f}%
Abandonment rate: {metrics['abandonment_rate']*100:.1f}%
Queue depth: {metrics['current_queue_depth']}
Zone dwell (seconds): {json.dumps(metrics['avg_dwell_per_zone'])}
Revenue today (INR): {metrics['revenue_inr']:,.0f}

Analyse the store performance. What are the top opportunities and risks?
"""
    return _call_grok(prompt)


def analyse_funnel(funnel: dict, store_name: str) -> str:
    stages_txt = "\n".join(
        f"  {s['label']}: {s['count']} ({s['dropoff_pct']:.1f}% drop-off)"
        for s in funnel["stages"]
    )
    prompt = f"""
Store: {store_name}
Conversion funnel:
{stages_txt}
Re-entries: {funnel['reentry_count']}
Avg session duration: {funnel['avg_session_duration_min']:.1f} min

Where is the biggest drop-off, and what actions would improve the funnel?
"""
    return _call_grok(prompt)


def analyse_heatmap(zones: list, store_name: str) -> str:
    zones_txt = "\n".join(
        f"  {z['zone_id']}: visits={z['visit_frequency']}, dwell={z['avg_dwell_sec']}s, score={z['normalized_score']}"
        for z in zones
    )
    prompt = f"""
Store: {store_name}
Zone heatmap data:
{zones_txt}

Which zones are underperforming? Which are engagement hotspots? What merchandising actions would you suggest?
"""
    return _call_grok(prompt)


def analyse_anomalies(anomalies: list, store_name: str) -> str:
    if not anomalies:
        return "✅ No active anomalies detected for this store."
    anom_txt = "\n".join(
        f"  [{a['severity']}] {a['type']}: {a['description']}"
        for a in anomalies
    )
    prompt = f"""
Store: {store_name}
Active anomalies:
{anom_txt}

Prioritise these anomalies and suggest the most impactful immediate action for each.
"""
    return _call_grok(prompt)


def analyse_cross_store(all_metrics: dict) -> str:
    summary = "\n".join(
        f"  {sid}: visitors={m['unique_visitors']}, conversion={m['conversion_rate']*100:.1f}%, revenue=₹{m['revenue_inr']:,.0f}"
        for sid, m in all_metrics.items()
    )
    prompt = f"""
Cross-store performance today:
{summary}

Rank the stores by performance. Which store should get urgent attention and why?
"""
    return _call_grok(prompt, max_tokens=500)
