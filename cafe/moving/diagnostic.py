"""Optional local control. Run only fixed routine A with the new solver and the table drive on or off."""
import io
from unittest.mock import patch
import numpy as np
from . import environment
from .race import test
from .bridge import Mail
from .report import table,ITEMS,DEST

def run():
    records=[]
    traces={}
    mail=Mail()
    for i,case in enumerate(ITEMS):
        for moving in [False,True]:
            with patch.object(environment,'drive',environment.drive if moving else lambda i,t:(0.,0.)):
                test('A',i,mail,n=240)
            r,data=mail.results[-1]
            name=('slide' if moving else 'still')+'_'+case
            with np.load(io.BytesIO(data),allow_pickle=False) as f:
                traces[name+'_trace']=trace=f['trace']
                traces[name+'_actions']=f['actions']
            assert (np.ptp(trace[:,-1])>1)==moving
            k=r['primary']['first_close']-1
            records.append(dict(case=case,moving=int(moving),**r['primary'],
                gap_mm=round(float(np.linalg.norm(trace[k,4:6]-trace[k,7:9])),1),
                initial=r['initial'],late_ticks=r['late_ticks']))
        assert records[-2]['initial']==records[-1]['initial']
    DEST.mkdir(exist_ok=True)
    table("motion-control.csv",records)
    np.savez_compressed(DEST/'motion-control.npz',**traces)
    print("FIXED ROUTINE",[(mode,sum(r['clean'] for r in records if r['moving']==mode)) for mode in [0,1]])
if __name__=='__main__':run()
