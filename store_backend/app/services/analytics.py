"""
app/services/analytics.py
──────────────────────────
All aggregation logic. Pure async functions that talk to MongoDB
and return dicts ready for the response models.
"""

from datetime import datetime, timezone, timedelta
from typing import Optional
from app.core.database import get_events_col


# ── helpers ───────────────────────────────────────────────────────────────────

def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _today_range():
    """Start and end of today UTC as ISO strings."""
    now   = _now_utc()
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    return start.isoformat().replace("+00:00", "Z"), now.isoformat().replace("+00:00", "Z")


def _base_filter(store_id: str, start: Optional[str] = None, end: Optional[str] = None):
    f: dict = {"store_id": store_id, "is_staff": False}
    if start or end:
        f["timestamp"] = {}
        if start:
            f["timestamp"]["$gte"] = start
        if end:
            f["timestamp"]["$lte"] = end
    return f


# ── POST /events/ingest ───────────────────────────────────────────────────────

async def ingest_events(events: list) -> dict:
    col = get_events_col()
    accepted = rejected = duplicate = 0
    errors = []

    for ev in events:
        # Basic validation
        if not ev.get("event_id") or not ev.get("store_id") or not ev.get("visitor_id"):
            rejected += 1
            errors.append({"event_id": ev.get("event_id"), "reason": "missing required fields"})
            continue

        if not ev.get("timestamp"):
            rejected += 1
            errors.append({"event_id": ev.get("event_id"), "reason": "missing timestamp"})
            continue

        # Idempotency check — skip if event_id already exists
        existing = await col.find_one({"event_id": ev["event_id"]})
        if existing:
            duplicate += 1
            continue

        # Store with _id = event_id for fast dedup
        doc = {**ev, "_id": ev["event_id"]}
        try:
            await col.insert_one(doc)
            accepted += 1
        except Exception as e:
            rejected += 1
            errors.append({"event_id": ev.get("event_id"), "reason": str(e)})

    return {"accepted": accepted, "rejected": rejected,
            "duplicate": duplicate, "errors": errors}


# ── GET /stores/{id}/metrics ──────────────────────────────────────────────────

async def get_metrics(store_id: str) -> dict:
    col            = get_events_col()
    start, end     = _today_range()
    base           = _base_filter(store_id, start, end)

    # Unique visitors today (by ENTRY events)
    entry_visitors = await col.distinct(
        "visitor_id", {**base, "event_type": "ENTRY"})
    unique_visitors = len(entry_visitors)

    # Visitors who reached billing queue
    billing_visitors = await col.distinct(
        "visitor_id", {**base, "event_type": "BILLING_QUEUE_JOIN"})
    conversion_rate = (
        round(len(billing_visitors) / unique_visitors * 100, 2)
        if unique_visitors else 0.0
    )

    # Abandonment — entered but never reached billing
    entered_set  = set(entry_visitors)
    billing_set  = set(billing_visitors)
    abandoned    = entered_set - billing_set
    abandonment_rate = (
        round(len(abandoned) / unique_visitors * 100, 2)
        if unique_visitors else 0.0
    )

    # Avg dwell across all ZONE_DWELL events
    dwell_pipeline = [
        {"$match": {**base, "event_type": "ZONE_DWELL"}},
        {"$group": {"_id": None, "avg": {"$avg": "$dwell_ms"}}}
    ]
    dwell_result = await col.aggregate(dwell_pipeline).to_list(1)
    avg_dwell_ms = round(dwell_result[0]["avg"], 2) if dwell_result else 0.0

    # Per-zone avg dwell
    zone_pipeline = [
        {"$match": {**base, "event_type": "ZONE_DWELL", "zone_id": {"$ne": None}}},
        {"$group": {"_id": "$zone_id", "avg": {"$avg": "$dwell_ms"}}}
    ]
    zone_results = await col.aggregate(zone_pipeline).to_list(100)
    zone_dwells  = [{"zone_id": r["_id"], "avg_dwell_ms": round(r["avg"], 2)}
                    for r in zone_results]

    # Current queue depth — latest BILLING_QUEUE_JOIN metadata
    latest_queue = await col.find_one(
        {**base, "event_type": "BILLING_QUEUE_JOIN"},
        sort=[("timestamp", -1)]
    )
    queue_depth_now = (
        latest_queue["metadata"].get("queue_depth")
        if latest_queue else None
    )

    return {
        "store_id":         store_id,
        "unique_visitors":  unique_visitors,
        "conversion_rate":  conversion_rate,
        "avg_dwell_ms":     avg_dwell_ms,
        "zone_dwells":      zone_dwells,
        "queue_depth_now":  queue_depth_now,
        "abandonment_rate": abandonment_rate,
    }


