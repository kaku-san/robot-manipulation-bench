"""Deterministic safety, memory and counterbalancing checks. No model calls."""
import unittest
from collections import Counter
import numpy as np
from tracking.control import TOP
from .guard import Guard,GRACE
from .schedule import schedule

class TestLanding(unittest.TestCase):
    def setUp(self):
        g=self.g=Guard()
        g.dest=np.array([[-260.,54.],[306.,312.]])
        g.h=94.;g.radius=32.;g.state='carry';g.verified=True
        g.span=68.;g.anchor=np.array([0.,-150.,106.])
        g.reference=800.;g.held=40;g.begin=0;g.ready=True
        g.stage=-1;g.bad=g.clear=0;g.low=67.;g.pads=(906.,906.)
        g.normal=[3.,3.]
    def tick(self,t,grip=None,land=False):
        g=self.g
        g.last_surface=t;g.live_request=grip is not None
        return g.apply(t,np.array([0.,.2,0.,0.,0.,0.,1. if grip is None else grip]),
            np.array([0.,132.,106.]) if land else g.anchor,TOP,68.,True)
    def test_grace(self):
        self.tick(0,-1)
        for i in range(1,9):
            self.tick(i)
            self.assertTrue(self.g.coast)
        self.tick(9)
        self.assertFalse(self.g.pending)
        self.assertEqual(GRACE/20,.4)
    def test_cancel(self):
        self.tick(0,-1);self.tick(1,1)
        self.assertFalse(self.g.pending)
        self.tick(2,-1);self.g.new_plan=True;self.tick(3)
        self.assertFalse(self.g.pending)
        self.tick(4,-1);self.g.pads=(None,906.);self.tick(5)
        self.assertFalse(self.g.pending)
        self.assertTrue(self.g.brake)
    def test_zone(self):
        self.tick(0,-1)
        self.assertEqual(self.tick(1,land=True)[1],'transport')
        self.assertEqual(self.tick(2,land=True)[1],'lower')
        self.assertEqual(self.g.state,'set_down')
    def test_no_request(self):
        for i in range(12):self.tick(i,1,True)
        self.assertEqual(self.g.state,'carry')
        self.g.frame_tick=20
        self.assertIsNone(self.g.select_goal(self.g.anchor))
        self.assertFalse(self.g.landing(np.array([0.,132.,106.])))
    def test_surface(self):
        g=self.g;g.dest=None
        rgb=np.zeros((80,80,3),np.uint8);rgb[:,:,2]=155
        p=np.zeros_like(rgb,float)
        p[:,:,:2]=np.indices((80,80)).transpose(1,2,0)*5.
        g.surface(rgb,p)
        old=g.dest.copy()
        g.frame_tick=20;g.surface(rgb,p+[10.,0.,0.])
        self.assertTrue(np.allclose(g.dest,old+[2.5,0.]))
        g.frame_tick=24;g.surface(rgb*0,p)
        self.assertEqual(g.last_surface,20)
    def test_effort(self):
        g=self.g
        g.drop=4.;g.change=1.
        self.assertGreater(g.effort('transport',True),3.3)
        g.law='fixed';self.assertEqual(g.effort('transport',True),3.3)
        g.h=122.;self.assertEqual(g.effort('transport',True),4.5)
        g.state='release';g.since=1
        for i in range(1,10):
            g.frame_tick=i
            self.assertEqual(g.effort('release',False),-5. if i<=8 else None)
        with self.assertRaises(ValueError):Guard('random')
    def test_schedule(self):
        rows=list(schedule())
        self.assertEqual(len(rows),len(set(rows)))
        self.assertEqual(Counter(a[2] for a in rows),dict(control=36,adaptive=42,fixed=42))
        pairs=[(a,b) for a,b,c in rows if c=='fixed']
        self.assertEqual(pairs,[(a,b) for a,b,c in rows if c=='adaptive'])
        self.assertEqual(sum(i%2==0 and r[2]=='fixed' for i,r in enumerate(rows)),21)

if __name__=='__main__':unittest.main()
