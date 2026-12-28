"""A two-table transfer pilot. Only --gpu-python loads a policy. Units are SI."""
import argparse
import base64
import copy
import json
import os
from pathlib import Path
import zlib
from xml.etree.ElementTree import SubElement

os.environ.setdefault("NUMBA_DISABLE_JIT", "1")
import numpy as np
from robosuite.controllers import load_controller_config
from robosuite.environments.manipulation.single_arm_env import SingleArmEnv
from robosuite.models.arenas import TableArena
from robosuite.models.tasks import ManipulationTask
from benchmark.geometry import observe, osc_action

HEIGHT, SPAN, RATE = .8, .186, 20
START = np.array([-.04, -SPAN, HEIGHT+.002])
END = np.array([-.04, SPAN, HEIGHT])
INSTRUCTIONS = {
    "bottle": "Pick up the capped green bottle and place it upright on the blue table on the right.",
    "coffee": "Pick up the cup of coffee. Keep it upright and place it on the blue table on the right without spilling.",
}
OPEN = np.array([0., 0., 0., 0., 0., 0., -1.])


def vec(v):
    return " ".join(str(float(x)) for x in v)


def body(world, name, xyz):
    obj = SubElement(world, "body", name=name, pos=vec(xyz))
    SubElement(obj, "freejoint", name=name+"_free")
    return obj


def shape(obj, name, kind, xyz, size, rgb, mass, **kwargs):
    if mass:
        SubElement(obj,"geom",type=kind,name=name+"_vis",group="1",pos=vec(xyz),size=vec(size),
                   rgba=vec((*rgb,1)),mass="0",contype="0",conaffinity="0",
                   **{k:v for k,v in kwargs.items() if k=="quat"})
    return SubElement(obj, "geom", type=kind, name=name, group="0" if mass else "1",
                      pos=vec(xyz), size=vec(size), rgba=vec((*rgb,1)),
                      mass=str(mass), friction="1.1 0.005 0.0001", **kwargs)


def ring(obj, radius, thickness, bottom, height, n, rgb, mass):
    for j in range(n):
        a = j*2*np.pi/n
        shape(obj, f"wall{j}", "box", (radius*np.cos(a),radius*np.sin(a),bottom+height/2),
              (thickness/2,(radius+thickness/2)*np.tan(np.pi/n),height/2),rgb,mass/n,
              quat=vec((np.cos(a/2),0,0,np.sin(a/2))))


def add_item(world, kind, bottle_mass, start):
    item = body(world, "item", start)
    cream = (.99,.94,.82)
    contents = []
    if kind == "bottle":
        shape(item,"glass","cylinder",(0,0,.062),(.029,.062),(.06,.46,.31),bottle_mass-.032)
        shape(item,"neck","cylinder",(0,0,.138),(.017,.014),(.05,.35,.24),.025)
        shape(item,"cap","cylinder",(0,0,.159),(.019,.007),(.96,.65,.18),.007)
        shape(item,"label","cylinder",(0,0,.055),(.0292,.02),cream,0,contype="0",conaffinity="0")
    elif kind == "coffee":
        shape(item,"cupbase","cylinder",(0,0,.003),(.034,.003),cream,.045)
        ring(item,.032,.004,.006,.077,16,cream,.075)
        # A gravity-driven granular proxy. It can leave the cup but has no fluid dynamics.
        for layer in range(4):
            for j in range(7):
                a = j*np.pi/3 + layer*.24
                r = .019 if j != 6 else 0
                name = f"drop{layer}_{j}"
                contents.append(name)
                pos = start + (r*np.cos(a),r*np.sin(a),.0155+.0185*layer)
                shape(body(world,name,pos),name,"sphere",(0,0,0),(.009,),(.32,.125,.045),.004,
                      solref=".006 1")
    else:
        raise ValueError(kind)
    return contents


