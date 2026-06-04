"""
pipelines/billing_queue.py
───────────────────────────
Pipeline 3 — Billing Queue Tracker

Monitors one or more billing queue zones (axis-aligned boxes).
For each zone it tracks:
  • How many unique visitors are currently in the queue.
  • Entry to queue   → state: "queue_entry"
  • Exit from queue  → state: "queue_exit"
  • Person rejoining same queue → same visitor_id, state: "queue_entry" again

De-duplication rules:
  1. A visitor_id can only count once per zone at a time
     (tracked via `zone_members` set per zone).
  2. A visitor leaving and re-entering is a new queue_entry event but
     uses the SAME visitor_id (re-association via proximity memory).
  3. Confidence is penalised if the person oscillates (enters/exits rapidly).

Count displayed:
  Current occupancy per zone (unique active visitor_ids in that zone).

Output event schema:
{
  "event_id":      "<uuid>",
  "pipeline":      "billing_queue",
  "visitor_id":    "<uuid>",
  "state":         "queue_entry" | "queue_exit",
  "zone_name":     "<str>",
  "queue_count":   <int>,      ← occupancy at moment of event
  "wait_seconds":  <float> | null,   ← for queue_exit: time spent in queue
  "confidence":    0.0–1.0,
  "cctv_datetime": "DD/MM/YYYY HH:MM:SS" | null,
  "frame":         <int>,
  "timestamp_s":   <float>
}
"""

import cv2
import uuid
import numpy as np
from typing import List, Dict, Optional, Tuple, Set

from core.base_tracker  import BaseTracker, TrackState, VisitorMemory
from core.geometry      import (centroid, point_in_box,
                                 draw_zone_box, draw_person,
                                 draw_hud, COLORS)
from core.timestamp_ocr import TimestampReader


# Rapid toggle guard: if a person exits and re-enters within this many frames
# it's likely a detection glitch → suppress and keep them as "still inside"
DEBOUNCE_FRAMES = 12

ZONE_PALETTE = [
    (0, 180, 255), (0, 255, 160), (255, 120, 0),
    (180, 0, 240), (0, 200, 80),  (240, 50, 50),
]


class ZoneState:
    """Runtime state for a single billing zone."""
    def __init__(self, name: str, box: Tuple):
        self.name    = name
        self.box     = box
        # visitor_id → frame they entered the queue
        self.members: Dict[str, int] = {}

    def count(self) -> int:
        return len(self.members)

    def add(self, vid: str, frame: int):
        self.members[vid] = frame

    def remove(self, vid: str) -> Optional[int]:
        return self.members.pop(vid, None)


