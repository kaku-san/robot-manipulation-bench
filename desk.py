"""Don't touch my coffee. Three tabletop scenes, with a real MuJoCo contact solver.

The included baselines are scripts. They use positions from the simulator directly.
No neural network, camera interpretation or Versal inference happens here.
"""
import argparse
from pathlib import Path

import mujoco as mj
import numpy as np

# Cube y, cup x, cup y. All distances are in meters, measured from desk center.
LAYOUTS = {"easy": (0, -.21, .16), "shifted": (.12, -.21, -.14), "cup": (0, -.226, 0)}
STRATEGIES = ("fixed", "align", "detour")
SCENE = """
<mujoco>
  <option timestep=".002" integrator="implicitfast"/>
  <visual>
    <global offwidth="640" offheight="360"/>
    <headlight ambient=".38 .38 .38" diffuse=".27 .27 .27"/>
  </visual>
  <default><geom friction=".52 .003 .0001" condim="4" solref=".008 1"/></default>
  <worldbody>
    <camera name="overhead" pos="0 0 1" quat="1 0 0 0" projection="orthographic" fovy=".54"/>
    <light pos="-.45 .35 1" dir=".45 -.35 -1" diffuse=".32 .32 .32"/>
    <geom type="box" size=".50 .28 .03" pos="0 0 -.03" rgba=".81 .78 .71 1"/>
    <site type="box" pos=".17 0 .0001" size=".065 .18 .0001" rgba=".18 .64 .46 1"/>
    <body name="paddle" pos="-.28 0 .034">
      <joint name="x" type="slide" axis="1 0 0"/>
      <joint name="y" type="slide" axis="0 1 0"/>
      <geom type="box" size=".012 .033 .031" mass=".25" rgba=".06 .34 .78 1"/>
    </body>
    <body name="cube" pos="-.14 0 .03">
      <freejoint name="block"/>
      <geom type="box" size=".03 .03 .03" mass=".09" rgba=".97 .34 .045 1"/>
    </body>
    <body name="cup" pos="0 0 .032">
      <freejoint name="coffee"/>
      <geom name="mug" type="cylinder" size=".021 .032" mass=".12" rgba=".98 .98 1 1"/>
      <site type="cylinder" pos="0 0 .032" size=".016 .0002" rgba=".26 .10 .04 1"/>
    </body>
  </worldbody>
  <actuator>
    <position joint="x" kp="900" kv="30"/>
    <position joint="y" kp="900" kv="30"/>
  </actuator>
</mujoco>
"""


class Desk:
    def __init__(self, layout):
        y, cx, cy = LAYOUTS[layout]
        self.model = mj.MjModel.from_xml_string(SCENE)
        self.data = mj.MjData(self.model)
        self.data.joint("block").qpos[1] = y
        self.data.joint("coffee").qpos[:2] = self.cup_start = np.array([cx, cy])
        mj.mj_forward(self.model, self.data)
        self.cup_geom = self.model.geom("mug").id
        self.movers = [self.model.body(k).geomadr[0] for k in ("cube", "paddle")]
        self.cup_contact = False
        self.peak = 0.
        self.steps = 0
        self.on_frame = self.renderer = None

    def state(self):
        return {k: tuple(map(float, self.data.body(k).xpos[:2])) for k in ("paddle", "cube", "cup")}

    def render(self):
        """Top-down RGB. The frame spans 0.96 m by 0.54 m, with +y up."""
        if self.renderer is None:
            self.renderer = mj.Renderer(self.model, 360, 640)
        self.renderer.update_scene(self.data, camera="overhead")
        return self.renderer.render()

    def close(self):
        if self.renderer is not None:
            self.renderer.close()
            self.renderer = None

    def _step(self):
        mj.mj_step(self.model, self.data)
        self.steps += 1
        for pair in self.data.contact.geom:
            if self.cup_geom in pair and any(g in pair for g in self.movers):
                self.cup_contact = True
        self.peak = max(self.peak, np.linalg.norm(self.data.body("cup").xpos[:2] - self.cup_start))
        if self.on_frame and self.steps % 20 == 0:
            self.on_frame(self)

    def move(self, x, y):
        """Drive the paddle toward an absolute waypoint, at most 25 cm/s."""
        if not np.isfinite([x, y]).all():
            raise ValueError("Both waypoint coordinates must be finite")
        start = self.data.ctrl.copy()
        end = np.clip([x, y], [-.33, -.21], [.33, .21]) + [.28, 0]
        count = max(1, int(np.ceil(np.linalg.norm(end - start) / (.25 * self.model.opt.timestep))))
        for target in np.linspace(start, end, count + 1)[1:]:
            self.data.ctrl[:] = target
            self._step()
        for _ in range(50):  # Briefly settle before changing direction.
            self._step()

    def finish(self):
        for _ in range(250):
            self._step()
        x, y = self.state()["cube"]
        # The whole footprint of the cube must fit inside the green stripe.
        radius = .03 * np.abs(self.data.body("cube").xmat.reshape(3, 3)[:2]).sum(axis=1)
        goal = bool(abs(x - .17) + radius[0] <= .065 and abs(y) + radius[1] <= .18)
        return dict(in_goal=goal, cup_contact=self.cup_contact, cup_shift_mm=round(float(self.peak)*1000, 2),
                    success=bool(goal and not self.cup_contact and self.peak < .005),
                    seconds=round(self.data.time, 3))


