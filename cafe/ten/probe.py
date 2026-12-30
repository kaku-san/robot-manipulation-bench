import sys
from pathlib import Path
from .film import record
from litchi.height_check import Moving, move
from nine.fixtures import CASES
if __name__=='__main__':
    Moving.step=move
    for i in map(int,sys.argv[1:]):
        r=record(i,'local',Path('../work/ten'),f'cpu{i}')
        print(i,CASES[i].height,r['scene'],r['grasp'],r['strict'],r['frames'],r['events'],flush=True)
