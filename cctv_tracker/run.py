"""
run.py
──────
Unified entry point for all three CCTV tracking pipelines.

Usage:
    # Pipeline 1: Entry / Exit
    python run.py entry_exit \
        --video footage/entry.mp4 \
        --config calibration/config.json

    # Pipeline 2: Floor Area zones
    python run.py floor_area \
        --video footage/floor.mp4 \
        --config calibration/config.json

    # Pipeline 3: Billing Queue
    python run.py billing_queue \
        --video footage/billing.mp4 \
        --config calibration/config.json

    # All pipelines in sequence (different videos, same events.json):
    python run.py all \
        --entry-video  footage/entry.mp4 \
        --floor-video  footage/floor.mp4 \
        --billing-video footage/billing.mp4 \
        --config calibration/config.json

Config JSON (produced by calibration/calibrate.py):
{
  "gate_line": {"pt1": [x, y], "pt2": [x, y]},
  "zones": [
    {"name": "Electronics", "box": [x1, y1, x2, y2]},
    {"name": "Apparel",     "box": [x1, y1, x2, y2]}
  ]
}
"""

import argparse
import json
import sys
import os

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.base_tracker import load_events_json
from pipelines.entry_exit    import EntryExitTracker
from pipelines.floor_area    import FloorAreaTracker
from pipelines.billing_queue import BillingQueueTracker


OUTPUT_JSON = "output/events.json"


# ── config helpers ────────────────────────────────────────────────────────────

def load_config(path: str) -> dict:
    with open(path) as f:
        return json.load(f)


def get_line(cfg: dict):
    g = cfg.get("gate_line", {})
    pt1 = tuple(g.get("pt1", [100, 400]))
    pt2 = tuple(g.get("pt2", [1180, 400]))
    return pt1, pt2


def get_zones(cfg: dict):
    zones = cfg.get("zones", [])
    return [{"name": z["name"], "box": tuple(z["box"])} for z in zones]


# ── pipeline runners ──────────────────────────────────────────────────────────

def run_entry_exit(video: str, cfg: dict, output_json: str):
    pt1, pt2 = get_line(cfg)
    tracker  = EntryExitTracker(
        video_path    = video,
        line_pt1      = pt1,
        line_pt2      = pt2,
        output_video  = "output/annotated_entry_exit.mp4",
        output_json   = output_json,
    )
    tracker.run()


def run_floor_area(video: str, cfg: dict, output_json: str):
    pt1, pt2 = get_line(cfg)
    zones    = get_zones(cfg)
    if not zones:
        print("⚠  No zones found in config. Run calibration first.")
        return
    tracker = FloorAreaTracker(
        video_path   = video,
        line_pt1     = pt1,
        line_pt2     = pt2,
        zones        = zones,
        output_video = "output/annotated_floor_area.mp4",
        output_json  = output_json,
    )
    tracker.run()


def run_billing_queue(video: str, cfg: dict, output_json: str):
    zones = get_zones(cfg)
    if not zones:
        print("⚠  No zones found in config. Run calibration first.")
        return
    tracker = BillingQueueTracker(
        video_path   = video,
        zones        = zones,
        output_video = "output/annotated_billing_queue.mp4",
        output_json  = output_json,
    )
    tracker.run()


# ── CLI ───────────────────────────────────────────────────────────────────────

def parse_args():
    p = argparse.ArgumentParser(
        description="CCTV multi-pipeline tracker",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("pipeline",
                   choices=["entry_exit", "floor_area", "billing_queue", "all"],
                   help="Which pipeline to run")

    p.add_argument("--config",        default="calibration/config.json",
                   help="Calibration JSON (from calibrate.py)")
    p.add_argument("--output-json",   default=OUTPUT_JSON,
                   help="Path to events JSON (appended, not overwritten)")

    # Single-pipeline video
    p.add_argument("--video",         help="Video file (single pipeline)")

    # Multi-pipeline videos (for 'all')
    p.add_argument("--entry-video",   help="Entry/exit video  (--pipeline all)")
    p.add_argument("--floor-video",   help="Floor area video  (--pipeline all)")
    p.add_argument("--billing-video", help="Billing queue video (--pipeline all)")

    return p.parse_args()


def main():
    args = parse_args()

    os.makedirs("output", exist_ok=True)

    cfg = {}
    if os.path.exists(args.config):
        cfg = load_config(args.config)
    else:
        print(f"⚠  Config not found: {args.config}  (using defaults)\n")

    out_json = args.output_json

    if args.pipeline == "entry_exit":
        video = args.video or "footage/entry.mp4"
        run_entry_exit(video, cfg, out_json)

    elif args.pipeline == "floor_area":
        video = args.video or "footage/floor.mp4"
        run_floor_area(video, cfg, out_json)

    elif args.pipeline == "billing_queue":
        video = args.video or "footage/billing.mp4"
        run_billing_queue(video, cfg, out_json)

    elif args.pipeline == "all":
        ev = args.entry_video   or "footage/entry.mp4"
        fv = args.floor_video   or "footage/floor.mp4"
        bv = args.billing_video or "footage/billing.mp4"
        print("═" * 55)
        print("  Running all 3 pipelines sequentially")
        print("═" * 55)
        run_entry_exit(ev,    cfg, out_json)
        run_floor_area(fv,    cfg, out_json)
        run_billing_queue(bv, cfg, out_json)

    # Final summary
    events = load_events_json(out_json)
    print(f"\n══ DONE ══  {len(events)} total events in {out_json}")


if __name__ == "__main__":
    main()
