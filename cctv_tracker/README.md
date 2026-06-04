# CCTV Multi-Pipeline Tracker

Three specialised video analytics pipelines sharing a common core:

| Pipeline | Video type | Events emitted |
|---|---|---|
| `entry_exit` | Store entrance camera | `entry`, `exit` |
| `floor_area` | Floor / aisle camera | `entry`, `exit`, `zone_entry`, `zone_exit`, `dwell` |
| `billing_queue` | Billing counter camera | `queue_entry`, `queue_exit` |

All events append to a **single `output/events.json`** file.  
CCTV timestamp is read from the top-right corner of every frame via OCR.

---

## Quick Start

```bash
# 1. Install Python deps + Tesseract
pip install -r requirements.txt
sudo apt-get install -y tesseract-ocr   # Linux
# brew install tesseract                 # macOS

# 2. Calibrate (interactive – opens video window)
python calibration/calibrate.py --video footage/entry.mp4 --mode both
# → saves calibration/config.json

# 3. Run a pipeline
python run.py entry_exit   --video footage/entry.mp4
python run.py floor_area   --video footage/floor.mp4
python run.py billing_queue --video footage/billing.mp4

# 4. Or run all three at once
python run.py all \
    --entry-video   footage/entry.mp4 \
    --floor-video   footage/floor.mp4 \
    --billing-video footage/billing.mp4
```

---

## Docker

```bash
# Build
docker build -t cctv-tracker .

# Run pipeline (mount local footage + output dirs)
docker run --rm \
    -v $(pwd)/footage:/app/footage \
    -v $(pwd)/output:/app/output \
    -v $(pwd)/calibration:/app/calibration \
    cctv-tracker entry_exit --video footage/entry.mp4

# All pipelines
docker run --rm \
    -v $(pwd)/footage:/app/footage \
    -v $(pwd)/output:/app/output \
    -v $(pwd)/calibration:/app/calibration \
    cctv-tracker all \
    --entry-video footage/entry.mp4 \
    --floor-video footage/floor.mp4 \
    --billing-video footage/billing.mp4
```

---

## Calibration

Run `calibration/calibrate.py` against the first frame of your video.

### Gate line (entry/exit boundary)

Click two points to draw the line.  
Direction: **below the line = outside, above = inside**.

### Zone boxes (floor area / billing queue)

Click and drag rectangles. Press **`n`** to name each zone, **`q`** to finish.  
For billing queues, each zone is one checkout lane.

Config is saved to `calibration/config.json`.

---

## Event Schema

All events are appended as a flat JSON array in `output/events.json`.

### Entry / Exit (`entry_exit` pipeline)

```json
{
  "event_id":      "uuid",
  "pipeline":      "entry_exit",
  "visitor_id":    "uuid",
  "state":         "entry | exit",
  "confidence":    0.87,
  "cctv_datetime": "23/11/2024 14:35:07",
  "frame":         412,
  "timestamp_s":   13.733
}
```

### Floor Area (`floor_area` pipeline)

```json
{
  "event_id":      "uuid",
  "pipeline":      "floor_area",
  "visitor_id":    "uuid",
  "state":         "entry | exit | zone_entry | zone_exit | dwell",
  "zone_name":     "Electronics",
  "dwell_seconds": 45.3,
  "confidence":    0.79,
  "cctv_datetime": "23/11/2024 14:36:01",
  "frame":         780,
  "timestamp_s":   26.0
}
```

### Billing Queue (`billing_queue` pipeline)

```json
{
  "event_id":      "uuid",
  "pipeline":      "billing_queue",
  "visitor_id":    "uuid",
  "state":         "queue_entry | queue_exit",
  "zone_name":     "Counter_1",
  "queue_count":   3,
  "wait_seconds":  124.5,
  "confidence":    0.92,
  "cctv_datetime": "23/11/2024 14:37:18",
  "frame":         1540,
  "timestamp_s":   51.33
}
```

**`cctv_datetime` is `null`** when OCR fails or the corner is blurred — that event is still stored but with `null` timestamp. Events where OCR is completely unreadable for many consecutive frames will note `null`.

---

## Confidence Score

Each event gets a composite confidence `[0.0, 1.0]`:

```
confidence = det_conf × 0.50   (YOLO detection score)
           + age_score × 0.35  (track stability: saturates at 30 frames)
           + clarity   × 0.15  (crossing quality, always 1.0 for zones)
```

Higher = more reliable event.

---

## Re-entry / Identity Persistence

ByteTrack `track_id` resets when a person leaves frame.  
The system uses **proximity-based visitor memory** to re-associate:

- On track disappearance → `(visitor_id, last_centroid)` parked in memory
- On new track appearing within `120px` of a memory entry → same `visitor_id` reused
- Re-entry events always use `state: "entry"` (or `queue_entry`) with the **same** `visitor_id`
- Memory expires after ~80 seconds of absence

---

## Project Structure

```
cctv_tracker/
├── run.py                        ← unified CLI entry point
├── requirements.txt
├── Dockerfile
├── calibration/
│   ├── calibrate.py              ← interactive calibration tool
│   └── config.json               ← calibration output (edit or auto-generate)
├── core/
│   ├── geometry.py               ← shared geometry & drawing helpers
│   ├── base_tracker.py           ← ByteTrack wrapper + visitor identity
│   └── timestamp_ocr.py          ← Tesseract-based CCTV timestamp reader
├── pipelines/
│   ├── entry_exit.py             ← Pipeline 1
│   ├── floor_area.py             ← Pipeline 2
│   └── billing_queue.py          ← Pipeline 3
└── output/
    └── events.json               ← flat JSON array, appended by all pipelines
```

---

## Tuning Parameters

| Parameter | Location | Default | Notes |
|---|---|---|---|
| `CONF_THRESHOLD` | `core/base_tracker.py` | 0.35 | Lower for more detections |
| `IOU_THRESHOLD` | `core/base_tracker.py` | 0.45 | Lower for dense crowds |
| `REENTRY_PROXIMITY` | `core/base_tracker.py` | 120 px | Raise for wide entrances |
| `VISITOR_MEMORY_TTL` | `core/base_tracker.py` | 600 frames | ~20 s memory window |
| `DWELL_SECONDS` | `pipelines/floor_area.py` | 30 s | Trigger time for dwell event |
| `DEBOUNCE_FRAMES` | `pipelines/billing_queue.py` | 12 frames | Suppress glitch exits |
| OCR ROI | `core/timestamp_ocr.py` | top-right 45%→100% wide, 0→7% tall | Adjust to your camera overlay |
