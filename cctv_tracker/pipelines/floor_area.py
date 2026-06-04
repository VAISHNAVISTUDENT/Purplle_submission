"""
pipelines/floor_area.py
────────────────────────
Pipeline 2 — Floor Area Zone Tracker

Each named zone is an axis-aligned box (calibrated interactively).
Events emitted:
  state: "zone_entry"   – person centroid enters the zone box
  state: "zone_exit"    – person centroid leaves the zone box
  state: "dwell"        – person has been inside the zone for ≥ DWELL_SECONDS

Gate-line entry/exit is also tracked (same as Pipeline 1) so the
floor-area clip covers the full visitor journey.

Output event schema:
{
  "event_id":      "<uuid>",
  "pipeline":      "floor_area",
  "visitor_id":    "<uuid>",
  "state":         "entry" | "exit" | "zone_entry" | "zone_exit" | "dwell",
  "zone_name":     "<str>" | null,
  "dwell_seconds": <float> | null,
  "confidence":    0.0–1.0,
  "cctv_datetime": "DD/MM/YYYY HH:MM:SS" | null,
  "frame":         <int>,
  "timestamp_s":   <float>
}
"""

import cv2
import uuid
import numpy as np
from typing import List, Dict, Optional, Tuple

from core.base_tracker  import BaseTracker, TrackState, VisitorMemory
from core.geometry      import (centroid, side_of_line, point_in_box,
                                 draw_line_gate, draw_zone_box,
                                 draw_person, draw_hud, COLORS)
from core.timestamp_ocr import TimestampReader


DWELL_SECONDS = 30.0     # seconds before a dwell event fires

# Zone colors (cycles through for multi-zone)
ZONE_PALETTE = [
    (0, 200, 255), (0, 255, 128), (255, 165, 0),
    (200, 0, 200), (0, 128, 255), (255, 50, 50),
]


