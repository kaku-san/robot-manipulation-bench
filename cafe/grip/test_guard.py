"""Deterministic controller tests. These supply artificial readings and never count as trials."""
import unittest
from types import SimpleNamespace
import numpy as np
from tracking.test_control import cloud
from .guard import Guard, TOP, Fingers

class Sensors(unittest.TestCase):
    def test_fingers_only(self):
        names=['gripper0_finger1_collision','gripper0_finger1_pad_collision',
               'gripper0_finger2_pad_collision','floor','finger1_visual']
        model=SimpleNamespace(ngeom=len(names),geom_id2name=names.__getitem__)
        sensor=Fingers(SimpleNamespace(model=model))
        def hit(a,b,z):return SimpleNamespace(geom1=a,geom2=b,pos=[0,0,z])
        data=SimpleNamespace(ncon=5,contact=[hit(0,3,.99),hit(3,1,1.01),hit(0,2,.50),hit(2,3,1.02),hit(3,4,.4)])
        self.assertEqual(sensor.sample(data),(1000.,1020.))
        data.ncon=0
        self.assertEqual(sensor.sample(data),(None,None))

class Decisions(unittest.TestCase):
    def setUp(self):
        self.tr=Guard()
        self.tr.observe(cloud(),0)
        self.point=np.array([30.,-150.,.57*95])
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
    def setup_carry(self):
        self.setup_probe()
        for i in range(4):
            a,m=self.action((905.,905.),35.,62.)
            if i<3:self.assertEqual(m,'test_lift')
        self.assertEqual(m,'transport')
        self.assertTrue(self.tr.verified)
        self.assertLessEqual(np.linalg.norm(a[:2]),.10001)
    def test_inactive_and_unrequested(self):
        self.assertEqual(self.action(active=False)[1],'idle')
        self.assertEqual(self.action(opening=True)[1],'follow')
        self.assertFalse(self.tr.events)
    def test_one_finger_is_insufficient(self):
        self.action()
        for j in range(16):a,m=self.action((870.,None),width=62.)
        self.assertEqual(m,'miss')
        self.assertEqual(self.tr.state,'retreat')
        self.assertEqual(a[6],-1.)
    def test_no_proof_from_hand_rise_alone(self):
        self.setup_probe()
        for j in range(29):a,m=self.action((870.,870.),36.,62.)
        self.assertEqual(m,'failed_probe')
        self.assertFalse(self.tr.verified)
    def test_aperture_change_blocks_proof(self):
        self.setup_probe()
        for j in range(10):self.action((905.,905.),35.,72.)
        self.assertFalse(self.tr.verified)
    def test_loss_and_fresh_regrasp(self):
        self.setup_carry()
        for j in range(3):a,m=self.action((907.,None),37.,62.)
        self.assertEqual(m,'lost_grip')
        self.assertFalse(self.tr.verified)
        for j in range(8):self.action(rise=105.)
        self.assertEqual(self.tr.state,'relocate')
        self.assertIsNone(self.tr.estimate(self.step))
        self.tr.observe(cloud(31),self.step)
        self.assertEqual(self.action(rise=105.)[1],'rescan')
        self.assertEqual(self.action(opening=True)[1],'close')
        self.assertEqual(self.tr.closings,2)
        self.assertEqual(self.tr.events[-1]['retry'],True)
    def test_limit_and_no_blind_retry(self):
        self.tr.tries=2
        self.setup_probe()
        for i in range(3):self.action()
        self.assertEqual(self.action()[1],'safe_stop')
        self.assertEqual(self.tr.events[-1]['event'],'retry_limit')
    def test_no_release_on_source(self):
        self.setup_carry()
        for _ in range(3):a,m=self.action((905.,905.),35.,62.,True)
        self.assertEqual(a[-1],1.)
        for _ in range(2):a,m=self.action((905.,905.),35.,62.,True,True)
        self.assertEqual(m,'lower')
        for _ in range(4):a,m=self.action((870.,870.),2.,62.,True,True)
        self.assertEqual(m,'release')
        self.assertEqual(a[-1],-1.)
    def test_unseen_zone(self):
        self.setup_carry()
        self.tr.dest=None
        for _ in range(8):a,m=self.action((905.,905.),35.,62.,True,True)
        self.assertEqual(m,'transport')
        self.assertEqual(a[-1],1.)

if __name__=='__main__':unittest.main()