def plan(name, state):
    """Compare replay, adapting to cube placement, and avoiding an obstacle."""
    if name not in STRATEGIES:
        raise ValueError(name)
    if name == "fixed":
        return [(.128, 0)]
    x, y = state["cube"]
    cx, cy = state["cup"]
    px, _ = state["paddle"]
    if name == "detour" and px < cx < x and abs(cy - y) < .06:
        return [(px, .10), (x - .048, .10), (x - .048, y), (.128, y)]
    return [(px, y), (.128, y)]


def run(layout, strategy, capture=False):
    d = Desk(layout)
    frames = []
    try:
        if capture:
            d.on_frame = lambda desk: frames.append(desk.render())
            d.on_frame(d)
        for waypoint in plan(strategy, d.state()):
            d.move(*waypoint)
        return d.finish(), frames
    finally:
        d.close()


def movie(clips):
    import cv2
    path = Path("runs/desk.mp4")
    path.parent.mkdir(exist_ok=True)
    out = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 25, (1280, 520))
    if not out.isOpened():
        raise RuntimeError("Could not initialize MP4 writer")
    try:
        for title, left, right in clips:
            length = max(len(frames) for _, _, frames in (left, right))
            for t in range(-15, length + 28):
                canvas = np.full((520, 1280, 3), [22, 39, 42], np.uint8)
                def label(text, x, y, scale=.62, color=(234, 240, 232)):
                    cv2.putText(canvas, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, scale, color, 1, cv2.LINE_AA)
                label("DON'T TOUCH MY COFFEE    /    " + title, 26, 36, .78)
                label("SCRIPTED  /  MuJoCo", 1036, 35, .57, (130, 223, 200))
                for offset, (name, result, frames) in zip((0, 640), (left, right)):
                    label(name, offset + 26, 78, .70)
                    canvas[99:459, offset:offset+640] = frames[max(0, min(t, len(frames)-1))]
                    if t >= len(frames) - 1:
                        label("PASS" if result["success"] else "FAIL", offset + 524, 78, .70,
                              (130, 223, 200) if result["success"] else (255, 163, 104))
                canvas[99:459, 638:642] = [22, 39, 42]
                label("Push the orange cube into the green zone. Leave the cup untouched.", 26, 497, .69)
                out.write(cv2.cvtColor(canvas, cv2.COLOR_RGB2BGR))
    finally:
        out.release()
    print("Video:", path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", action="store_true", help="also render the comparison to runs/desk.mp4")
    args = parser.parse_args()
    print("Don't touch my coffee | Scripted MuJoCo exercise | No Versal inference")
    clips = []
    for layout, title, pair in (("easy", "01   Clear path", ("fixed", "align")),
                                ("shifted", "02   Cube moved 12 cm", ("fixed", "align")),
                                ("cup", "03   Cup in the way", ("align", "detour"))):
        clip = [title]
        for name in STRATEGIES:
            result, frames = run(layout, name, args.video and name in pair)
            print(f"{layout:8} {name:7}", result)
            if name in pair:
                clip.append(({"fixed": "Replay the original push", "align": "Line up with the cube",
                              "detour": "Go around the cup"}[name], result, frames))
        if args.video:
            clips.append(clip)
    if args.video:
        movie(clips)