class FloorAreaTracker(BaseTracker):

    def __init__(self, video_path: str,
                 line_pt1: Tuple[int, int],
                 line_pt2: Tuple[int, int],
                 zones: List[Dict],          # [{"name": str, "box": (x1,y1,x2,y2)}, ...]
                 output_video: str = "output_floor_area.mp4",
                 output_json:  str = "events.json"):
        super().__init__(video_path, output_video, output_json,
                         pipeline_name="floor_area")
        self.line_pt1  = line_pt1
        self.line_pt2  = line_pt2
        self.zones     = zones              # list of zone dicts
        self.ts_reader = TimestampReader(
    read_every=15,
    roi_top=0.0,
    roi_bottom=0.15,   # was 0.07 — now covers top 15% of frame
    roi_left=0.0,      # was 0.55 — now starts from left edge
    roi_right=1.0      # full width
)
        self._track_birth: Dict[int, int] = {}

    # ── event factory ─────────────────────────────────────────────────────────

    def _emit(self, visitor_id: str, state: str,
              det_conf: float, track_id: int,
              cctv_dt: Optional[str],
              zone_name: Optional[str]    = None,
              dwell_s:   Optional[float]  = None) -> dict:
        age  = self.frame_num - self._track_birth.get(track_id, self.frame_num)
        conf = self.compute_event_confidence(det_conf, age)
        event = {
            "event_id":      str(uuid.uuid4()),
            "pipeline":      "floor_area",
            "visitor_id":    visitor_id,
            "state":         state,
            "zone_name":     zone_name,
            "dwell_seconds": round(dwell_s, 2) if dwell_s is not None else None,
            "confidence":    conf,
            "cctv_datetime": cctv_dt,
            "frame":         self.frame_num,
            "timestamp_s":   round(self.frame_num / self.fps, 3),
        }
        self.events.append(event)
        zone_tag = f"[{zone_name}]" if zone_name else ""
        dwell_tag = f"  dwell={dwell_s:.1f}s" if dwell_s else ""
        print(f"  🏬 {state:12s} {zone_tag:15s}  V:{visitor_id[:8]}"
              f"  conf={conf}{dwell_tag}  dt={cctv_dt}")
        return event

    # ── per-frame ─────────────────────────────────────────────────────────────

    def process_frame(self, frame: np.ndarray) -> np.ndarray:
        self.frame_num += 1
        annotated = frame.copy()
        cctv_dt   = self.ts_reader.get(frame, self.frame_num)

        # Draw zones
        for i, z in enumerate(self.zones):
            color = ZONE_PALETTE[i % len(ZONE_PALETTE)]
            draw_zone_box(annotated, z["box"], z["name"], color=color)

        # Draw gate line
        draw_line_gate(annotated, self.line_pt1, self.line_pt2)

        boxes, track_ids, confs = self._run_detector(frame)

        seen_ids = set()
        for box, tid, det_conf in zip(boxes, track_ids, confs):
            seen_ids.add(tid)
            cx, cy       = centroid(box)
            gate_side    = side_of_line((cx, cy), self.line_pt1, self.line_pt2)
            event_label  = ""

            # ── visitor identity ──────────────────────────────────────────────
            if tid not in self.active_tracks:
                vid = self._find_returning_visitor(cx, cy)
                if vid and vid in self.visitor_memory:
                    old_mem   = self.visitor_memory.pop(vid)
                    prev_side = old_mem.extra.get("gate_side")
                    zone_in   = old_mem.extra.get("zone_in", {})   # {zone_name: entry_frame}
                    zone_dwell_fired = old_mem.extra.get("zone_dwell_fired", {})
                else:
                    vid       = self._new_visitor_id()
                    prev_side = None
                    zone_in   = {}
                    zone_dwell_fired = {}

                self._track_birth[tid] = self.frame_num
                self.active_tracks[tid] = TrackState(
                    track_id        = tid,
                    visitor_id      = vid,
                    last_centroid   = (cx, cy),
                    last_seen_frame = self.frame_num,
                    conf            = float(det_conf),
                    extra={
                        "gate_side":          prev_side or gate_side,
                        "zone_in":            zone_in,
                        "zone_dwell_fired":   zone_dwell_fired,
                    },
                )

            track     = self.active_tracks[tid]
            prev_side = track.extra["gate_side"]

            # ── gate crossing ─────────────────────────────────────────────────
            if prev_side is not None and prev_side != gate_side:
                state = "entry" if gate_side == "inside" else "exit"
                self._emit(track.visitor_id, state, float(det_conf),
                           tid, cctv_dt)
                event_label = state.upper()

            # ── zone entry / exit / dwell ─────────────────────────────────────
            zone_in          = track.extra["zone_in"]
            zone_dwell_fired = track.extra["zone_dwell_fired"]
            active_zones     = []

            for i, z in enumerate(self.zones):
                zname = z["name"]
                zbox  = z["box"]
                inside_now = point_in_box((cx, cy), zbox)

                if inside_now:
                    active_zones.append(zname)
                    if zname not in zone_in:
                        # zone entry
                        zone_in[zname] = self.frame_num
                        self._emit(track.visitor_id, "zone_entry",
                                   float(det_conf), tid, cctv_dt,
                                   zone_name=zname)
                        event_label = f"→{zname}"

                    else:
                        # check dwell
                        elapsed = (self.frame_num - zone_in[zname]) / self.fps
                        if elapsed >= DWELL_SECONDS and \
                                not zone_dwell_fired.get(zname, False):
                            zone_dwell_fired[zname] = True
                            self._emit(track.visitor_id, "dwell",
                                       float(det_conf), tid, cctv_dt,
                                       zone_name=zname, dwell_s=elapsed)
                            event_label = f"DWELL {zname}"

                else:
                    if zname in zone_in:
                        # zone exit
                        dwell_s = (self.frame_num - zone_in[zname]) / self.fps
                        del zone_in[zname]
                        zone_dwell_fired.pop(zname, None)
                        self._emit(track.visitor_id, "zone_exit",
                                   float(det_conf), tid, cctv_dt,
                                   zone_name=zname, dwell_s=dwell_s)
                        event_label = f"←{zname}"

            # update track extra
            track.extra["gate_side"]        = gate_side
            track.extra["zone_in"]          = zone_in
            track.extra["zone_dwell_fired"] = zone_dwell_fired
            track.last_centroid   = (cx, cy)
            track.last_seen_frame = self.frame_num
            track.conf            = float(det_conf)

            # choose color from active zone (first match) or gate side
            if active_zones:
                zi    = next(j for j, z in enumerate(self.zones)
                             if z["name"] == active_zones[0])
                color = ZONE_PALETTE[zi % len(ZONE_PALETTE)]
            else:
                color = COLORS["zone_in"] if gate_side == "inside" \
                        else COLORS["zone_out"]

            draw_person(annotated, box, tid, track.visitor_id, event_label, color)
            cv2.circle(annotated, (cx, cy), 4, color, -1)

        # ── retire disappeared ────────────────────────────────────────────────
        for tid in set(self.active_tracks) - seen_ids:
            track = self.active_tracks.pop(tid)
            # Fire zone_exit for any zones still active
            for zname, entry_frame in track.extra.get("zone_in", {}).items():
                dwell_s = (self.frame_num - entry_frame) / self.fps
                self._emit(track.visitor_id, "zone_exit",
                           track.conf, tid,
                           self.ts_reader.get(frame, self.frame_num),
                           zone_name=zname, dwell_s=dwell_s)
            self.visitor_memory[track.visitor_id] = VisitorMemory(
                visitor_id      = track.visitor_id,
                last_centroid   = track.last_centroid,
                last_seen_frame = track.last_seen_frame,
                extra           = track.extra.copy(),
            )

        self._prune_memory()
        dt_str = cctv_dt or "timestamp:N/A"
        draw_hud(annotated, self.frame_num, len(seen_ids), len(self.events), dt_str)
        return annotated
