"""Freeze scene split, endpoint rules and implementation before model evaluation."""
from pathlib import Path
from .launch import FILES
from .schedule import GROUPS,lane,group
from hashlib import sha256
import json
if __name__=='__main__':
    result=dict(files={s:sha256(Path(s).read_bytes()).hexdigest() for s in FILES},
        schedule={k:list(lane(k)) for k in GROUPS},
        trials=372,phase6_pairs=300,script_pairs=72,old_scenes=list(range(6)),unseen=list(range(6,12)),
        phase5_pairs=120,metrics=['clean12','clean20','verified release without retouch on tracked trials'],
        design=['early measured load floor during hold','observed neck depth x 0.65 clipped to 24-26 mm','800 ms gated close memory','100 ms slip forecast requiring 2 of 3 signs'],
        script='On group 7 take first matching group 3 applied tick only, or tick 80 if missing, pace 1.0 PICK_PLACE. Flag unpaired trials. No scoring data.',
        candidates='Local development only on six original scenes. Unseen is the Phase 6 split retested.',
        exclusions='Failed or late decisions count. Only missing trajectories rerun, separately logged.')
    out=Path('seven/results/plan.json')
    if out.exists():assert result['files']==json.loads(out.read_text())['files']
    else:out.write_text(json.dumps(result,indent=1))
    print('manifest',sha256(out.read_bytes()).hexdigest())
