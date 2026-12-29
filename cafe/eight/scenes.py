"""Phase 8 adds six fixtures only. Original MuJoCo dynamics, task and scoring."""
from adapt import scenes as a
from four.scenes import Case
CASES=a.CASES+(
 Case('B6','bottle','Green',-74,-204,30,167,16,48,260,(.19,.65,.39)),
 Case('B7','bottle','Violet',71,-178,32,185,18,51,420,(.48,.30,.77)),
 Case('B8','bottle','Bronze',-55,-149,34,148,19,43,320,(.83,.48,.18)),
 Case('C6','coffee','Lilac',-85,-222,34,89,0,0,115,(.62,.4,.78)),
 Case('C7','coffee','Teal',68,-138,36,97,0,0,125,(.12,.65,.62)),
 Case('C8','coffee','Rose',-49,-175,35,86,0,0,137,(.77,.34,.52)))
def spawn(i,render=True):
    if i<12:return a.spawn(i,render)
    old=a.base.CASES
    try:
        a.base.CASES=CASES
        return a.base.spawn(i,render)
    finally:a.base.CASES=old
