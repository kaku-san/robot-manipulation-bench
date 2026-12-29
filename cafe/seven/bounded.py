"""Confirm conservative grasp depth with two-signal warnings, including brief requests."""
from .local import CTRL, test, OUT, write
from concurrent.futures import ProcessPoolExecutor
def check(arg):
    CTRL['D-bounded']=(4,'bounded')
    return test(arg)
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        rows=[]
        for r in pool.map(check,[(i,l,'D-bounded',pulse)for i in range(6) for l in ('adaptive','fixed') for pulse in (0,1)]):
            print(r,flush=True)
            rows.append(r)
        write(OUT/'bounded.csv',rows)
