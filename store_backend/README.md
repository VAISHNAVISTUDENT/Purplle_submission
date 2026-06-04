# Store Intelligence Backend

REST API for real-time retail analytics built on FastAPI + MongoDB.
Ingests CCTV event streams and exposes metrics, funnel, heatmap, and anomaly endpoints.

---

## Stack

| Layer | Technology |
| API framework | FastAPI |
| Database | MongoDB 7.0 |
| Async driver | Motor |
| Validation | Pydantic v2 |
| Server | Uvicorn |
| Container | Docker + Docker Compose |

---

## Project structure

```
store_backend/
├── app/
│   ├── main.py              ← FastAPI app, startup seeding, index 
│   ├── api/
│   │   └── routes.py        ← All route handlers
│   ├── core/
│   │   └── database.py      ← MongoDB connection
│   ├── models/
│   │   └── event.py         ← Pydantic request/response models
│   └── services/
│       └── analytics.py     ← All aggregation and business logic
├── init_data/
│   └── events.json          ← Dummy data seeded into MongoDB on first 
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

---

## Quick start

### 1. Build and run

```powershell
docker-compose up --build
```

This starts two containers:
- `store_mongo` — MongoDB on port 27017
- `store_api`   — FastAPI on port 8000

On first start the API automatically seeds MongoDB from `init_data/events.json`.
You will see in the logs:

```
MongoDB connected
Indexes created
Seeded 20 events from /app/init_data/events.json
```

### 2. Open the interactive docs

```
http://localhost:8000/docs
```

Swagger UI lists every endpoint with request/response schemas and a "Try it out" button.

### 3. Stop

```powershell
docker-compose down
```

To also wipe the MongoDB volume (start fresh):

```powershell
docker-compose down -v
```

---

## API endpoints

### POST /events/ingest

Ingest a batch of up to 500 events from the CCTV pipelines.

```powershell
curl -X POST http://localhost:8000/events/ingest `
  -H "Content-Type: application/json" `
  -d '{
    "events": [
      {
        "event_id":   "new-uuid-here",
        "store_id":   "STORE_BLR_002",
        "camera_id":  "CAM_ENTRY_01",
        "visitor_id": "VIS_xyz123",
        "event_type": "ENTRY",
        "timestamp":  "2026-03-03T14:22:10Z",
        "zone_id":    null,
        "dwell_ms":   0,
        "is_staff":   false,
        "confidence": 0.91,
        "metadata": {
          "queue_depth": null,
          "sku_zone":    null,
          "session_seq": 1
        }
      }
    ]
  }'
```

Response:
```json
{
  "accepted":  1,
  "rejected":  0,
  "duplicate": 0,
  "errors":    []
}
```

Rules:
- Idempotent by `event_id` — sending the same event twice stores it once
- Partial success — valid events are stored even if others in the batch are malformed
- Staff events (`is_staff: true`) are stored but excluded from all analytics

---

### GET /stores/{store_id}/metrics

Today's real-time metrics. Not cached.

```powershell
curl http://localhost:8000/stores/STORE_BLR_002/metrics
```

Response:
```json
{
  "store_id":         "STORE_BLR_002",
  "unique_visitors":  4,
  "conversion_rate":  75.0,
  "avg_dwell_ms":     67500.0,
  "zone_dwells": [
    { "zone_id": "SKINCARE", "avg_dwell_ms": 30000.0 }
  ],
  "queue_depth_now":  3,
  "abandonment_rate": 25.0
}
```

---

### GET /stores/{store_id}/funnel

Conversion funnel. Session is the unit — re-entries never double-count.

```powershell
curl http://localhost:8000/stores/STORE_BLR_002/funnel
```

Response:
```json
{
  "store_id": "STORE_BLR_002",
  "steps": [
    { "stage": "ENTRY",         "count": 4, "drop_pct": 0.0  },
    { "stage": "ZONE_VISIT",    "count": 3, "drop_pct": 25.0 },
    { "stage": "BILLING_QUEUE", "count": 2, "drop_pct": 33.3 },
    { "stage": "PURCHASE",      "count": 2, "drop_pct": 0.0  }
  ]
}
```

---

### GET /stores/{store_id}/heatmap

Zone visit frequency and avg dwell normalised 0–100.

```powershell
curl http://localhost:8000/stores/STORE_BLR_002/heatmap
```

Response:
```json
{
  "store_id": "STORE_BLR_002",
  "zones": [
    {
      "zone_id":         "SKINCARE",
      "visit_frequency": 2,
      "avg_dwell_ms":    30000.0,
      "score":           100.0,
      "data_confidence": false
    }
  ]
}
```

`data_confidence: false` when fewer than 20 sessions — flag this in your frontend.

---

### GET /stores/{store_id}/anomalies

Active anomalies with severity and suggested action.

```powershell
curl http://localhost:8000/stores/STORE_BLR_002/anomalies
```

Response:
```json
{
  "store_id": "STORE_BLR_002",
  "anomalies": [
    {
      "type":             "QUEUE_SPIKE",
      "severity":         "CRITICAL",
      "description":      "Queue depth 5 is 2.5x the 7-day avg (2.0)",
      "suggested_action": "Open additional billing counter or redirect visitors",
      "value":            5
    },
    {
      "type":             "DEAD_ZONE",
      "severity":         "INFO",
      "description":      "Zone APPAREL has had no visits in the last 30 minutes",
      "suggested_action": "Check camera feed for APPAREL or add floor staff",
      "value":            "APPAREL"
    }
  ]
}
```

Severity levels: `INFO` / `WARN` / `CRITICAL`

---

### GET /health

Service status and staleness per store. Use this for on-call monitoring.

```powershell
curl http://localhost:8000/health
```

Response:
```json
{
  "status": "ok",
  "stores": [
    {
      "store_id":      "STORE_BLR_002",
      "last_event_ts": "2026-03-03T11:06:00Z",
      "stale_feed":    true
    }
  ]
}
```

`stale_feed: true` if last event is older than 10 minutes.
`status: "degraded"` if any store has a stale feed.

---

## Ingesting from your CCTV pipeline

Your CCTV tracker writes to `output/events.json`. Send those events to the API:

```python
import json, requests

with open("output/events.json") as f:
    events = json.load(f)

# Send in batches of 500
batch_size = 500
for i in range(0, len(events), batch_size):
    batch = events[i:i+batch_size]
    r = requests.post(
        "http://localhost:8000/events/ingest",
        json={"events": batch}
    )
    print(r.json())
```

---

## Re-seeding with fresh data

To reset MongoDB and reseed from `init_data/events.json`:

```powershell
docker-compose down -v
docker-compose up
```

To add your own seed data, edit `init_data/events.json` — it is loaded
automatically whenever the `events` collection is empty.

---
