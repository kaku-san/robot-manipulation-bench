"""Exercise every interface in a short unscored run, using a dummy policy."""
from .race import test
from .schedule import lane,group
from .bridge import Mail,validate
from concurrent.futures import ThreadPoolExecutor
import numpy as np, json,io
class Dummy:
    name='stub';pi=True
    def inputs(self,*a):return 0
    def predict(self,*a):return np.zeros((10,7)),.00001
def run():
    mail=Mail()
    with ThreadPoolExecutor(max_workers=1) as queue:
        d=Dummy();d.queue=queue
        for code in ['L','A','P0','P1','P2','P3','P6','P7']:
            if code=='P7':mail.paired[0,'fixed']=2
            test(code,0,mail,None if len(code)==1 else d,n=9,law='fixed' if group(code) in (2,3,4,5,7) else 'control')
            r,s=mail.results[-1]
            with np.load(io.BytesIO(s)) as q:
                assert json.loads(q['report'].item())['code']==code
            if code=='P7':assert r['script_applied'] and r['script_at']==2 and r['decision_count']==0
            print('validated',code)
if __name__=='__main__':run()
