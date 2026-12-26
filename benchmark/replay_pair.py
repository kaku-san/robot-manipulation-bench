"""Re-simulate the six live rollouts with Inkling references and a cue timeline."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np

from . import bowl, inkling, paired_records, replay


def read_inputs(folder):
    def load(name):
        return json.loads((folder / (name + ".json")).read_text())

    fit = load("fit")
    results = {}
    for arm in ("solo","astra"):
        r, a = paired_records._validate(arm, dict(arm=arm, report=load(arm+"-report"),
                                                  commands=load(arm+"-commands")), fit["sha256"])
        for check in r["reviews"]:
            sheet = folder / f"review-{check['step']}.png"
            if hashlib.sha256(sheet.read_bytes()).hexdigest() != check["image_sha256"]:
                raise ValueError("Supervisor camera evidence does not match")
        results[arm] = (r, a)
    return results


def compare(results, movie, folder):
    env, starts = bowl.make_env()
    rows = []
    ff = None
    pending = folder/"comparison.partial.mp4"
    try:
        if movie:
            ff = subprocess.Popen(["ffmpeg","-loglevel","error","-y","-f","rawvideo","-vcodec","rawvideo",
                "-s",f"{replay.W+536}x{replay.H+72}","-pix_fmt","rgb24","-r",str(replay.FPS),
                "-i","-","-an","-c:v","libx264","-preset","fast","-crf","17","-pix_fmt","yuv420p",
                "-movflags","+faststart",str(pending)],stdin=subprocess.PIPE)
        for i in (0,1,2):
            series = {"inkling":replay.replay(env,starts[i],inkling.replay(i),inkling.bowl()[i],movie)}
            row = dict(trial=i)
            for arm in ("solo","astra"):
                report, actions = results[arm]
                expected = report["rows"][i]
                run = replay.replay(env,starts[i],actions[str(i)],expected,movie)
                series[arm] = run
                # Cloud hardware and local rendering are independent.
                for key, local in (("closest_gap_cm","closest_bowl_plate_xy_cm"),
                                   ("peak_rise_cm","peak_bowl_rise_cm"),
                                   ("final_gap_cm","final_bowl_plate_xy_cm")):
                    if abs(run["metrics"][local] - expected[key]) > 0.02:
                        raise ValueError(f"Check {arm} trial {i} local vs remote {key}")
            for key, run in series.items():
                # Exclude the initial "Ready" frame. A command need not
                # mean the fingers have physically completed the motion.
                grip = run["commands"][1:]
                row[key] = {
                    **run["metrics"], "contacts": run["contacts"],
                    "first_close_step": grip.index("Close") + 1 if "Close" in grip else None,
                    "grip_switches": sum(a != b for a, b in zip(grip, grip[1:])),
                }
            moves = [np.asarray(results[name][1][str(i)]) for name in ("solo","astra")]
            n = min(48, *map(len,moves))
            row["max_command_diff_before_review"] = float(abs(moves[0][:n]-moves[1][:n]).max())
            decisions = results["astra"][0]["rows"][i]["decisions"]
            row["at_review"] = [
                dict(**d, **{name:dict(gap_cm=round(float(run["gap"][d["after_step"]]),2),
                                       rise_cm=round(float(run["rise"][d["after_step"]]),2))
                              for name,run in series.items() if name!="inkling" and
                              run["metrics"]["steps"] >= d["after_step"]}) for d in decisions]
            rows.append(row)
            print(f"Trial {i} matched for all three recordings. Largest command difference "
                  f"in the first {n} steps: {row['max_command_diff_before_review']:.6f}",flush=True)
            if ff:
                limit = max(x["metrics"]["steps"] for x in series.values())
                for t in range(limit+1):
                    frame = replay.frame(i, list(series.values()), t, reviews=decisions)
                    for _ in range(15 if t==0 else 27 if t==limit else 1):
                        ff.stdin.write(frame)
    finally:
        env.close()
        if ff:
            ff.stdin.close()
            if ff.wait():
                raise RuntimeError("Rendering failed")
    if movie:
        pending.replace(folder/"comparison.mp4")
    (folder/"measurements.json").write_text(json.dumps(rows,indent=2)+"\n")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--movie",action="store_true")
    args = parser.parse_args()
    compare(read_inputs(args.folder),args.movie,args.folder)
