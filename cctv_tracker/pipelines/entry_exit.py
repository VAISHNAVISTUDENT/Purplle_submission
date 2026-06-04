"""
pipelines/entry_exit.py
────────────────────────
Pipeline 1 — Store Entry / Exit

Detects people crossing a virtual gate line and emits:
  state: "entry" | "exit"

Same person re-entering → same visitor_id, state = "entry".

Output event schema:
{
  "event_id":    "<uuid>",
  "pipeline":    "entry_exit",
  "visitor_id":  "<uuid>",
  "state":       "entry" | "exit",
  "confidence":  0.0–1.0,
  "cctv_datetime": "DD/MM/YYYY HH:MM:SS" | null,
  "frame":       <int>,
  "timestamp_s": <float>
}
"""

import cv2
import numpy as np
import uuid
from typing import Optional, Tuple

from core.base_tracker import BaseTracker, TrackState, VisitorMemory, VISITOR_MEMORY_TTL
from core.geometry     import (centroid, side_of_line, draw_line_gate,
                                draw_person, draw_hud, COLORS)
from core.timestamp_ocr import TimestampReader


class EntryExitTracker(BaseTracker):

    def __init__(self, video_path: str,
                 line_pt1: Tuple[int, int],
                 line_pt2: Tuple[int, int],
                 output_video: str = "output_entry_exit.mp4",
                 output_json:  str = "events.json"):
        super().__init__(video_path, output_video, output_json,
                         pipeline_name="entry_exit")
        self.line_pt1 = line_pt1
        self.line_pt2 = line_pt2
        self.ts_reader = TimestampReader(
    read_every=15,
    roi_top=0.0,
    roi_bottom=0.15,   # was 0.07 — now covers top 15% of frame
    roi_left=0.0,      # was 0.55 — now starts from left edge
    roi_right=1.0      # full width
)
        self._track_birth: dict[int, int] = {}   # track_id → birth frame

    # ── event factory ─────────────────────────────────────────────────────────

    def _emit(self, visitor_id: str, state: str,
              det_conf: float, track_id: int,
              cctv_dt: Optional[str]) -> dict:
        age = self.frame_num - self._track_birth.get(track_id, self.frame_num)
        conf = self.compute_event_confidence(det_conf, age)
        event = {
            "event_id":      str(uuid.uuid4()),
            "pipeline":      "entry_exit",
            "visitor_id":    visitor_id,
            "state":         state,
            "confidence":    conf,
            "cctv_datetime": cctv_dt,
            "frame":         self.frame_num,
            "timestamp_s":   round(self.frame_num / self.fps, 3),
        }
        self.events.append(event)
        sym = "🟢" if state == "entry" else "🔴"
        print(f"  {sym} {state.upper():5s}  V:{visitor_id[:8]}  "
              f"conf={conf}  dt={cctv_dt}")
        return event

    # ── per-frame ─────────────────────────────────────────────────────────────

    def process_frame(self, frame: np.ndarray) -> np.ndarray:
        self.frame_num += 1
        annotated  = frame.copy()
        cctv_dt    = self.ts_reader.get(frame, self.frame_num)

        boxes, track_ids, confs = self._run_detector(frame)

        draw_line_gate(annotated, self.line_pt1, self.line_pt2)

        seen_ids = set()
        for box, tid, det_conf in zip(boxes, track_ids, confs):
            seen_ids.add(tid)
            cx, cy        = centroid(box)
            current_side  = side_of_line((cx, cy), self.line_pt1, self.line_pt2)
            event_label   = ""

            # ── resolve visitor identity ──────────────────────────────────────
            if tid not in self.active_tracks:
                vid = self._find_returning_visitor(cx, cy)
                if vid and vid in self.visitor_memory:
                    prev_extra = self.visitor_memory.pop(vid).extra
                    prev_side  = prev_extra.get("last_side")
                else:
                    vid        = self._new_visitor_id()
                    prev_side  = None

                self._track_birth[tid] = self.frame_num
                self.active_tracks[tid] = TrackState(
                    track_id        = tid,
                    visitor_id      = vid,
                    last_centroid   = (cx, cy),
                    last_seen_frame = self.frame_num,
                    conf            = float(det_conf),
                    extra           = {"last_side": prev_side or current_side},
                )

            track = self.active_tracks[tid]
            prev_side = track.extra.get("last_side")

            # ── crossing detection ────────────────────────────────────────────
            if prev_side is not None and prev_side != current_side:
                if current_side == "inside":
                    state = "entry"
                    color = COLORS["entry"]
                else:
                    state = "exit"
                    color = COLORS["exit"]
                self._emit(track.visitor_id, state,
                           float(det_conf), tid, cctv_dt)
                event_label = state.upper()
            else:
                color = COLORS["zone_in"] if current_side == "inside" \
                        else COLORS["zone_out"]

            # update track
            track.last_centroid   = (cx, cy)
            track.last_seen_frame = self.frame_num
            track.extra["last_side"] = current_side
            track.conf = float(det_conf)

            draw_person(annotated, box, tid, track.visitor_id, event_label, color)
            cv2.circle(annotated, (cx, cy), 4, color, -1)

        # ── retire disappeared tracks ─────────────────────────────────────────
        for tid in set(self.active_tracks) - seen_ids:
            track = self.active_tracks.pop(tid)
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
