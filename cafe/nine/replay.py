"""Re-render three pairs. Abort on any mismatch with recorded actions and outcomes."""

import argparse
import csv
import json
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw, ImageFont
from . import run

PICKS = [
    (
        38,
        "A controlled release",
        "Both bottles land. Only the learned rule clears the hand under control.",
    ),
    (
        20,
        "A second touch",
        "Both cups land upright. The learned rule lets the fingers touch the cup again.",
    ),
    (
        108,
        "A failed carry",
        "Both lose the cup. The baseline loses 15 beads. The other cup keeps its contents.",
    ),
]
ARMS = ["local", "skills"]


def record(index, arm, reference):
    frames = []
    original = run.rgbd

    def capture(env):
        rgb, d = original(env)
        frames.append(Image.fromarray(rgb.copy()))
        return rgb, d

    run.rgbd = capture
    try:
        result = run.trial(index, arm)
    finally:
        run.rgbd = original
    for field in [
        "actions",
        "steps",
        "initial",
        "image",
        "clean20",
        "strict",
        "recontact",
        "spill",
    ]:
        if str(result[field]) != str(reference[field]):
            raise ValueError((arm, index, field, "replay mismatch"))
    return frames, result


def font(size, bold=False):
    name = "Arial" + (" Bold" if bold else "") + ".ttf"
    path = Path("/System/Library/Fonts/Supplemental") / name
    if path.exists():
        return ImageFont.truetype(str(path), size)
    return ImageFont.load_default(size)


def phase(r, tick):
    if tick >= r["steps"]:
        if r["strict"]:
            return "Verified release"
        if r["recontact"]:
            return "Touched again"
        if r["clean20"]:
            return "Landed without verified release"
        return "Lost grip" if "lost_grip" in r["events"] else "Incomplete"
    events = r["events"]
    names = {
        "close_requested": "Closing fingers",
        "verified": "Testing hold",
        "hold_passed": "Carrying",
        "place_requested": "Lowering",
        "release": "Opening fingers",
        "clearance_verified": "Hand clear",
        "lost_lowering": "Contact lost",
        "lost_grip": "Grip lost",
        "rescan": "Looking again",
        "retry_started": "Retry",
    }
    return max(
        [(v, names[k]) for k, v in events.items() if v <= tick and k in names]
        + [(0, "Approaching")]
    )[1]


def movie(out, refs):
    out.mkdir(exist_ok=True, parents=True)
    sizes = [font(18, True), font(32, True), font(21), font(22, True), font(17)]
    ff = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1000x730",
        "-r",
        "10",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-preset",
        "fast",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(out / "replay.mp4"),
    ]
    ink = "#152F28"
    sea = "#00644B"
    with subprocess.Popen(ff, stdin=subprocess.PIPE) as proc:
        for n, (i, title, sub) in enumerate(PICKS, 1):
            pair = [record(i, arm, refs[i, arm]) for arm in ARMS]
            scene = pair[0][1]["scene"]
            print("Matched both action streams", scene, flush=True)
            length = max(len(a) for a, r in pair)
            for j in range(length + 19):
                tick = min(j, length) * 2
                im = Image.new("RGB", (1000, 730), "#F9F8F4")
                draw = ImageDraw.Draw(im)
                draw.text(
                    (30, 15),
                    f"PHASE 9    /    {n} OF 3    /    {scene}     +     MUJOCO",
                    fill=sea,
                    font=sizes[0],
                )
                draw.text(
                    (970, 14),
                    f"{tick / 20:04.1f} s",
                    fill=ink,
                    font=sizes[3],
                    anchor="ra",
                )
                draw.text((30, 40), title, fill=ink, font=sizes[1])
                draw.text((30, 84), sub, fill=ink, font=sizes[2])
                for k, (frames, r) in enumerate(pair):
                    x = 30 + 480 * k
                    draw.text(
                        (x, 130),
                        [
                            "Phase 8   /   Local controller",
                            "Phase 9   /   Public demonstrations",
                        ][k],
                        fill=ink,
                        font=sizes[3],
                    )
                    im.paste(
                        frames[min(j, len(frames) - 1)].resize(
                            (460, 460), Image.Resampling.LANCZOS
                        ),
                        (x, 168),
                    )
                    end = tick >= r["steps"]
                    color = "#A24824" if end and not r["strict"] else sea
                    draw.text((x, 642), phase(r, tick), fill=color, font=sizes[3])
                    draw.rectangle((x, 681, x + 460, 686), fill="#DBE0DC")
                    draw.rectangle(
                        (x, 681, x + 460 * min(tick, r["steps"]) / 400, 686), fill=color
                    )
                    draw.text(
                        (x, 697),
                        "Trial ended  /  last view held"
                        if end
                        else "10 camera frames per simulated second",
                        fill="#465D56",
                        font=sizes[4],
                    )
                proc.stdin.write(im.tobytes())
            if n == 1:
                im.save(out / "preview.jpg", quality=90)
        proc.stdin.close()
    if proc.returncode:
        raise RuntimeError("ffmpeg failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path)
    parser.add_argument("--output", default=run.OUT, type=Path)
    opt = parser.parse_args()
    if opt.raw:
        refs = {
            (i, a): json.loads((opt.raw / a / ("%03d.json" % i)).read_text())
            for i, _, _ in PICKS
            for a in ARMS
        }
    else:
        with (run.OUT / "trials.csv").open() as f:
            refs = {(int(r["index"]), r["arm"]): r for r in csv.DictReader(f)}
    movie(opt.output, refs)
