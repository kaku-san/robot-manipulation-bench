"""Confirm shoulder grasp against the profile-based candidate, including brief requests."""
from .local import CTRL, test, OUT, write
from concurrent.futures import ProcessPoolExecutor
def check(arg):
    CTRL['D-shoulder']=(4,'shoulder')
    return test(arg)
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        rows=[]
        for r in pool.map(check,[(i,l,'D-shoulder',pulse)for i in range(3) for l in ('adaptive','fixed') for pulse in (0,1)]):
            print(r,flush=True)
            rows.append(r)
        write(OUT/'confirmation.csv',rows)
