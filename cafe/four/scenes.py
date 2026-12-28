"""Six challenge scenes. This file belongs to the evaluator only. No policy reads case dimensions or poses."""
from dataclasses import dataclass,asdict
import numpy as np
from cafe import Cafe,HEIGHT,Score,shape,ring,body

@dataclass(frozen=True)
class Case:
    id: str
    kind: str
    title: str
    x: int  # starting millimeters
    y: int
    radius: float # outside
    height: float
    neck_radius: float
    neck_length: float # includes lid
    grams: int # empty if cup
    color: tuple

CASES=(
 Case('B0','bottle','Short amber bottle',-112,-230,32,119,18,39,215,(.88,.39,.09)),
 Case('B1','bottle','Tall blue bottle',35,-135,28,198,15,55,350,(.12,.30,.69)),
 Case('B2','bottle','Wide plum bottle',-88,-105,35,155,21,44,290,(.52,.18,.45)),
 Case('C0','coffee','Coral cup',54,-225,33.5,87,0,0,111,(.81,.23,.19)),
 Case('C1','coffee','Tall jade cup',-128,-149,35,94,0,0,129,(.09,.48,.43)),
 Case('C2','coffee','Wide ivory cup',24,-265,37,84,0,0,140,(.98,.87,.65)),
)
GOALS={'bottle':'Pick up the capped bottle and place it upright on the blue table on the right.',
       'coffee':'Pick up the cup of coffee. Keep it upright and place it on the blue table on the right without spilling.'}
class Variant(Cafe):
    def __init__(self,case):
        self.case=case
        super().__init__(case.kind,render=True)
    def create_item(self,world,kind,_mass,_start):
        c=self.case
        start=np.array([c.x*.001,c.y*.001,HEIGHT+.002])
        self.start=start
        item=body(world,'item',start)
        r,h,neck,L,m=[v/1000 for v in (c.radius,c.height,c.neck_radius,c.neck_length,c.grams)]
        if kind=='bottle':
            b=h-L
            shape(item,'glass','cylinder',(0,0,b/2),(r,b/2),c.color,m-.032)
            shape(item,'neck','cylinder',(0,0,b+(L-.014)/2),(neck,(L-.014)/2),c.color,.025)
            shape(item,'cap','cylinder',(0,0,h-.007),(neck+.002,.007),(.98,.78,.29),.007)
            shape(item,'label','cylinder',(0,0,.44*b),(r+.0002,.14*b),(.98,.95,.8),0,contype='0',conaffinity='0')
            return []
        shape(item,'cupbase','cylinder',(0,0,.003),(r,.003),c.color,.045)
        ring(item,r-.002,.004,.006,h-.006,16,c.color,m-.045)
        parts=[]
        # Same payload and cup-boundary test for all three cups.
        for layer in range(4):
            for j in range(7):
                a=j*np.pi/3 + layer*.24
                dist=.019 if j!=6 else 0
                name=f'drop{layer}_{j}'
                parts.append(name)
                p=start+(dist*np.cos(a),dist*np.sin(a),.0155+.0185*layer)
                shape(body(world,name,p),name,'sphere',(0,0,0),(.009,),(.32,.125,.045),.004,solref='.006 1')
        return parts
def make(i):
    c=CASES[i]
    env=Variant(c)
    env.initial_obs=env.init()
    s=Score(env)
    assert not s.lost and not s.tipped and abs(env.xyz()[2]-HEIGHT)<.004
    return env
