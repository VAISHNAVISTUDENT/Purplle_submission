"""
core/geometry.py
────────────────
Shared geometry helpers used by all three pipelines.
"""

import numpy as np
import cv2
from typing import Tuple, Optional


# ── Type aliases ──────────────────────────────────────────────────────────────
Point  = Tuple[int, int]
Box    = Tuple[int, int, int, int]   # x1, y1, x2, y2


# ── Centroid ──────────────────────────────────────────────────────────────────

def centroid(box) -> Point:
    """xyxy → (cx, cy)"""
    x1, y1, x2, y2 = box
    return (int((x1 + x2) / 2), int((y1 + y2) / 2))


def foot_point(box) -> Point:
    """Bottom-centre of bounding box — better ground contact than centroid."""
    x1, y1, x2, y2 = box
    return (int((x1 + x2) / 2), int(y2))


# ── Distance ──────────────────────────────────────────────────────────────────

def euclidean(a: Point, b: Point) -> float:
    return float(np.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2))


# ── Line crossing ─────────────────────────────────────────────────────────────

def side_of_line(pt: Point, p1: Point, p2: Point) -> str:
    """
    Cross-product sign tells which side of directed line p1→p2 the point is on.
      cross >= 0  → 'outside'
      cross <  0  → 'inside'
    """
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    cross = dx * (pt[1] - p1[1]) - dy * (pt[0] - p1[0])
    return "outside" if cross >= 0 else "inside"


# ── Zone (box) containment ────────────────────────────────────────────────────

def point_in_box(pt: Point, zone: Box) -> bool:
    """True when pt is strictly inside the axis-aligned zone box."""
    x, y = pt
    x1, y1, x2, y2 = zone
    return x1 <= x <= x2 and y1 <= y <= y2


def box_iou(a: Box, b: Box) -> float:
    """Intersection-over-union of two xyxy boxes."""
    ix1 = max(a[0], b[0]); iy1 = max(a[1], b[1])
    ix2 = min(a[2], b[2]); iy2 = min(a[3], b[3])
    inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)
    if inter == 0:
        return 0.0
    ua = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - inter
    return inter / ua if ua > 0 else 0.0


# ── Drawing helpers ───────────────────────────────────────────────────────────

COLORS = {
    "entry":    (0,  220,  0),
    "exit":     (0,  80,  220),
    "zone_in":  (0,  200, 100),
    "zone_out": (220, 120,  0),
    "dwell":    (200,  0,  200),
    "queue_in": (0,  180, 220),
    "line":     (0,  220, 220),
    "zone_box": (0,  200, 255),
}


def draw_line_gate(frame: np.ndarray, p1: Point, p2: Point, label: str = "GATE"):
    cv2.line(frame, p1, p2, COLORS["line"], 2)
    cv2.putText(frame, label, (p1[0] + 5, p1[1] - 8),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, COLORS["line"], 2)


def draw_zone_box(frame: np.ndarray, zone: Box, name: str,
                  color=None, alpha: float = 0.15):
    c = color or COLORS["zone_box"]
    x1, y1, x2, y2 = zone
    overlay = frame.copy()
    cv2.rectangle(overlay, (x1, y1), (x2, y2), c, -1)
    cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)
    cv2.rectangle(frame, (x1, y1), (x2, y2), c, 2)
    cv2.putText(frame, name, (x1 + 4, y1 + 18),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, c, 2)


def draw_person(frame: np.ndarray, box, track_id: int,
                visitor_id: str, label: str, color):
    x1, y1, x2, y2 = map(int, box)
    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
    header = f"V:{visitor_id[:6]} T:{track_id}"
    cv2.putText(frame, header, (x1, max(y1 - 8, 10)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.42, color, 1)
    if label:
        cv2.putText(frame, label, (x1, y2 + 16),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 255), 2)


def draw_hud(frame: np.ndarray, frame_num: int,
             active: int, events: int, extra: str = ""):
    line = f"Frame:{frame_num}  Active:{active}  Events:{events}"
    if extra:
        line += f"  {extra}"
    cv2.putText(frame, line, (8, 26),
                cv2.FONT_HERSHEY_SIMPLEX, 0.58, (255, 255, 255), 2)
