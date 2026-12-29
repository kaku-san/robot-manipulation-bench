"""Inspect which instructions actually reached the controller and when."""
from .audit import read,write,OUT
from .metrics import pairs,get,key
from .plan import SCRIPT
import json,collections
def run():
    rs=read(OUT/'trials.csv')
    scripts=read(OUT/'script_pairs.csv')
    decisions=collections.defaultdict(list)
    for d in read(OUT/'decisions.csv'):decisions[d['run']].append(d)
    lookup={r['run']:r for r in rs}
    details=[]
    for a in scripts:
        live=lookup[a['live']];script=lookup[a['script']]
        chain=decisions[live['run']]
        first=json.loads(chain[0]['decision']) if chain else {}
        assert len(chain)==int(live['commands'])
        details.append(dict(**a,pace=first.get('pace'),directive=first.get('grip'),
            exact=int(bool(int(a['both']) and len(chain)==1 and first==SCRIPT)),
            same_text=int(first.get('instruction')==SCRIPT['instruction']),
            before_close=live['first_before_close'],frame_age_ms=chain[0]['frame_age_ms'] if chain else None,
            load_feedback=live['decisions_with_weight'],agent_commands=len(chain)))
    write(OUT/'instructions.csv',details)
    out=[]
    for label,subset in [('assigned',details),('both applied',get(details,both=1)),('identical instruction and pace',get(details,exact=1)),
                         ('different instruction or pace',[d for d in details if int(d['both']) and not d['exact']]),
                         ('unmatched',get(details,both=0))]:
        for field in ('clean20','strict','clean12','lift'):
            out.append(dict(subset=label,metric=field,**pairs(subset,'live_'+field,'script_'+field)))
    write(OUT/'instruction_breakdown.csv',out)
    print(*get(out,metric='clean20'),sep='\n')
if __name__=='__main__':run()
