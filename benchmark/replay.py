"""Re-simulate commands without either model. Optional synchronized comparison movie."""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from . import bowl, inkling

OUT = bowl.ROOT / "results"
FPS = 20
W, H = 1120, 760
INK, MUTED, PAPER = "#132F2A", "#45605B", "#F7F6F0"
COLORS = ("#176957", "#365A99", "#724588")


def replay(env, start, moves, expected, movie):
    """All positions are observed after the fact, never given to the policy."""
    obs = bowl.reset(env, start)
    if env.env.parsed_problem["goal_state"] != [["on", "akita_black_bowl_1", "plate_1"]]:
        raise ValueError("Unexpected target")
    if env.env.control_freq != FPS or len(moves) != expected["steps"]:
        raise ValueError("Replay length or frame rate mismatch")
    frames, positions, gaps, commands, contacts = [], [], [], [], []
    sim = env.sim
    bodies = sim.model.body_names
    target = bodies.index("akita_black_bowl_1_main")
    geom_body = sim.model.geom_bodyid
    def observe(command):
        pos = obs["akita_black_bowl_1_pos"].copy()
        positions.append(pos)
        gaps.append(float(np.linalg.norm(pos[:2] - obs["plate_1_pos"][:2])))
        commands.append(command)
        # Snapshot contact partners, not a grasp classifier. Finger links and
        # fingertip pads are separate collision bodies in this Panda model.
        partners = set()
        for c in sim.data.contact[:sim.data.ncon]:
            a, b = geom_body[c.geom1], geom_body[c.geom2]
            if a == target or b == target:
                partners.add(bodies[b if a == target else a])
        contacts.append(sorted(partners))
        if movie:
            rgb = env.sim.render(camera_name="agentview", height=512, width=512)
            frames.append(Image.fromarray(rgb[::-1].copy()))
    observe("Ready")
    for step, action in enumerate(moves, 1):
        obs, _, done, _ = env.step(list(action))
        observe("Close" if action[-1] > 0 else "Open")
        if done:
            break
    if bool(done) != expected["success"] or step != expected["steps"]:
        raise ValueError(f"Replay differed at step {step}. Do not publish a comparison.")
    xyz = np.array(positions)
    height_change = 100 * (xyz[:, 2] - xyz[0, 2])
    metrics = dict(steps=step, success=bool(done),
                   close_commands=commands.count("Close"),
                   peak_bowl_rise_cm=round(float(height_change.max()), 2),
                   peak_rise_step=int(height_change.argmax()),
                   max_bowl_xy_displacement_cm=round(float(100 * np.linalg.norm(
                       xyz[:, :2] - xyz[0, :2], axis=1).max()), 2),
                   initial_bowl_plate_xy_cm=round(gaps[0] * 100, 2),
                   closest_bowl_plate_xy_cm=round(min(gaps) * 100, 2),
                   final_bowl_plate_xy_cm=round(gaps[-1] * 100, 2))
    def snapshot(i):
        return dict(step=i, command=commands[i], bowl_rise_cm=round(float(height_change[i]), 2),
                    gap_cm=round(gaps[i] * 100, 2), touching=contacts[i])
    checkpoints = dict(peak=snapshot(metrics["peak_rise_step"]),
                       nearest=snapshot(int(np.argmin(gaps))), end=snapshot(step))
    return dict(metrics=metrics, contacts=checkpoints, frames=frames, commands=commands, rise=height_change,
                gap=np.asarray(gaps) * 100)