class BillingQueueTracker(BaseTracker):

    def __init__(self, video_path: str,
                 zones: List[Dict],          # [{"name": str, "box": (x1,y1,x2,y2)}, ...]
                 output_video: str = "output_billing_queue.mp4",
                 output_json:  str = "events.json"):
        super().__init__(video_path, output_video, output_json,
                         pipeline_name="billing_queue")
        self.zone_states = [ZoneState(z["name"], z["box"]) for z in zones]
        self.ts_reader = TimestampReader(
    read_every=15,
    roi_top=0.0,
    roi_bottom=0.15,   # was 0.07 — now covers top 15% of frame
    roi_left=0.0,      # was 0.55 — now starts from left edge
    roi_right=1.0      # full width
)
        self._track_birth: Dict[int, int] = {}

        # Debounce: track_id → {zone_name: last_exit_frame}
        self._debounce: Dict[int, Dict[str, int]] = {}

    # ── event factory ─────────────────────────────────────────────────────────

    def _emit(self, visitor_id: str, state: str,
              det_conf: float, track_id: int,
              cctv_dt: Optional[str],
              zone_name: str,
              queue_count: int,
              wait_s: Optional[float] = None) -> dict:
        age  = self.frame_num - self._track_birth.get(track_id, self.frame_num)
        conf = self.compute_event_confidence(det_conf, age)
        event = {
            "event_id":      str(uuid.uuid4()),
            "pipeline":      "billing_queue",
            "visitor_id":    visitor_id,
            "state":         state,
            "zone_name":     zone_name,
            "queue_count":   queue_count,
            "wait_seconds":  round(wait_s, 2) if wait_s is not None else None,
            "confidence":    conf,
            "cctv_datetime": cctv_dt,
            "frame":         self.frame_num,
            "timestamp_s":   round(self.frame_num / self.fps, 3),
        }
        self.events.append(event)
        sym = "🛒" if state == "queue_entry" else "✅"
        wait_tag = f"  wait={wait_s:.1f}s" if wait_s else ""
        print(f"  {sym} {state:12s} [{zone_name}]  "
              f"V:{visitor_id[:8]}  n={queue_count}  "
              f"conf={conf}{wait_tag}  dt={cctv_dt}")
        return event

    # ── per-frame ─────────────────────────────────────────────────────────────

    def process_frame(self, frame: np.ndarray) -> np.ndarray:
        self.frame_num += 1
        annotated = frame.copy()
        cctv_dt   = self.ts_reader.get(frame, self.frame_num)

        # Draw zone boxes with live count
        for i, zs in enumerate(self.zone_states):
            color = ZONE_PALETTE[i % len(ZONE_PALETTE)]
            label = f"{zs.name} [{zs.count()}]"
            draw_zone_box(annotated, zs.box, label, color=color)

        boxes, track_ids, confs = self._run_detector(frame)

        seen_ids = set()
        for box, tid, det_conf in zip(boxes, track_ids, confs):
            seen_ids.add(tid)
            cx, cy       = centroid(box)
            event_label  = ""

            # ── visitor identity ──────────────────────────────────────────────
            if tid not in self.active_tracks:
                vid = self._find_returning_visitor(cx, cy)
                if vid and vid in self.visitor_memory:
                    old_mem   = self.visitor_memory.pop(vid)
                    zone_membership = old_mem.extra.get("zone_membership", {})
                else:
                    vid = self._new_visitor_id()
                    zone_membership = {}    # {zone_name: entry_frame}

                self._track_birth[tid]  = self.frame_num
                self._debounce[tid]     = {}
                self.active_tracks[tid] = TrackState(
                    track_id        = tid,
                    visitor_id      = vid,
                    last_centroid   = (cx, cy),
                    last_seen_frame = self.frame_num,
                    conf            = float(det_conf),
                    extra           = {"zone_membership": zone_membership},
                )

            track          = self.active_tracks[tid]
            zone_membership = track.extra["zone_membership"]
            deb            = self._debounce.setdefault(tid, {})

            # ── zone entry / exit per zone ────────────────────────────────────
            for i, zs in enumerate(self.zone_states):
                inside_now = point_in_box((cx, cy), zs.box)
                vid        = track.visitor_id

                if inside_now:
                    # Clear debounce (person is back inside)
                    deb.pop(zs.name, None)

                    if zs.name not in zone_membership:
                        # Not currently counted → queue_entry
                        # De-dup: only add if visitor_id not already in this zone
                        if vid not in zs.members:
                            zs.add(vid, self.frame_num)
                            zone_membership[zs.name] = self.frame_num
                            self._emit(vid, "queue_entry", float(det_conf),
                                       tid, cctv_dt, zs.name, zs.count())
                            event_label = f"Q↑{zs.name}"

                else:
                    if zs.name in zone_membership:
                        # Person just left — debounce before confirming exit
                        if zs.name not in deb:
                            deb[zs.name] = self.frame_num   # start debounce timer
                        elif self.frame_num - deb[zs.name] >= DEBOUNCE_FRAMES:
                            # Confirmed exit
                            entry_frame = zone_membership.pop(zs.name)
                            wait_s      = (self.frame_num - entry_frame) / self.fps
                            zs.remove(vid)
                            deb.pop(zs.name, None)
                            self._emit(vid, "queue_exit", float(det_conf),
                                       tid, cctv_dt, zs.name,
                                       zs.count(), wait_s=wait_s)
                            event_label = f"Q↓{zs.name}"
                    else:
                        deb.pop(zs.name, None)

            # update track
            track.extra["zone_membership"] = zone_membership
            track.last_centroid   = (cx, cy)
            track.last_seen_frame = self.frame_num
            track.conf            = float(det_conf)

            # color: green if in any zone, else neutral
            in_any = any(zs.name in zone_membership for zs in self.zone_states)
            color  = COLORS["queue_in"] if in_any else COLORS["zone_out"]
            draw_person(annotated, box, tid, track.visitor_id, event_label, color)
            cv2.circle(annotated, (cx, cy), 4, color, -1)

        # ── retire disappeared tracks ─────────────────────────────────────────
        for tid in set(self.active_tracks) - seen_ids:
            track = self.active_tracks.pop(tid)
            vid   = track.visitor_id
            zone_membership = track.extra.get("zone_membership", {})

            # Fire queue_exit for any queues still active
            for zname, entry_frame in zone_membership.items():
                zs = next((z for z in self.zone_states if z.name == zname), None)
                if zs:
                    wait_s = (self.frame_num - entry_frame) / self.fps
                    zs.remove(vid)
                    self._emit(vid, "queue_exit", track.conf, tid,
                               self.ts_reader.get(frame, self.frame_num),
                               zname, zs.count(), wait_s=wait_s)

            self._debounce.pop(tid, None)
            self.visitor_memory[vid] = VisitorMemory(
                visitor_id      = vid,
                last_centroid   = track.last_centroid,
                last_seen_frame = track.last_seen_frame,
                extra           = {"zone_membership": {}},
            )

        self._prune_memory()

        # ── queue count overlay ───────────────────────────────────────────────
        counts = "  ".join(f"{zs.name}:{zs.count()}"
                           for zs in self.zone_states)
        dt_str = cctv_dt or "timestamp:N/A"
        draw_hud(annotated, self.frame_num, len(seen_ids), len(self.events),
                 f"Q[{counts}]  {dt_str}")
        return annotated