class Cafe(SingleArmEnv):
    def __init__(self, kind, render=False, bottle_mass=.3, offset=(0.,0.)):
        self.kind, self.mass = kind, bottle_mass
        self.start = START + (*offset,0)
        if not .15 <= self.mass <= .6 or np.max(np.abs(offset)) > .04:
            raise ValueError("Out of range")
        super().__init__(robots="Panda", controller_configs=load_controller_config(default_controller="OSC_POSE"),
                         initialization_noise=None, use_camera_obs=False, has_renderer=False,
                         has_offscreen_renderer=render, hard_reset=False, control_freq=RATE, horizon=500)

    def _load_model(self):
        super()._load_model()
        robot = self.robots[0].robot_model
        robot.set_base_xpos(robot.base_xpos_offset["table"](.68))
        arena = TableArena(table_full_size=(.68,.33,.045),table_offset=np.array([0.,-SPAN,HEIGHT]))
        arena.set_origin([0,0,0])
        left = arena.table_body
        right = copy.deepcopy(left)
        right.set("pos",vec((0,SPAN,HEIGHT-.0225)))
        for el in right.iter():
            if el.get("name"):
                el.set("name","dest_"+el.get("name"))
        arena.worldbody.append(right)
        for tbl,rgb in ((left,".78 .60 .43 1"),(right,".27 .59 .76 1")):
            top = tbl.find("geom[@group='1']")
            top.attrib.pop("material",None)
            top.set("rgba",rgb)
        cam = arena.worldbody.find("camera[@name='agentview']")
        cam.set("pos",".54 0 1.41")
        cam.set("fovy","57")
        # Optional extension for the separate held-out café test. Original scenes use add_item.
        populate = getattr(self, "create_item", add_item)
        self.contents = populate(arena.worldbody,self.kind,self.mass,self.start)
        self.model = ManipulationTask(mujoco_arena=arena,mujoco_robots=[robot])

    def reward(self,action=None):
        return 0.  # Scored externally. No privileged state is sent to the policy.

    def xyz(self,name="item"):
        return self.sim.data.body_xpos[self.sim.model.body_name2id(name)].copy()

    def init(self):
        self.reset()
        for _ in range(16):
            obs = self.step(OPEN)[0]
        return obs

    def view(self,obs):
        obs = dict(obs)
        for name in ("agentview","robot0_eye_in_hand"):
            obs[name+"_image"] = self.sim.render(camera_name=name,height=256,width=256)
        return observe(self,obs)


