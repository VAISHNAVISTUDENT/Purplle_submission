"""
app/models/event.py
────────────────────
Pydantic models for request validation and response serialisation.
"""

from __future__ import annotations
from typing import Optional, List, Any
from pydantic import BaseModel, Field
import uuid


# ── Inbound event (POST /events/ingest) ──────────────────────────────────────

class EventMetadata(BaseModel):
    queue_depth: Optional[int]   = None
    sku_zone:    Optional[str]   = None
    session_seq: int             = 0


class Event(BaseModel):
    event_id:   str              = Field(default_factory=lambda: str(uuid.uuid4()))
    store_id:   str
    camera_id:  str
    visitor_id: str
    event_type: str
    timestamp:  str              # ISO-8601 UTC
    zone_id:    Optional[str]    = None
    dwell_ms:   int              = 0
    is_staff:   bool             = False
    confidence: float
    metadata:   EventMetadata    = Field(default_factory=EventMetadata)


class IngestRequest(BaseModel):
    events: List[Event]


# ── Ingest response ───────────────────────────────────────────────────────────

class IngestResult(BaseModel):
    accepted:  int
    rejected:  int
    duplicate: int
    errors:    List[dict] = []


# ── Metrics response (GET /stores/{id}/metrics) ───────────────────────────────

class ZoneDwell(BaseModel):
    zone_id:       str
    avg_dwell_ms:  float


class MetricsResponse(BaseModel):
    store_id:          str
    unique_visitors:   int
    conversion_rate:   float          # % who reached billing queue
    avg_dwell_ms:      float          # across all zones
    zone_dwells:       List[ZoneDwell]
    queue_depth_now:   Optional[int]
    abandonment_rate:  float          # % who entered but never hit billing


# ── Funnel response (GET /stores/{id}/funnel) ─────────────────────────────────

class FunnelStep(BaseModel):
    stage:      str
    count:      int
    drop_pct:   float


class FunnelResponse(BaseModel):
    store_id: str
    steps:    List[FunnelStep]


# ── Heatmap response (GET /stores/{id}/heatmap) ──────────────────────────────

class HeatmapZone(BaseModel):
    zone_id:         str
    visit_frequency: int
    avg_dwell_ms:    float
    score:           float            # normalised 0–100
    data_confidence: bool             # False if < 20 sessions


class HeatmapResponse(BaseModel):
    store_id: str
    zones:    List[HeatmapZone]


# ── Anomalies response (GET /stores/{id}/anomalies) ──────────────────────────

class Anomaly(BaseModel):
    type:             str             # QUEUE_SPIKE | CONVERSION_DROP | DEAD_ZONE
    severity:         str             # INFO | WARN | CRITICAL
    description:      str
    suggested_action: str
    value:            Any             = None


class AnomaliesResponse(BaseModel):
    store_id:  str
    anomalies: List[Anomaly]


# ── Health response (GET /health) ────────────────────────────────────────────

class StoreHealth(BaseModel):
    store_id:         str
    last_event_ts:    Optional[str]
    stale_feed:       bool            # True if last event > 10 min ago


class HealthResponse(BaseModel):
    status: str
    stores: List[StoreHealth]
