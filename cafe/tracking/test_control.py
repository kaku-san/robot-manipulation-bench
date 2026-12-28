"""Regression checks for receding-horizon timing and the grasp guard."""
import unittest
import numpy as np
from .control import join, Tracker, TOP, fit

class JoinTest(unittest.TestCase):
    def test_deltas(self):
        a=np.zeros((10,7));start=np.zeros(3);live=start+.011
        self.assertEqual(join(True,a,start,live,5,False),0)
        self.assertEqual(join(True,a,start,start+.001,5,True),0)
        self.assertEqual(join(True,a,start,live,5,True),5)
        self.assertEqual(join(True,a,start,live,11,True),6)
    def test_absolute(self):
        start=np.zeros(3)
        p=dict(xyz_camera=np.column_stack((np.arange(50)*.01,np.zeros((50,2)))),
             rotmat_camera=np.repeat(np.eye(3)[None],50,0))
        live=np.array([.031,0.,0.])
        self.assertEqual(join(False,p,start,live,5,True,np.eye(3)),3)
        self.assertEqual(join(False,p,start,live,2,True),2)
        self.assertEqual(join(False,p,start,[1.,0.,0.],88,True),46)

def cloud(x=30):
    q=np.linspace(0,np.pi,115)
    return np.vstack([np.column_stack([31*np.cos(q)+x,31*np.sin(q)-150,np.full(115,z)]) for z in (25,45,95)])
class GripTest(unittest.TestCase):
    def setUp(self):
        self.tr=Tracker()
        self.tr.observe(cloud(),0)
        self.open=np.array([0.,0.,-.9,0.,0.,0.,-1.])
        self.close=self.open.copy(); self.close[6]=1.
        self.point=np.array([30.,-150.,.57*95])
    def action(self,t=0,a=None,p=None,width=78.,active=True,force=False):
        return self.tr.apply(t,self.close if a is None else a,self.point if p is None else p,TOP,width,active,force)
    def test_detection_and_age(self):
        np.testing.assert_allclose(self.tr.estimate(0),self.point[:2],atol=.0001)
        self.tr.observe(cloud(33),2)
        self.assertGreater(self.tr.estimate(3)[0],30)
        self.assertIsNone(self.tr.estimate(19))
        self.assertEqual(self.action(19)[1],'unseen')
        self.assertLess(self.action(19)[0][6],0)
    def test_cannot_start_or_self_close(self):
        self.assertEqual(self.action(active=False)[1],'idle')
        self.assertLess(self.action(a=self.open)[0][-1],0)
        self.assertEqual(self.action(p=self.point+[140,0,0])[1],'outside')
        self.assertEqual(self.action(p=self.point+[42,0,0])[1],'center')
        self.assertEqual(self.action(p=self.point+[0,0,40])[1],'align_z')
        self.assertEqual(self.action()[1],'close')
        self.assertEqual(self.action(1,force=True)[1],'override_open')
    def test_no_self_lift(self):
        self.assertEqual(self.action()[1],'close')
        for i in range(1,8):self.assertEqual(self.action(i,width=62)[1],'settle')
        self.assertEqual(self.action(8,width=61)[1],'handoff')
        a=self.close.copy();a[0]=.3
        np.testing.assert_array_equal(self.action(9,a,width=61)[0][:3],0.)
        a[2]=.2
        np.testing.assert_allclose(self.action(10,a,width=61)[0][:3],[0,0,.2])
        np.testing.assert_allclose(self.action(11,a,self.point+[0,0,26],61)[0][:3],[.3,0,.2])
        self.assertEqual(self.action(12,self.open,width=60)[1],'released')
if __name__=='__main__':unittest.main()
