from .schedule import GROUPS,group,lane,role
from adapt.scenes import CASES
from .guard import Guard
from .plan import request
from .bridge import validate
from collections import Counter
from pathlib import Path
import unittest,csv,numpy as np

class Seven(unittest.TestCase):
    def test_schedule(self):
        allruns=[row for k in GROUPS for row in lane(k)]
        self.assertEqual(len(set(allruns)),372)
        for i in range(12):
            self.assertEqual(Counter(group(c) for c,s,l in allruns if s==i),{0:3,1:3,2:6,3:6,4:2,5:2,6:3,7:6})
        old={(r['controller'],r['scene'],r['arm']) for r in csv.DictReader((Path(__file__).parents[1]/'carry/results/trials.csv').read_text().splitlines())}
        self.assertEqual({(c,CASES[i].id,l) for c,i,l in allruns if i<6 and group(c)<=4},old)
    def test_load(self):
        tr=Guard();tr.state='carry';tr.held=10;tr.pads=(1.,2.)
        for i in range(4):tr.sense(i,[0.,0.,2.4])
        self.assertIsNone(tr.mass)
        tr.sense(4,[0.,0.,99.])
        self.assertAlmostEqual(tr.mass,2400/9.81)
        tr.restart(7,np.array([1.,3.,4.]),'fail')
        self.assertIsNone(tr.mass)
    def test_plan(self):
        tr=Guard();p={'grip':'PICK_PLACE','instruction':'Lift the cup.','pace':.9}
        validate('supervise',p)
        self.assertEqual(request(p,True,tr),'CLOSE')
        tr.state='carry';self.assertEqual(request(p,True,tr),'OPEN')
        with self.assertRaises(ValueError):request(p,False,tr)
        self.assertFalse(tr.landing(np.ones(3)))
    def test_weight_controls(self):
        self.assertEqual({c.grams for c in CASES[6:9]},{150,350,550})
        self.assertEqual(len({(c.x,c.y,c.height,c.radius,c.color) for c in CASES[6:9]}),1)
    def test_sensors(self):
        t=Guard()
        self.assertIsNone(t.estimate(0))
        self.assertFalse(t.landing(np.ones(3)))
        self.assertEqual(role('N6'),'supervise')
        self.assertEqual(role('L'),'')
    def test_latch(self):
        from tracking.control import TOP
        t=Guard();t.xy=np.zeros(2);t.t=t.seen=0;t.h=150
        cmd=np.zeros(7);cmd[-1]=1
        p=np.array([0.,0.,210.])
        t.align(0,cmd,p,TOP,75,True)
        self.assertEqual(t.close_until,16)
        cmd[-1]=-1
        self.assertEqual(t.align(1,cmd,p,TOP,75,True)[1],'align_z')
        self.assertEqual(t.align(2,cmd,np.r_[66,0,150],TOP,75,True)[1],'center')
        self.assertEqual(t.close_until,-1)
        for cause in ('age','veto','stale'):
            cmd[-1]=1;t.veto=False;t.t=t.seen=0
            t.align(0,cmd,p,TOP,75,True)
            cmd[-1]=-1
            j=17 if cause=='age' else 5
            if cause!='stale':t.t=t.seen=j
            t.veto=cause=='veto'
            self.assertEqual(t.align(j,cmd,p,TOP,75,True)[1],'follow')
            self.assertEqual(t.close_until,-1)
    def test_load_floor(self):
        f,a=Guard('fixed'),Guard('adaptive')
        for g in (f,a):
            g.state='carry';g.h=160;g.mass=400;g.normal=[4.5,4.5];g.target=4.5
            for _ in range(7):g.target=g.effort('still',True)
            g.state='release'
            self.assertEqual(g.effort('release',False),-5.)
        self.assertEqual(f.target,4.5)
        self.assertAlmostEqual(a.target,7.2)
    def test_order(self):
        from adapt.schedule import lane as earlier
        for k in GROUPS:
            self.assertEqual(list(lane(k))[:100],list(earlier(k)))
            self.assertEqual(len(list(lane(k))),124)
            for c,i,l in list(lane(k))[100:]:
                self.assertEqual(role(c),'')
                self.assertIn((k+'3',i,l),list(earlier(k)))
