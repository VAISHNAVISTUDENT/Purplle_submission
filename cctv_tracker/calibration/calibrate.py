"""
calibration/calibrate.py
─────────────────────────
Interactive calibration tool.

Usage:
    # Calibrate gate line (entry/exit pipeline):
    python calibration/calibrate.py --video store.mp4 --mode line

    # Calibrate zone boxes (floor area or billing queue):
    python calibration/calibrate.py --video floor.mp4 --mode zones

    # Calibrate both:
    python calibration/calibrate.py --video store.mp4 --mode both

Controls:
  Line mode  : Click 2 points → Enter to confirm
  Zone mode  : Click & drag rectangles; type zone name when prompted in terminal
               Press 'n' to name and save current box, 'q' to finish
  Both       : Line first, then zones
"""

import cv2
import json
import argparse
import numpy as np
from typing import List, Tuple, Optional


# ── shared state ──────────────────────────────────────────────────────────────
class CalibState:
    def __init__(self):
        self.clicks: List[Tuple[int, int]] = []
        self.drag_start: Optional[Tuple[int, int]] = None
        self.current_rect: Optional[Tuple[int, int, int, int]] = None
        self.confirmed_rects: List[Tuple] = []
        self.zone_names:  List[str]  = []
        self.line_pts:    List[Tuple[int, int]] = []

    def reset_drag(self):
        self.drag_start   = None
        self.current_rect = None


state = CalibState()


# ── callbacks ─────────────────────────────────────────────────────────────────