# ── GET /stores/{id}/funnel ───────────────────────────────────────────────────

async def get_funnel(store_id: str) -> dict:
    col        = get_events_col()
    start, end = _today_range()
    base       = _base_filter(store_id, start, end)

    # One session = one visitor_id. Count unique visitors per stage.
    # Re-entries must NOT double-count — use distinct visitor_id per stage.

    entry_visitors   = set(await col.distinct("visitor_id", {**base, "event_type": "ENTRY"}))
    zone_visitors    = set(await col.distinct("visitor_id", {**base, "event_type": {"$in": ["ZONE_ENTRY", "ZONE_DWELL"]}}))
    billing_visitors = set(await col.distinct("visitor_id", {**base, "event_type": "BILLING_QUEUE_JOIN"}))
    # "Purchase" approximated by BILLING_QUEUE_LEAVE (they completed the queue)
    purchase_visitors = set(await col.distinct("visitor_id", {**base, "event_type": "BILLING_QUEUE_LEAVE"}))

    def drop(prev: int, curr: int) -> float:
        return round((prev - curr) / prev * 100, 2) if prev else 0.0

    n_entry    = len(entry_visitors)
    n_zone     = len(zone_visitors & entry_visitors)   # must have entered first
    n_billing  = len(billing_visitors & entry_visitors)
    n_purchase = len(purchase_visitors & entry_visitors)

    steps = [
        {"stage": "ENTRY",        "count": n_entry,    "drop_pct": 0.0},
        {"stage": "ZONE_VISIT",   "count": n_zone,     "drop_pct": drop(n_entry,   n_zone)},
        {"stage": "BILLING_QUEUE","count": n_billing,  "drop_pct": drop(n_zone,    n_billing)},
        {"stage": "PURCHASE",     "count": n_purchase, "drop_pct": drop(n_billing, n_purchase)},
    ]

    return {"store_id": store_id, "steps": steps}


# ── GET /stores/{id}/heatmap ──────────────────────────────────────────────────

async def get_heatmap(store_id: str) -> dict:
    col        = get_events_col()
    start, end = _today_range()
    base       = _base_filter(store_id, start, end)

    pipeline = [
        {"$match": {**base, "zone_id": {"$ne": None},
                    "event_type": {"$in": ["ZONE_ENTRY", "ZONE_DWELL", "ZONE_EXIT"]}}},
        {"$group": {
            "_id":          "$zone_id",
            "visit_freq":   {"$sum": {"$cond": [{"$eq": ["$event_type", "ZONE_ENTRY"]}, 1, 0]}},
            "avg_dwell":    {"$avg": {"$cond": [{"$eq": ["$event_type", "ZONE_DWELL"]}, "$dwell_ms", None]}},
            "session_count":{"$addToSet": "$visitor_id"},
        }}
    ]
    results = await col.aggregate(pipeline).to_list(100)

    if not results:
        return {"store_id": store_id, "zones": []}

    # Normalise visit_freq to 0–100
    max_freq = max(r["visit_freq"] for r in results) or 1

    zones = []
    for r in results:
        n_sessions       = len(r["session_count"])
        data_confidence  = n_sessions >= 20
        score            = round(r["visit_freq"] / max_freq * 100, 2)
        zones.append({
            "zone_id":         r["_id"],
            "visit_frequency": r["visit_freq"],
            "avg_dwell_ms":    round(r["avg_dwell"] or 0, 2),
            "score":           score,
            "data_confidence": data_confidence,
        })

    zones.sort(key=lambda z: z["score"], reverse=True)
    return {"store_id": store_id, "zones": zones}


# ── GET /stores/{id}/anomalies ────────────────────────────────────────────────