@lru_cache(None)
def font(size, bold=False):
    for name in ("/System/Library/Fonts/Supplemental/Arial" + (" Bold" if bold else "") + ".ttf",
                 "DejaVuSans" + ("-Bold" if bold else "") + ".ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def frame(trial, pair, t, *, reviews=None):
    triplet = len(pair) == 3
    width = W + 536 if triplet else W
    im = Image.new("RGB", (width, H if reviews is None else H+72), PAPER)
    draw = ImageDraw.Draw(im)
    def label(x, y, text, size, color=INK, bold=False, anchor="lm"):
        draw.text((x, y), text, font=font(size, bold), fill=color, anchor=anchor)
    label(36, 28, "LIBERO SPATIAL    /    TASK 0    /    SIMULATION REPLAY", 16, MUTED, True)
    label(36, 68, "Move the black bowl onto the plate", 34, bold=True)
    label(width-36, 65, f"Official trial {trial}", 22, MUTED, True, "rm")
    for i, data in enumerate(pair):
        x = 36 + 536*i
        n = data["metrics"]["steps"]
        k = min(t, n)
        title = ("Inkling-MuJoCo", "Versal-9B  /  Original", "Versal-9B  /  Fine-tuned")[i]
        if reviews is not None:
            title = ("Inkling  /  Reference", "Versal-9B  /  Solo", "Versal-9B  +  Astra")[i]
        label(x, 121, title if triplet else ("Inkling-MuJoCo", "Versal-9B")[i], 26, COLORS[i], True)
        label(x+512, 121, f"Step {k} / 220", 19, MUTED, False, "rm")
        im.paste(data["frames"][k], (x, 146))
        draw.rectangle((x, 658, x+511, 663), fill="#DADDD9")
        if k:
            draw.rectangle((x, 658, x+int(511*k/220), 663), fill=COLORS[i])
        if k == n:
            message = "Placed on plate" if data["metrics"]["success"] else "Time limit reached"
            color = "#176957" if data["metrics"]["success"] else "#A64422"
            label(x, 691, message, 21, color, True)
            label(x+512, 691, f"Peak rise  {data['metrics']['peak_bowl_rise_cm']:.1f} cm", 18, MUTED, False, "rm")
        else:
            label(x, 691, f"Gripper command  /  {data['commands'][k]}", 20, INK)
            rise = round(float(data['rise'][k]), 1) or 0.
            label(x+512, 691, f"Bowl rise  {rise:.1f} cm", 18, MUTED, False, "rm")
        if triplet:
            label(x, 729, "Distance to plate center", 17, MUTED)
            label(x+512, 729, f"{data['gap'][k]:.1f} cm", 18, MUTED, False, "rm")
    if triplet:
        label(width//2, 66, "20 simulated steps per second. Completed runs hold their final frame.", 18, MUTED)
    else:
        label(36, 735, "Recorded movements at 20 simulated steps per second. Each side freezes when its trial ends.", 17, MUTED)
    if reviews is not None:
        active = [d for d in reviews if d["after_step"] <= t]
        draw.rounded_rectangle((36, 757, width-36, 814), radius=9, fill="#EAE3F2")
        label(55, 786, "ASTRA", 17, COLORS[2], True)
        message = "Both runs start with the same instruction. First visual check after step 48."
        if active:
            d = active[-1]
            phase = {"TASK":"Original task", "REACH":"Approach the rim", "GRASP":"Grasp the bowl",
                     "CARRY":"Carry over the plate", "PLACE":"Lower onto the plate",
                     "RECOVER":"Withdraw and retry"}[d["phase"]]
            grip = {"FOLLOW":"Follow Versal", "LATCH":"Hold once closed",
                    "CLOSE":"Keep closed", "OPEN":"Keep open"}[d["grip"]]
            message = f"After step {d['after_step']}     /     {phase}     /     Gripper · {grip}"
        label(154, 786, message, 20, INK)
        label(width-57, 786, f"{len(active)} visual reviews", 17, COLORS[2], True, "rm")
    return im.tobytes()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--movie", action="store_true")
    p.add_argument("--tuned", action="store_true", help="Also replay a verified fine-tuned adapter")
    args = p.parse_args()
    report = json.loads((OUT / "versal-pilot.json").read_text())
    actions = json.loads((OUT / "versal-actions.json").read_text())
    if report["source"] != "versal9b" or [r["trial"] for r in report["rows"]] != [0,1,2]:
        raise ValueError("Run benchmark.collect on the complete log first")
    if args.tuned:
        tuned = json.loads((OUT / "tuned-pilot.json").read_text())
        tuning = json.loads((OUT / "tuned-fit.json").read_text())
        extra = json.loads((OUT / "tuned-actions.json").read_text())
        keys = set(report) - {"source", "rows", "paired_results"}
        if (tuned["source"] != "versal9b_lora" or tuned["adapter_sha256"] != tuning["sha256"]
                or any(tuned[k] != report[k] for k in keys)
                or [r["trial"] for r in tuned["rows"]] != [0, 1, 2]):
            raise ValueError("The two evaluations used different settings or missing trials")
    env, starts = bowl.make_env()
    rows = []
    temp = bowl.OUT / ("synchronized-tuned.mp4" if args.tuned else "synchronized.mp4")
    ff = None
    try:
        if args.movie:
            ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo",
                "-vcodec", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W+536*args.tuned}x{H}", "-r", str(FPS),
                "-i", "-", "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "17",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(temp)], stdin=subprocess.PIPE)
        for row in report["rows"]:
            i = row["trial"]
            pair = [replay(env, starts[i], inkling.replay(i), inkling.bowl()[i], args.movie),
                    replay(env, starts[i], actions[str(i)], row, args.movie)]
            rows.append(dict(trial=i, inkling=pair[0]["metrics"], versal=pair[1]["metrics"]))
            if args.tuned:
                pair.append(replay(env, starts[i], extra[str(i)], tuned["rows"][i], args.movie))
                rows[-1]["tuned"] = pair[-1]["metrics"]
                rows[-1]["contact_snapshots"] = {
                    name: item["contacts"] for name, item in zip(("inkling", "versal", "tuned"), pair)
                }
            print(rows[-1], flush=True)
            if ff:
                limit = max(item["metrics"]["steps"] for item in pair)
                for t in range(limit + 1):
                    pixels = frame(i, pair, t)
                    for _ in range(15 if t == 0 else 27 if t == limit else 1):
                        ff.stdin.write(pixels)
    finally:
        env.close()
        if ff:
            ff.stdin.close()
            if ff.wait() != 0:
                raise RuntimeError("Video encoding failed")
    if args.movie:
        temp.replace(OUT / ("tuned-comparison.mp4" if args.tuned else "versal-vs-inkling.mp4"))
    output = OUT / ("tuned-replay.json" if args.tuned else "versal-replay.json")
    output.write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    main()
