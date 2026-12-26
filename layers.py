"""Run one change at a time on the three scripted desk scenes. No model or GPU needed."""
import csv
from pathlib import Path

import mujoco as mj

from desk import Desk, LAYOUTS, SCENE, plan


CASES = {
    0: "Baseline with a detour when needed",
    1: "Wider paddle (44 mm instead of 24 mm)",
    2: "Limit each actuator to 0.30 N",
    4: "Update targets every 200 ms instead of 2 ms",
    5: "Push straight without planning a detour",
    6: "Estimate the cube 4 cm above its true position",
    10: "Slippery desk (friction 0.05 instead of 0.52)",
}


class SlowTargets(Desk):
    """Hold each position command for 100 physics steps. Physics still runs at 500 Hz."""
    def _step(self):
        if self.steps % 100 == 0:
            self.held = self.data.ctrl.copy()
        requested = self.data.ctrl.copy()
        self.data.ctrl[:] = self.held
        super()._step()
        self.data.ctrl[:] = requested


def trial(layer, layout):
    d = (SlowTargets if layer == 4 else Desk)(layout)
    if layer == 1:
        # Recompile so collision bounds grow with the paddle. Keep the same mass and pose.
        spec = mj.MjSpec.from_string(SCENE)
        spec.body("paddle").geoms[0].size[0] = .022
        qpos = d.data.qpos.copy()
        d.model = spec.compile()
        d.data = mj.MjData(d.model)
        d.data.qpos[:] = qpos
        mj.mj_forward(d.model, d.data)
    elif layer == 2:
        d.model.actuator_forcelimited[:] = True
        d.model.actuator_forcerange[:] = [-.30, .30]
    elif layer == 10:
        # Give the tabletop priority so higher cube friction does not override it.
        table = d.model.body("world").geomadr[0]
        d.model.geom_priority[table] = 1
        d.model.geom_friction[table, 0] = .05

    estimate = d.state()
    if layer == 6:
        x, y = estimate["cube"]
        estimate["cube"] = (x, y + .04)  # Fixed sensor bias. The actual cube stays put.
    if layer == 5:
        # Take the shortest straight push once aligned, even if the cup blocks it.
        y = estimate["cube"][1]
        path = [(.128, y)]
        if estimate["paddle"][1] != y:
            path.insert(0, (estimate["paddle"][0], y))
    else:
        path = plan("detour", estimate)
    for point in path:
        d.move(*point)
    score = d.finish()
    x, y = d.state()["cube"]
    return dict(layer=layer or "baseline", change=CASES[layer], layout=layout, **score,
                cube_x_mm=round(x*1000, 1), cube_y_mm=round(y*1000, 1))


def main():
    rows = []
    print("Scripted MuJoCo trials | Same three scenes | One change per row")
    print("       Change                                         Goal   Touched cup   Passed")
    for layer, label in CASES.items():
        trials = [trial(layer, layout) for layout in LAYOUTS]
        rows.extend(trials)
        counts = [sum(r[key] for r in trials) for key in ("in_goal", "cup_contact", "success")]
        tag = f"L{layer:02}" if layer else "Base"
        print(f"{tag:6} {label:46} {counts[0]:2}/3       {counts[1]}/3        {counts[2]}/3")
    path = Path("runs/layers.csv")
    path.parent.mkdir(exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print("L11 checks the whole cube is inside the goal, no cup contact and peak cup displacement below 5 mm.")
    print(f"{len(rows)} trials written to {path}")


if __name__ == "__main__":
    main()
