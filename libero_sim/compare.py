"""Combine the three matching simulator recordings into one labeled replay."""
import argparse
import json
import shutil
import subprocess
from pathlib import Path

import cv2
import numpy as np

OUT = Path(__file__).resolve().parents[1] / "runs" / "bowl"
POLICIES = {"replay": "Recorded movements", "head": "Learned movements",
            "hybrid": "Learned arm + LoRA grip"}


def compare(demo):
    rows = {r["policy"]: r for r in json.loads((OUT / "rollouts.json").read_text()) if r["demo"] == demo}
    if set(rows) != POLICIES.keys():
        raise SystemExit("Run rollout.py for this start and all three policies first.")
    captures = {k: cv2.VideoCapture(str(OUT / f"{demo}-{k}.mp4")) for k in POLICIES}
    last = {}
    path = OUT / f"compare-{demo}.mp4"
    out = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 20, (1256, 638))
    if not out.isOpened():
        raise RuntimeError("Cannot write MP4 video.")
    try:
        for frame in range(-26, max(r["steps"] for r in rows.values()) + 43):
            canvas = np.full((638, 1256, 3), (39, 43, 27), np.uint8)

            def label(text, x, y, size=.62, rgb=(246, 242, 221), weight=1):
                cv2.putText(canvas, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, size, rgb[::-1], weight, cv2.LINE_AA)

            label(f"LIBERO    /    SPATIAL    /    START {demo}    /    SIMULATION", 26, 36, .54, (146, 218, 196))
            label("Can the robot put the black bowl on the plate?", 26, 83, 1.02, weight=2)
            for col, (key, title) in enumerate(POLICIES.items()):
                x, row = 26 + col * 412, rows[key]
                if key not in last or 0 < frame < row["steps"]:
                    ok, image = captures[key].read()
                    if not ok:
                        raise RuntimeError(f"Missing frame in {key}")
                    last[key] = image[54:, :384]
                canvas[152:536, x:x+384] = last[key]
                label(title, x, 131, .74)
                if frame >= row["steps"]:
                    passed = row["success"]
                    label("PLACED" if passed else "MISSED", x, 577, .71,
                          (147, 234, 177) if passed else (255, 167, 123), 2)
                else:
                    label(f"Step {max(0, frame)+1} of {row['steps']}", x, 577)
            label("Same initial scene. Left replays the demonstration. The other two use fresh camera views.", 26, 617, .60)
            out.write(canvas)
    finally:
        out.release()
        for capture in captures.values():
            capture.release()
    if shutil.which("ffmpeg"):
        web = OUT / f"compare-{demo}-h264.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-c:v", "libx264",
                        "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(web)], check=True)
        path = web
    print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", type=int, default=24)
    compare(parser.parse_args().demo)
