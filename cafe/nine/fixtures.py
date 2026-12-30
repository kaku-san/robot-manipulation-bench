"""Registered moving-table distribution. Only the evaluator can import fixtures."""
import random
from dataclasses import asdict
from four.scenes import Case
from eight.scenes import CASES as ANCHORS, spawn as original
from moving import environment

SEED = 9182507

def sample(seed=SEED):
    r = random.Random(seed)
    rows = []
    used = {(s.x, s.y) for s in ANCHORS}
    for j in range(50):
        for prefix, kind in [('B','bottle'), ('C','coffee')]:
            x, y = r.randint(-125, 85), r.randint(-254, -118)
            while (x,y) in used:
                x, y = r.randint(-125, 85), r.randint(-254, -118)
            used.add((x,y))
            if kind == 'bottle':
                size = (r.randint(28,35), r.randint(125,198), r.randint(15,20),
                        r.randint(38,54), r.randint(150,550))
            else:
                size = (r.randint(34,37), r.randint(85,97), 0, 0, r.randint(110,140))
            tint = tuple(round(r.uniform(.16,.86), 3) for _ in range(3))
            rows.append(Case(f'{prefix}{j+9:02}',kind,kind.title(),x,y,*size,tint))
    # Avoid correlating direction with object type. Equal counts per direction.
    by_kind = [rows[::2],rows[1::2]]
    mixed = []
    for j in range(50):
        mixed.extend([by_kind[j%2][j],by_kind[1-j%2][j]])
    return tuple(mixed)

CASES = ANCHORS + sample()
def spawn(i):
    if i < len(ANCHORS):
        return original(i)
    prev = environment.CASES
    try:
        environment.CASES = CASES
        return environment.spawn(i)
    finally:
        environment.CASES = prev

def manifest():
    return [dict(**asdict(c), index=i, period=(7.6,8.4,9.2)[(6 if i in (7,8) else i)%3],
                 sign=1 if i in (7,8) or i%2==0 else -1, split='anchor' if i<18 else 'new')
            for i,c in enumerate(CASES)]
