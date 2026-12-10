"""CLI: python main.py VIDEO [--work work] [--no-video] [--brand NAME]"""
import argparse
import sys
from pathlib import Path

from pipeline.runner import run_all

ap = argparse.ArgumentParser(description="Reconstruct a building in 3D from a drone video.")
ap.add_argument("video"); ap.add_argument("--work", default="work")
ap.add_argument("--no-video", action="store_true", help="skip rendering explainer videos")
ap.add_argument("--brand", default="AeroMesh Studio")
a = ap.parse_args()
if not Path(a.video).is_file():
    sys.exit(f"Video not found: {Path(a.video).resolve()}\nGive the real path, e.g. python main.py \"C:\\Users\\you\\Videos\\drone.mp4\"")
ok, bad = run_all(Path(a.video), a.work, render=not a.no_video, brand=a.brand,
                  on_stage=lambda i, s, st: print(f">> [{st}] {s.title}", flush=True),
                  on_line=lambda line: print("   " + line, flush=True))
print("done -> " + a.work if ok else f"failed at stage: {bad}")
sys.exit(0 if ok else 1)
