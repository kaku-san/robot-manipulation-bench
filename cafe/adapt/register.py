"""Freeze scene split, endpoint rules and implementation before model evaluation."""
from pathlib import Path
from .launch import FILES
from .schedule import GROUPS,lane,group
from hashlib import sha256
import json
if __name__=='__main__':
    result=dict(files={s:sha256(Path(s).read_bytes()).hexdigest() for s in FILES},
        schedule={k:list(lane(k)) for k in GROUPS},
        trials=300,old_scenes=list(range(6)),unseen=list(range(6,12)),
        phase5_pairs=120,metrics=['clean12','clean20','verified release without retouch on tracked trials'],
        design=['mixed','neckfit','glide','hybrid'],candidates='Logged negative screen remains an experiment. No holdout tuning.',
        exclusions='Failed or late decisions count. Only missing trajectories rerun, separately logged.')
    out=Path('adapt/results/plan.json')
    if out.exists():assert result['files']==json.loads(out.read_text())['files']
    else:out.write_text(json.dumps(result,indent=1))
    print('manifest',sha256(out.read_bytes()).hexdigest())
