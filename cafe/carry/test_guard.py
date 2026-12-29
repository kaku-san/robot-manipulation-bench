"""Run on CPU. No policies, network or simulator needed."""
import unittest
import numpy as np
from .guard import Guard
from .schedule import schedule
from land.schedule import schedule as previous
from tracking.control import TOP

class TestCarry(unittest.TestCase):
    def setUp(self):
        g=self.g=Guard('fixed',('shoulder','balanced','decel','centered'))
        g.dest=np.array([[-260.,54.],[306.,312.]])
        g.h=94.;g.radius=32.;g.state='carry';g.verified=True
        g.start_span=g.span=68.;g.anchor=np.array([0.,-150.,106.])
        g.start_ref=g.reference=800.;g.held=40;g.begin=0;g.ready=True
        g.stage=-1;g.bad=g.clear=0;g.low=67.;g.pads=(906.,906.)
        g.normal=[3.,3.]
    def tick(self,t,p=None,width=68):
        g=self.g
        g.last_surface=t
        return g.apply(t,np.array([0.,.2,0.,0.,0.,0.,-1.]),
           g.anchor.copy() if p is None else np.array(p),TOP,width,True)
    def test_same(self):
        self.assertEqual(list(previous()),list(schedule()))
        self.assertEqual(len(list(schedule())),120)
    def test_ramp(self):
        g=self.g
        self.assertAlmostEqual(g.band(),56.4)
        g.h=160
        self.assertEqual(g.band(),134)
        v=[self.tick(i)[0][1] for i in range(32)]
        self.assertTrue(0<v[0]<.01 and .31<v[-1]<.33)
        self.assertTrue(max(np.diff(v))<=.027001)
        self.assertEqual(g.target,4.5)
    def test_no_carry_without_contact(self):
        for i in range(18):self.tick(i)
        self.g.pads=(906.,None)
        self.assertTrue(np.allclose(self.tick(18)[0][:2],0))
        self.assertFalse(self.g.pending)
        self.assertTrue(self.g.brake)
        self.tick(19)
        self.assertEqual(self.tick(20)[1],'lost_grip')
    def test_bounded_shift(self):
        g=self.g
        for i in range(18):self.tick(i)
        g.pads=(901.,901.)
        self.tick(18)
        a,m=self.tick(19)
        self.assertEqual(m,'slip_brake')
        self.assertTrue(.01<a[1]<.38)
        for t in range(20,36):self.tick(t)
        self.assertEqual(g.resets,1)
        self.assertFalse(g.brake)
        g.pads=(890.,890.)
        for t in range(36,61):self.tick(t)
        self.assertEqual(g.resets,1)
        self.assertTrue(g.brake)
    def test_withdrawal(self):
        g=self.g
        for i in range(2):self.tick(i,[0.,132.,106.])
        self.assertEqual(g.state,'set_down')
        for i in range(2,14):self.tick(i,[0.,132.,72.])
        self.assertEqual(g.state,'release')
        g.pads=(None,None)
        for i in range(14,19):self.tick(i,[0.,132.,72.],77)
        self.assertEqual(g.state,'release')
        for i in range(19,22):self.tick(i,[0.,132.,72.],79.6)
        self.assertEqual(g.state,'withdraw')
        self.tick(22,[0.,132.,72.],79.6)
        self.assertEqual(g.target,-5.)
    def test_reject_suspended_stall(self):
        for i in range(2):self.tick(i,[0.,132.,106.])
        for i in range(2,22):self.tick(i,[0.,132.,85.])
        self.assertEqual(self.g.state,'set_down')

if __name__=='__main__':unittest.main()
