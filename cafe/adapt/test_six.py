from .schedule import GROUPS,group,lane,role
from .scenes import CASES
from .guard import Guard
from .plan import request
from .bridge import validate
from collections import Counter
from pathlib import Path
import unittest,csv,numpy as np

class Adapt(unittest.TestCase):
    def test_schedule(self):
        allruns=[row for k in GROUPS for row in lane(k)]
        self.assertEqual(len(set(allruns)),300)
        for i in range(12):
            self.assertEqual(Counter(group(c) for c,s,l in allruns if s==i),{0:3,1:3,2:6,3:6,4:2,5:2,6:3})
        old={(r['controller'],r['scene'],r['arm']) for r in csv.DictReader((Path(__file__).parents[1]/'carry/results/trials.csv').read_text().splitlines())}
        self.assertEqual({(c,CASES[i].id,l) for c,i,l in allruns if i<6 and group(c)<=4},old)
    def test_load(self):
        tr=Guard();tr.state='carry';tr.held=10;tr.pads=(1.,2.)
        for i in range(6):tr.sense(i,[0.,0.,2.4])
        self.assertIsNone(tr.mass)
        tr.sense(6,[0.,0.,99.])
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
