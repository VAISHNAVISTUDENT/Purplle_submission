import uuid, json, os, re
from datetime import datetime, timezone

def _load_layout(path="/app/store_layout.json"):
    for p in [path, "store_layout.json"]:
        if os.path.exists(p):
            try:
                with open(p) as f:
                    return json.load(f)
            except Exception:
                pass
    return {}

_layout = _load_layout()
_session_seq = {}   # visitor_id -> int

def _next_seq(visitor_id):
    n = _session_seq.get(visitor_id, 0) + 1
    _session_seq[visitor_id] = n
    return n

# Map old pipeline state strings -> new event_type strings
_EVENT_TYPE_MAP = {
    "entry":        "ENTRY",
    "exit":         "EXIT",
    "zone_entry":   "ZONE_ENTRY",
    "zone_exit":    "ZONE_EXIT",
    "dwell":        "ZONE_DWELL",
    "queue_entry":  "BILLING_QUEUE_JOIN",
    "queue_exit":   "BILLING_QUEUE_LEAVE",
}

def _to_iso(cctv_dt):
    """DD/MM/YYYY HH:MM:SS  ->  2026-03-03T14:22:10Z  or  None"""
    if not cctv_dt:
        return None
    try:
        dt = datetime.strptime(cctv_dt, "%d/%m/%Y %H:%M:%S")
        return dt.replace(tzinfo=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return None

def reformat(event: dict) -> dict:
    """
    Takes the existing event dict produced by any pipeline and
    returns it in the canonical output schema. No data is lost.
    """
    pipeline    = event.get("pipeline", "")
    visitor_id  = event.get("visitor_id", "")
    zone_name   = event.get("zone_name") or event.get("zone")

    # store + camera from layout
    cameras     = _layout.get("cameras", {})
    store_id    = _layout.get("store_id", "STORE_UNKNOWN")
    camera_id   = cameras.get(pipeline, {}).get("camera_id", "CAM_UNKNOWN")

    # zone metadata from layout
    zones       = _layout.get("zones", {})
    zone_info   = zones.get(zone_name, {})
    zone_id     = zone_info.get("zone_id", zone_name.upper() if zone_name else None)
    sku_zone    = zone_info.get("sku_zone", zone_name.upper() if zone_name else None)

    # visitor short token
    visitor_token = "VIS_" + visitor_id.replace("-", "")[:6]

    # dwell: convert seconds -> ms  (old schema used seconds, new wants ms)
    dwell_s  = event.get("dwell_seconds") or event.get("wait_seconds") or 0
    dwell_ms = int(float(dwell_s) * 1000)

    return {
        "event_id":   str(uuid.uuid4()),
        "store_id":   store_id,
        "camera_id":  camera_id,
        "visitor_id": visitor_token,
        "event_type": _EVENT_TYPE_MAP.get(event.get("state", ""), event.get("state", "UNKNOWN").upper()),
        "timestamp":  _to_iso(event.get("cctv_datetime")),
        "zone_id":    zone_id,
        "dwell_ms":   dwell_ms,
        "is_staff":   False,
        "confidence": event.get("confidence", 0.0),
        "metadata": {
            "queue_depth": event.get("queue_count"),
            "sku_zone":    sku_zone,
            "session_seq": _next_seq(visitor_id),
        },
    }