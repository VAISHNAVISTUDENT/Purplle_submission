"""
app/api/routes.py
──────────────────
All FastAPI route handlers for the store intelligence API.
"""

from fastapi import APIRouter, HTTPException
from app.models.event import (
    IngestRequest, IngestResult,
    MetricsResponse, FunnelResponse,
    HeatmapResponse, AnomaliesResponse,
    HealthResponse,
)
from app.services.analytics import (
    ingest_events, get_metrics, get_funnel,
    get_heatmap, get_anomalies, get_health,
)

router = APIRouter()


# ── POST /events/ingest ───────────────────────────────────────────────────────

@router.post("/events/ingest", response_model=IngestResult, status_code=200)
async def ingest(body: IngestRequest):
    """
    Accept a batch of up to 500 events.
    Idempotent by event_id — duplicate events are counted but not stored twice.
    Partial success: malformed events are rejected, valid ones are stored.
    """
    if len(body.events) > 500:
        raise HTTPException(status_code=400,
                            detail="Batch size exceeds 500 events")

    raw = [e.model_dump() for e in body.events]
    result = await ingest_events(raw)
    return result


# ── GET /stores/{store_id}/metrics ────────────────────────────────────────────

@router.get("/stores/{store_id}/metrics", response_model=MetricsResponse)
async def metrics(store_id: str):
    """
    Today's metrics for a store (real-time, not cached):
    unique visitors, conversion rate, avg dwell per zone,
    current queue depth, abandonment rate.
    Staff (is_staff=true) are excluded from all counts.
    """
    data = await get_metrics(store_id)
    if data["unique_visitors"] == 0:
        # Return zero-state rather than 404 — zero-purchase stores are valid
        pass
    return data


# ── GET /stores/{store_id}/funnel ─────────────────────────────────────────────

@router.get("/stores/{store_id}/funnel", response_model=FunnelResponse)
async def funnel(store_id: str):
    """
    Conversion funnel: Entry → Zone Visit → Billing Queue → Purchase.
    Session is the unit — re-entries do not double-count a visitor.
    """
    data = await get_funnel(store_id)
    return data


# ── GET /stores/{store_id}/heatmap ────────────────────────────────────────────

@router.get("/stores/{store_id}/heatmap", response_model=HeatmapResponse)
async def heatmap(store_id: str):
    """
    Zone visit frequency + avg dwell, normalised 0–100 for grid heatmap.
    data_confidence=false when fewer than 20 sessions in the window.
    """
    data = await get_heatmap(store_id)
    return data


# ── GET /stores/{store_id}/anomalies ──────────────────────────────────────────

@router.get("/stores/{store_id}/anomalies", response_model=AnomaliesResponse)
async def anomalies(store_id: str):
    """
    Active anomalies: queue spike, conversion drop vs 7-day avg,
    dead zone (no visits in 30 min).
    Severity: INFO / WARN / CRITICAL.
    Each anomaly includes a suggested_action string.
    """
    data = await get_anomalies(store_id)
    return data


# ── GET /health ───────────────────────────────────────────────────────────────

@router.get("/health", response_model=HealthResponse)
async def health():
    """
    Service status + last event timestamp per store.
    STALE_FEED = true if last event is older than 10 minutes.
    """
    data = await get_health()
    return data
