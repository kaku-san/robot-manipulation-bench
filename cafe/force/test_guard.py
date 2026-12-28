"""Deterministic controller tests. These supply artificial readings and never count as trials."""
import unittest
from types import SimpleNamespace
import numpy as np
from tracking.test_control import cloud
from .guard import Guard, TOP, Fingers

class Decisions(unittest.TestCase):
    def setUp(self):
        self.tr=Guard()
        self.tr.observe(cloud(),0)
        self.point=np.array([30.,-150.,self.tr.band()])
        self.tr.dest=np.array([[-90.,60.],[100.,300.]])
        self.step=0
    def action(self,pads=(None,None),rise=0.,width=78.,opening=False,zone=False,active=True):
        self.tr.pads=pads
        p=self.point+[0.,300. if zone else 0.,rise]
        raw=np.array([.7,.9,.2,0.,0.,0.,-1. if opening else 1.])
        a,m=self.tr.apply(self.step,raw,p,TOP,width,active)
        self.step+=1
        return a,m
    def setup_probe(self):
        self.assertEqual(self.action()[1],'close')
        for j in range(3):a,m=self.action((870.,870.),width=62.)
        self.assertEqual(m,'test_lift')
        self.assertTrue(np.allclose(a[:2],0))
    def carry(self):
        self.setup_probe()
        for i in range(4):a,m=self.tick()
        self.assertEqual(m,'still')
        self.assertTrue(self.tr.verified)
        self.assertEqual(self.tr.held,0)
        self.assertTrue(np.allclose(a[:3],0))
    def tick(self,contact=905.,width=62.,dz=35.):
        return self.action((contact,contact),dz,width)
    def test_ramp(self):
        self.carry()
        for i in range(39):
            a,m=self.tick()
            self.assertEqual(m,'still')
            self.assertTrue(np.allclose(a[:3],0))
        prev=0.
        for i in range(50):
            a,m=self.tick()
            self.assertEqual(m,'transport')
            self.assertAlmostEqual(np.linalg.norm(a[:2]),min(prev+.025,(.096,.24,.48)[min(i//15,2)]))
            prev=np.linalg.norm(a[:2])
        self.assertEqual([e['stage'] for e in self.tr.events if e['event']=='speed_stage'],[1,2,3])
        self.tick(900.)
        a,m=self.tick(900.)
        self.assertEqual(m,'slip_brake')
        self.assertEqual(a[6],1.)
        self.assertTrue(np.allclose(a[:3],0))
        for _ in range(4):a,m=self.tick()
        self.assertEqual(m,'transport')
        self.assertLess(np.linalg.norm(a[:2]),.03)
    def test_stationary(self):
        self.carry()
        for _ in range(26):self.tick()
        self.tick(912.,dz=42.)
        for _ in range(40):self.assertEqual(self.tick()[1],'still')
        self.assertEqual(self.tick()[1],'transport')
    def test_width_and_loss(self):
        self.carry()
        for _ in range(43):a,m=self.tick(width=65.)
        self.assertFalse(self.tr.ready)
        self.assertEqual(m,'slip_brake')
        for i in range(3):a,m=self.tick(None)
        self.assertEqual(m,'lost_grip')
        self.assertEqual(self.tr.state,'retreat')
        self.assertFalse(self.tr.verified)
        self.assertEqual(a[6],-1.)
    def test_short_dropout(self):
        self.carry()
        for _ in range(30):self.tick()
        self.assertEqual(self.tick(None)[1],'slip_brake')
        for _ in range(40): self.assertNotEqual(self.tick()[1],'transport')
        self.assertEqual(self.tick()[1],'transport')
    def test_open_request_during_hold(self):
        self.carry()
        # Keep an open request over the source. No release or lowering.
        for i in range(41):
            a,mode=self.action((905.,905.),35.,62.,opening=True)
            self.assertGreater(a[6],0)
            self.assertNotEqual(mode,'lower')
        for i in range(2):
            _,mode=self.action((905.,905.),35.,62.,opening=True,zone=True)
        self.assertEqual(mode,'lower')
    def test_no_sideways_request(self):
        self.carry()
        for _ in range(93):
            self.tr.pads=(905.,905.)
            a,mode=self.tr.apply(self.step,np.r_[np.zeros(6),1.],self.point+[0.,0.,35.],TOP,62.,True)
            self.step+=1
            self.assertTrue(np.allclose(a[:2],0))
        self.assertEqual(self.tr.run_ticks,0)
        self.assertTrue(self.tr.ready)
        self.assertEqual(self.tick()[1],'transport')
        self.assertEqual(self.tr.stage,0)
    def test_one_tick_noise(self):
        self.carry()
        for _ in range(8):
            self.tick(897.)
            self.tick()
        self.assertFalse(self.tr.brake)
        self.assertNotIn('slip_warning',[e['event'] for e in self.tr.events])

    def test_effort(self):
        self.carry()
        self.tr.normal=[4.,4.]
        self.tick()
        rest=self.tr.target
        self.tr.normal=[1.,1.]
        self.tick(901.,63.)
        self.assertGreater(self.tr.target,rest)
        for _ in range(10):self.tick(898.,66.)
        self.assertLessEqual(self.tr.target,8)
        self.assertTrue(self.tr.brake)

    def test_geometry(self):
        self.assertAlmostEqual(self.tr.band(),self.tr.h*.7)
        self.tr.h=145.
        self.assertAlmostEqual(self.tr.band(),124.)
        self.tr.aim=np.array([30.,180.])
        self.assertFalse(self.tr.landing(np.array([30.,150.,40.])))
        self.assertTrue(self.tr.landing(np.array([30.,180.,40.])))
        self.tr.aim=None
        self.assertFalse(self.tr.landing(np.array([90.,180.,40.])))

    def test_clearance(self):
        self.test_open_request_during_hold()
        for _ in range(5):a,m=self.action((870.,870.),1.,62.,opening=True,zone=True)
        self.assertEqual(m,'release')
        self.assertIsNone(self.tr.target)
        for contact,width in [((None,None),64.),((None,None),78.),((870.,None),78.),((None,None),78.),((None,None),78.)]:
            self.action(contact,1.,width,opening=True,zone=True)
            self.assertEqual(self.tr.state,'release')
        self.action(opening=True,zone=True)
        self.assertEqual(self.tr.state,'withdraw')
        self.assertEqual(self.tr.events[-1]['event'],'clearance_verified')

if __name__=='__main__':unittest.main()
