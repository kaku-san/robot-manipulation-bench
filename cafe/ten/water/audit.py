"""Keep failed controls visible and separate from the robot score."""
import numpy as np
from ten.audit import R, read
from ten.compare import write
from pathlib import Path

def audit():
    rows=read(R/'results/water.csv')
    assert len(rows)==22
    tests={r['label']+'-'+r['fill']:r for r in rows}
    assert len(tests)==22
    assert int(tests['still-regular']['lost'])==0
    assert int(tests['pour-regular']['lost'])>0
    invalid={'023'}  # Initial high-fill C11 test lost a particle before the cup moved.
    for k,r in tests.items():
        f=R/'water'/('water-'+k+'.npz')
        trace=np.load(f,allow_pickle=False)
        escaped=trace['escaped']
        assert np.all((trace['mm'][:,:,0]==-999).sum(axis=1)==escaped)
        assert int(escaped[-1])==int(r['lost']) and np.all(np.diff(escaped)>=0)
        r['before_motion']=int(escaped[0])
        if r['fill']=='high' and (escaped[0] or (k.startswith('rest') and escaped[-1])):
            invalid.add(r['label'].split('-')[-2])
    for k,r in tests.items():
        if r['fill']=='high' and r['label'].split('-')[-2] in invalid:r['status']='invalid'
        elif k.startswith(('rest','still','pour')):r['status']='control'
        elif int(r['before_motion']):r['status']='invalid'
        else:r['status']='diagnostic'
    write(R/'results/water.csv',rows)
    print('Exclude high-fill geometry:',sorted(invalid))
if __name__=='__main__':audit()
