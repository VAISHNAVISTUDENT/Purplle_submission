"""
core/base_tracker.py
────────────────────
Shared ByteTrack wrapper + visitor identity bookkeeping.
All three pipeline-specific trackers inherit from BaseTracker.

Visitor identity works as follows:
  1. ByteTrack gives each detection a track_id (can reset when person
     leaves frame).
  2. We map track_id → visitor_id (UUID).  When a track disappears
     we park its visitor_id + last centroid into visitor_memory.
  3. When a new track appears within REENTRY_PROXIMITY_PX of a memory
     entry we re-use the same visitor_id → same person re-entered.
"""

import uuid
import json
import os
import time
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any

import cv2
import numpy as np
from ultralytics import YOLO

from core.geometry import euclidean, centroid, draw_hud


# ── Config defaults (pipelines can override) ───────────────────────────────────
MODEL_WEIGHTS       = "yolov8n.pt"
CONF_THRESHOLD      = 0.35
IOU_THRESHOLD       = 0.45
REENTRY_PROXIMITY   = 120          # pixels
VISITOR_MEMORY_TTL  = 600          # frames (~20 s at 30 fps)


# ── Shared data structures ────────────────────────────────────────────────────

@dataclass
class TrackState:
    track_id:        int
    visitor_id:      str
    last_centroid:   tuple
    last_seen_frame: int
    conf:            float = 1.0
    # pipeline-specific fields added by subclasses via extra dict
    extra:           Dict[str, Any] = field(default_factory=dict)


@dataclass
class VisitorMemory:
    visitor_id:      str
    last_centroid:   tuple
    last_seen_frame: int
    extra:           Dict[str, Any] = field(default_factory=dict)


# ── JSON persistence helpers ───────────────────────────────────────────────────

def load_events_json(path: str) -> List[dict]:
    """Load existing events list from JSON file (creates empty file if missing)."""
    if not os.path.exists(path):
        with open(path, "w") as f:
            json.dump([], f)
        return []
    with open(path) as f:
        try:
            data = json.load(f)
            return data if isinstance(data, list) else []
        except json.JSONDecodeError:
            return []


# def append_events_json(path: str, new_events: List[dict]):
#     """Append new events into the events JSON file (list-based flat file)."""
#     existing = load_events_json(path)
#     existing.extend(new_events)
#     with open(path, "w") as f:
#         json.dump(existing, f, indent=2)
def append_events_json(path: str, new_events: List[dict]):
    if not new_events:
        return
    try:
        from core.event_schema import reformat
        new_events = [reformat(e) for e in new_events]
    except Exception as ex:
        print(f"  ⚠  schema reformat skipped: {ex}")
    existing = load_events_json(path)
    existing.extend(new_events)

# ── Base tracker ──────────────────────────────────────────────────────────────

class BaseTracker:
    """
    Wraps YOLO + ByteTrack.  Subclasses implement process_detections()
    which receives boxes/track_ids and returns annotated frame.
    """

    def __init__(self, video_path: str, output_video: str,
                 output_json: str, pipeline_name: str):
        self.video_path    = video_path
        self.output_video  = output_video
        self.output_json   = output_json
        self.pipeline_name = pipeline_name

        self.model = YOLO(MODEL_WEIGHTS)

        self.active_tracks:  Dict[int, TrackState]   = {}
        self.visitor_memory: Dict[str, VisitorMemory] = {}

        self.events:    List[dict] = []
        self.frame_num: int        = 0
        self.fps:       float      = 30.0

    # ── visitor identity ──────────────────────────────────────────────────────

    def _new_visitor_id(self) -> str:
        return str(uuid.uuid4())

    def _find_returning_visitor(self, cx: int, cy: int) -> Optional[str]:
        best_vid  = None
        best_dist = REENTRY_PROXIMITY
        for vid, mem in self.visitor_memory.items():
            d = euclidean((cx, cy), mem.last_centroid)
            if d < best_dist:
                best_dist = d
                best_vid  = vid
        return best_vid

    def _prune_memory(self):
        cutoff = self.frame_num - VISITOR_MEMORY_TTL * 4
        stale  = [v for v, m in self.visitor_memory.items()
                  if m.last_seen_frame < cutoff]
        for v in stale:
            del self.visitor_memory[v]

    def _retire_track(self, track: TrackState):
        """Move a gone track into visitor_memory. Subclasses may override."""
        self.visitor_memory[track.visitor_id] = VisitorMemory(
            visitor_id      = track.visitor_id,
            last_centroid   = track.last_centroid,
            last_seen_frame = track.last_seen_frame,
            extra           = track.extra.copy(),
        )

    # ── confidence score ──────────────────────────────────────────────────────

    @staticmethod
    def compute_event_confidence(det_conf: float,
                                 track_age_frames: int,
                                 crossing_clarity: float = 1.0) -> float:
        """
        Composite confidence for an event:
          det_conf          – YOLO detection confidence (0-1)
          track_age_frames  – how many frames the track has been alive
                              (older = more stable = higher conf)
          crossing_clarity  – 1.0 for clean crossing, < 1 if ambiguous
        Returns value in [0.0, 1.0] rounded to 3 dp.
        """
        age_score   = min(track_age_frames / 30.0, 1.0)  # saturates at 30 frames
        raw         = det_conf * 0.5 + age_score * 0.35 + crossing_clarity * 0.15
        return round(min(max(raw, 0.0), 1.0), 3)

    # ── YOLO inference ────────────────────────────────────────────────────────

    def _run_detector(self, frame: np.ndarray):
        results = self.model.track(
            frame,
            persist     = True,
            classes     = [0],           # person only
            conf        = CONF_THRESHOLD,
            iou         = IOU_THRESHOLD,
            tracker     = "bytetrack.yaml",
            verbose     = False,
        )
        r = results[0]
        if r.boxes is None or r.boxes.id is None:
            return np.array([]), np.array([]), np.array([])
        boxes     = r.boxes.xyxy.cpu().numpy()
        track_ids = r.boxes.id.cpu().numpy().astype(int)
        confs     = r.boxes.conf.cpu().numpy()
        return boxes, track_ids, confs

    # ── main loop ─────────────────────────────────────────────────────────────

    def run(self):
        cap = cv2.VideoCapture(self.video_path)
        if not cap.isOpened():
            raise FileNotFoundError(f"Cannot open: {self.video_path}")

        w     = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h     = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.fps   = cap.get(cv2.CAP_PROP_FPS) or 30.0
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        out    = cv2.VideoWriter(self.output_video, fourcc, self.fps, (w, h))

        print(f"\n[{self.pipeline_name}] {self.video_path} "
              f"({w}x{h} @ {self.fps:.1f}fps, {total} frames)")

        t0 = time.time()
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            annotated = self.process_frame(frame)
            out.write(annotated)

            if self.frame_num % 150 == 0:
                pct = self.frame_num / max(total, 1) * 100
                print(f"  … {self.frame_num}/{total} ({pct:.1f}%)"
                      f"  {time.time()-t0:.1f}s  events={len(self.events)}")

        cap.release()
        out.release()

        elapsed = time.time() - t0
        print(f"\n✅  [{self.pipeline_name}] done — "
              f"{self.frame_num} frames in {elapsed:.1f}s")
        print(f"   output video → {self.output_video}")

        # Append events to shared JSON
        append_events_json(self.output_json, self.events)
        print(f"   appended {len(self.events)} events → {self.output_json}")

    # ── subclass contract ─────────────────────────────────────────────────────

    def process_frame(self, frame: np.ndarray) -> np.ndarray:
        """Must be implemented by each pipeline. Returns annotated frame."""
        raise NotImplementedError