def line_mouse(event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN and len(state.clicks) < 2:
        state.clicks.append((x, y))
        print(f"  Point {len(state.clicks)}: ({x}, {y})")


def zone_mouse(event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN:
        state.drag_start = (x, y)
    elif event == cv2.EVENT_MOUSEMOVE and state.drag_start:
        x1, y1 = state.drag_start
        state.current_rect = (min(x1, x), min(y1, y), max(x1, x), max(y1, y))
    elif event == cv2.EVENT_LBUTTONUP and state.drag_start:
        x1, y1 = state.drag_start
        state.current_rect = (min(x1, x), min(y1, y), max(x1, x), max(y1, y))
        state.drag_start   = None


# ── calibrate line ─────────────────────────────────────────────────────────────

def calibrate_line(frame: np.ndarray) -> Optional[dict]:
    state.clicks.clear()
    print("\n── LINE CALIBRATION ──────────────────────────────────")
    print("Click TWO points to define the gate line, then press Enter.\n")

    cv2.namedWindow("Calibrate: Gate Line", cv2.WINDOW_NORMAL)
    cv2.setMouseCallback("Calibrate: Gate Line", line_mouse)

    while True:
        display = frame.copy()
        for pt in state.clicks:
            cv2.circle(display, pt, 6, (0, 255, 255), -1)
        if len(state.clicks) == 2:
            cv2.line(display, state.clicks[0], state.clicks[1], (0, 255, 255), 2)
            cv2.putText(display, "Press Enter to confirm",
                        (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

        cv2.imshow("Calibrate: Gate Line", display)
        key = cv2.waitKey(20) & 0xFF

        if key == 13 and len(state.clicks) == 2:   # Enter
            break
        if key == ord('q'):
            cv2.destroyAllWindows()
            return None

    cv2.destroyAllWindows()
    pt1, pt2 = state.clicks
    result = {"pt1": list(pt1), "pt2": list(pt2)}
    print(f"\n✅  Gate line: pt1={pt1}  pt2={pt2}")
    print(f"   CLI args: --x1 {pt1[0]} --y1 {pt1[1]} --x2 {pt2[0]} --y2 {pt2[1]}\n")
    return result


# ── calibrate zones ────────────────────────────────────────────────────────────

def calibrate_zones(frame: np.ndarray) -> List[dict]:
    state.reset_drag()
    state.confirmed_rects.clear()
    state.zone_names.clear()

    COLORS = [
        (0, 200, 255), (0, 255, 128), (255, 165, 0),
        (200, 0, 200), (0, 128, 255), (255, 50, 50),
    ]

    print("\n── ZONE CALIBRATION ──────────────────────────────────")
    print("Drag to draw a zone box.")
    print("  'n' = name & save current box")
    print("  'r' = reset current box")
    print("  'q' = done (finish calibration)\n")

    cv2.namedWindow("Calibrate: Zones", cv2.WINDOW_NORMAL)
    cv2.setMouseCallback("Calibrate: Zones", zone_mouse)

    while True:
        display = frame.copy()

        # Draw confirmed zones
        for i, (rect, name) in enumerate(zip(state.confirmed_rects, state.zone_names)):
            x1, y1, x2, y2 = rect
            c = COLORS[i % len(COLORS)]
            cv2.rectangle(display, (x1, y1), (x2, y2), c, 2)
            cv2.putText(display, name, (x1 + 4, y1 + 20),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, c, 2)

        # Draw current dragging rect
        if state.current_rect:
            x1, y1, x2, y2 = state.current_rect
            c = COLORS[len(state.confirmed_rects) % len(COLORS)]
            cv2.rectangle(display, (x1, y1), (x2, y2), c, 2)
            cv2.putText(display, "Press 'n' to name",
                        (x1, y1 - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, c, 1)

        instructions = (f"Zones: {len(state.confirmed_rects)}  |  "
                        "'n'=save box  'r'=reset  'q'=done")
        cv2.putText(display, instructions, (8, 26),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)

        cv2.imshow("Calibrate: Zones", display)
        key = cv2.waitKey(20) & 0xFF

        if key == ord('n'):
            if state.current_rect:
                name = input(f"  Zone {len(state.confirmed_rects)+1} name: ").strip()
                if not name:
                    name = f"Zone{len(state.confirmed_rects)+1}"
                state.confirmed_rects.append(state.current_rect)
                state.zone_names.append(name)
                state.reset_drag()
                print(f"  ✅ Saved zone '{name}': {state.confirmed_rects[-1]}")
            else:
                print("  ⚠  Draw a box first (click & drag)")

        elif key == ord('r'):
            state.reset_drag()
            print("  Reset current box.")

        elif key == ord('q'):
            break

    cv2.destroyAllWindows()

    zones = [{"name": n, "box": list(r)}
             for n, r in zip(state.zone_names, state.confirmed_rects)]
    print(f"\n✅  Calibrated {len(zones)} zone(s):")
    for z in zones:
        print(f"   {z['name']}: {z['box']}")
    return zones


# ── save config ───────────────────────────────────────────────────────────────

def save_config(config: dict, path: str):
    with open(path, "w") as f:
        json.dump(config, f, indent=2)
    print(f"\n💾  Config saved → {path}")


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(description="CCTV zone/line calibration")
    ap.add_argument("--video",  required=True, help="Path to video file")
    ap.add_argument("--mode",   choices=["line", "zones", "both"], default="both")
    ap.add_argument("--output", default="calibration/config.json",
                    help="Where to write calibration JSON")
    ap.add_argument("--frame",  type=int, default=0,
                    help="Frame index to use for calibration (default: first frame)")
    args = ap.parse_args()

    cap = cv2.VideoCapture(args.video)
    if not cap.isOpened():
        raise SystemExit(f"Cannot open video: {args.video}")

    # Seek to requested frame
    if args.frame > 0:
        cap.set(cv2.CAP_PROP_POS_FRAMES, args.frame)

    ret, frame = cap.read()
    cap.release()
    if not ret:
        raise SystemExit("Cannot read frame from video.")

    h, w = frame.shape[:2]
    print(f"\nVideo: {args.video}  ({w}×{h})")

    config: dict = {"video": args.video, "frame_used": args.frame}

    if args.mode in ("line", "both"):
        result = calibrate_line(frame)
        if result:
            config["gate_line"] = result

    if args.mode in ("zones", "both"):
        zones = calibrate_zones(frame)
        config["zones"] = zones

    save_config(config, args.output)
    print(f"\n📋  Final config:\n{json.dumps(config, indent=2)}\n")


if __name__ == "__main__":
    main()
