"""Adapt the disposable worker's robosuite 1.4 bindings to MuJoCo 4.1."""
from importlib.util import find_spec
from pathlib import Path
import re
root = Path(find_spec('robosuite').origin).parent
p = root / 'controllers/base_controller.py'
s = p.read_text()
assert s.count('mass_matrix, self.sim.data.qM')==1
p.write_text(s.replace('mass_matrix, self.sim.data.qM','self.sim.data._data, mass_matrix'))
p = root / 'utils/binding_utils.py'
s, n = re.subn(r'mujoco.mjtJoint.mjJNT_[A-Z]+',r'int(\g<0>)',p.read_text())
assert n == 8
p.write_text(s)