async def get_anomalies(store_id: str) -> dict:
    col        = get_events_col()
    start, end = _today_range()
    base       = _base_filter(store_id, start, end)
    anomalies  = []

    # ── 1. Queue spike — latest queue depth vs 7-day average ─────────────────
    latest_queue_doc = await col.find_one(
        {**base, "event_type": "BILLING_QUEUE_JOIN"},
        sort=[("timestamp", -1)]
    )
    current_depth = (
        latest_queue_doc["metadata"].get("queue_depth", 0)
        if latest_queue_doc else 0
    )

    seven_days_ago = (_now_utc() - timedelta(days=7)).isoformat().replace("+00:00", "Z")
    avg_pipeline = [
        {"$match": {"store_id": store_id, "is_staff": False,
                    "event_type": "BILLING_QUEUE_JOIN",
                    "timestamp": {"$gte": seven_days_ago}}},
        {"$group": {"_id": None, "avg_depth": {"$avg": "$metadata.queue_depth"}}}
    ]
    avg_result  = await col.aggregate(avg_pipeline).to_list(1)
    avg_depth_7d = avg_result[0]["avg_depth"] if avg_result else 0

    if avg_depth_7d and current_depth > avg_depth_7d * 1.5:
        severity = "CRITICAL" if current_depth > avg_depth_7d * 2 else "WARN"
        anomalies.append({
            "type":             "QUEUE_SPIKE",
            "severity":         severity,
            "description":      f"Queue depth {current_depth} is {round(current_depth/avg_depth_7d,1)}x the 7-day avg ({round(avg_depth_7d,1)})",
            "suggested_action": "Open additional billing counter or redirect visitors",
            "value":            current_depth,
        })

    # ── 2. Conversion drop vs 7-day avg ──────────────────────────────────────
    entry_today   = len(await col.distinct("visitor_id", {**base, "event_type": "ENTRY"}))
    billing_today = len(await col.distinct("visitor_id", {**base, "event_type": "BILLING_QUEUE_JOIN"}))
    conv_today    = (billing_today / entry_today * 100) if entry_today else 0

    # 7-day conversion (approximation — use all events in window)
    entry_7d   = len(await col.distinct("visitor_id", {
        "store_id": store_id, "is_staff": False, "event_type": "ENTRY",
        "timestamp": {"$gte": seven_days_ago}}))
    billing_7d = len(await col.distinct("visitor_id", {
        "store_id": store_id, "is_staff": False, "event_type": "BILLING_QUEUE_JOIN",
        "timestamp": {"$gte": seven_days_ago}}))
    conv_7d = (billing_7d / entry_7d * 100) if entry_7d else 0

    if conv_7d and conv_today < conv_7d * 0.7:
        anomalies.append({
            "type":             "CONVERSION_DROP",
            "severity":         "WARN",
            "description":      f"Today's conversion {round(conv_today,1)}% vs 7-day avg {round(conv_7d,1)}%",
            "suggested_action": "Check floor staff coverage and zone signage",
            "value":            round(conv_today, 2),
        })

    # ── 3. Dead zones — no visits in last 30 min ──────────────────────────────
    thirty_min_ago = (_now_utc() - timedelta(minutes=30)).isoformat().replace("+00:00", "Z")
    all_zones      = await col.distinct("zone_id", {**base, "zone_id": {"$ne": None}})
    active_zones   = await col.distinct("zone_id", {
        **base, "zone_id": {"$ne": None},
        "timestamp": {"$gte": thirty_min_ago}
    })
    dead_zones     = set(all_zones) - set(active_zones)

    for zone in dead_zones:
        anomalies.append({
            "type":             "DEAD_ZONE",
            "severity":         "INFO",
            "description":      f"Zone {zone} has had no visits in the last 30 minutes",
            "suggested_action": f"Check camera feed for {zone} or add floor staff",
            "value":            zone,
        })

    return {"store_id": store_id, "anomalies": anomalies}


# ── GET /health ───────────────────────────────────────────────────────────────

async def get_health() -> dict:
    col        = get_events_col()
    store_ids  = await col.distinct("store_id")
    ten_min_ago = (_now_utc() - timedelta(minutes=10)).isoformat().replace("+00:00", "Z")

    stores = []
    for sid in store_ids:
        latest = await col.find_one(
            {"store_id": sid},
            sort=[("timestamp", -1)],
            projection={"timestamp": 1}
        )
        last_ts   = latest["timestamp"] if latest else None
        stale     = (last_ts < ten_min_ago) if last_ts else True
        stores.append({
            "store_id":      sid,
            "last_event_ts": last_ts,
            "stale_feed":    stale,
        })

    overall = "ok" if all(not s["stale_feed"] for s in stores) else "degraded"
    return {"status": overall, "stores": stores}
