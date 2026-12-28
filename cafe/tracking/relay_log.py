"""Export attempted inputs and separate application by the simulator from HTTP acceptance."""
from .report import DEFAULT,OUT,table
from moving.bridge import validate
import argparse, json,re
from pathlib import Path
import numpy as np

def export(source,folder):
    names={int(r['order']):key for key,a in json.loads((folder/'player.json').read_text())['clips'].items() for r in [a['row']]}
    actions=json.loads((folder/'actions.json').read_text())
    used={a['key']:a['command'] for seq in actions.values() for a in seq}
    records=[]
    for role in ('hand','supervise'):
        events=sorted((source/role).glob('*send-*.json'))
        for event in events:
            assert re.fullmatch(r'(accepted-|late-)?send-[a-f0-9]{20}\.json',event.name)
            data=json.loads(event.read_bytes())
            q=data['key'];command=data['command'];trial=data['trial']
            if trial not in names:continue
            assert re.fullmatch('[a-f0-9]{20}',q)
            validate(role,command)
            with np.load(source/role/(q+'.npz'),allow_pickle=False) as v:
                meta=json.loads(v['meta'].item())
            assert meta['key']==q and meta['trial']==trial and meta['role']==role
            accepted=event.name.startswith('accepted-')
            if accepted and q in used:assert command==used[q]
            records.append(dict(order=trial,trial=names[trial],key=q,observed_tick=meta['step'],
                applied=int(accepted and q in used),receipt='accepted' if accepted else
                'late_or_invalid' if event.name.startswith('late-') else 'pending',
                command=json.dumps(command,ensure_ascii=False,separators=(',',':'))))
    assert sorted(used)==sorted(a['key'] for a in records if a['applied'])
    table(folder/'relay.csv',sorted(records,key=lambda a:(a['order'],a['observed_tick'])))
    print(len(records),'submitted,',len(used),'used')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,default=DEFAULT)
    p.add_argument('--folder',type=Path,default=OUT)
    args=p.parse_args()
    export(args.source,args.folder)