class Score:
    def __init__(self,env):
        self.env = env
        self.max_rise = self.tilt = self.max_shift = 0.
        self.lost = set()
        self.stable = 0
        self.dropped = self.tipped = self.grasped = self.carried = False
        self.min_gap = 99.
        self.init_payload = self.relative()
        self.first_close = None
        self.past = env.xyz()
        self.check(0,OPEN)

    def rotation(self):
        return self.env.sim.data.body_xmat[self.env.sim.model.body_name2id("item")].reshape(3,3)

    def relative(self):
        env = self.env
        return {n:(env.xyz(n)-env.xyz())@self.rotation() for n in env.contents}

    def check(self,step,action):
        env = self.env
        p = env.xyz()
        if not np.all(np.isfinite(env.sim.data.qpos)):
            raise RuntimeError("Nonfinite physics")
        tilt = np.rad2deg(np.arccos(np.clip(self.rotation()[2,2],-1,1)))
        self.tilt = max(self.tilt,tilt)
        self.tipped |= bool(tilt>45)
        self.dropped |= bool(p[2] < HEIGHT-.035)
        self.min_gap = min(self.min_gap,np.linalg.norm(p[:2]-END[:2]))
        self.max_rise = max(self.max_rise,p[2]-HEIGHT)
        if action[-1]>0 and self.first_close is None:
            self.first_close = step
        for n,pos in self.relative().items():
            self.max_shift = max(self.max_shift,np.linalg.norm((pos-self.init_payload[n])[:2]))
            radius = np.linalg.norm(pos[:2])
            outside = radius>.037 or pos[2]<-.005 or pos[2]>.095
            if outside:
                self.lost.add(n)
        model = env.sim.model
        item = model.body_name2id("item")
        touching = set()
        for c in env.sim.data.contact[:env.sim.data.ncon]:
            a,b = c.geom1,c.geom2
            if model.geom_bodyid[a]==item or model.geom_bodyid[b]==item:
                other = b if model.geom_bodyid[a]==item else a
                touching.add(model.geom_id2name(other) or "")
        fingers = [any("finger"+str(i) in n for n in touching) for i in [1,2]]
        self.grasped |= all(fingers)
        self.carried |= bool(self.grasped and p[2]>HEIGHT+.025 and any(fingers))
        in_zone = abs(p[0])<.21 and abs(p[1]-SPAN)<.12
        settled = np.linalg.norm(p-self.past)<.0015
        self.past = p
        on_table = "dest_table_collision" in touching and abs(p[2]-HEIGHT)<.007
        released = not any("gripper" in n or "finger" in n for n in touching) and action[-1]<0
        self.stable = self.stable+1 if (self.carried and in_zone and on_table and released and settled and tilt<10) else 0
        self.step = step

    def result(self):
        placed = self.stable>=10
        return dict(item=self.env.kind,steps=self.step,grasped=bool(self.grasped),first_close=self.first_close,
                    lifted=self.carried,peak_lift_cm=round(float(self.max_rise)*100,2),
                    final_table_center_gap_cm=round(float(np.linalg.norm(self.env.xyz()[:2]-END[:2]))*100,2),
                    peak_tilt_deg=round(float(self.tilt),2),tipped=self.tipped,dropped=self.dropped,
                    lost=len(self.lost),contents=len(self.env.contents),shift_cm=round(float(self.max_shift)*100,2),
                    placed=placed,clean=placed and not(self.tipped or self.dropped or self.lost))


def run(kind,query=None,preview=None,actions=None,capture=None):
    env = Cafe(kind,render=bool(query or preview or capture))
    try:
        obs = env.init()
        score = Score(env)
        if score.lost or score.tipped or abs(env.xyz()[2]-HEIGHT)>.004:
            raise ValueError(f"Unstable initial state for {kind} {env.xyz()} {score.result()}")
        if preview:
            from PIL import Image
            preview.mkdir(exist_ok=True,parents=True)
            first = env.view(obs)
            for name in ["head","wrist"]:
                Image.fromarray(first[name]).save(preview/f"{kind}-{name}.png")
        cmds = []
        steps = 240 if query else (len(actions) if actions is not None else 40)
        for i in range(steps):
            if query:
                if i%4==0:
                    view = env.view(obs)
                    if i==0:
                        first = view["head"].copy()
                    right = query(first,view,INSTRUCTIONS[kind],42+i//4)
                cmd = osc_action(env,right,i%4)
            else:
                cmd = OPEN.copy() if actions is None else np.array(actions[i])
            if capture:
                capture(env,i)
            cmds.append(cmd)
            obs = env.step(cmd)[0]
            score.check(i+1,cmd)
            if query and (score.stable>=10 or score.dropped):
                break
        if capture:
            capture(env,len(cmds))
        result = score.result()
        if query:
            trace = base64.b64encode(zlib.compress(np.asarray(cmds,dtype="<f8").tobytes())).decode()
            for n in range(0,len(trace),700):
                print("CAFE_TRACE",kind,n//700,trace[n:n+700],flush=True)
        print("CAFE_RESULT" if query else "SCENE_CHECK" if actions is None else "REPLAY",
              json.dumps(result),flush=True)
        return result
    finally:
        env.close()


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--gpu-python",type=Path)
    group.add_argument("--preview",type=Path)
    args = ap.parse_args()
    if args.gpu_python:
        from benchmark.worker import session,CHECKPOINT
        with session(args.gpu_python,CHECKPOINT,right_only=True) as query:
            for kind in INSTRUCTIONS:
                print("Starting",kind,flush=True)
                run(kind,query=query)
    else:
        for kind in INSTRUCTIONS:
            run(kind,preview=args.preview)
