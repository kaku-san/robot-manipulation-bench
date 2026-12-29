"""CPU-only checks. The raw-recording audit is separate and requires the archives."""
import unittest,csv,hashlib,json,io,zipfile,os
from pathlib import Path
from collections import Counter
import numpy as np
from .schedule import lane,GROUPS
from .head import solve
from .data import OUT,digest
class Tests(unittest.TestCase):
    def test_inputs_unchanged(self):
        plan=json.loads((OUT/'plan.json').read_text())
        old=json.loads(Path('seven/results/plan.json').read_text())
        for name,h in plan['files'].items():
            self.assertEqual(digest(Path(name)),h)
            if name in plan['frozen']:self.assertEqual(old['files'][name],h)
        self.assertEqual(plan['law'],'fixed')
        self.assertEqual(sum(plan['minutes'].values()),87)
    def test_paired(self):
        v=[r for k in GROUPS for r in lane(k)]
        self.assertEqual(len(v),162);self.assertEqual(len(set(v)),len(v))
        for i in range(18):
            self.assertIn(('L',i,False),v)
            for k in GROUPS:
                for s in '23':
                    self.assertIn((k+s,i,True),v)
                    self.assertEqual((k+s,i,False)in v,i>=12)
    def test_no_scene_leakage(self):
        with (OUT/'demonstrations.csv').open() as f: rows=list(csv.DictReader(f))
        self.assertEqual(Counter(r['split']for r in rows),dict(train=17,validation=3,excluded=48))
        train={r['scene']for r in rows if r['split']=='train'}
        val={r['scene']for r in rows if r['split']=='validation'}
        self.assertEqual(val,{'C2','B5'})
        self.assertFalse(train&val)
        self.assertEqual(len(train),6)
        self.assertTrue(all(int(i[1:])<6 for i in train|val))
        self.assertTrue(all(float(r['max_mm'])<10 and r['clean']=='True' and r['retouch']=='False'for r in rows if r['split']!='excluded'))
    def test_ridge_changes_only_active_columns(self):
        rng=np.random.default_rng(27)
        w=rng.normal(size=(7,12));target=rng.normal(size=(7,12))*.035
        s=[]
        for split in ['train','validation']:
            for kind in ['bottle','coffee']:
                x=rng.normal(size=(20,7))
                s.append((split,kind,x,x@target))
        d,r=solve(s,w,[1,5,6])
        self.assertEqual(np.flatnonzero(np.any(d,axis=0)).tolist(),[1,5,6])
        self.assertLess(r['selected']['validation_mse'],r['velocity_mse_before'])
        self.assertLessEqual(np.linalg.norm(d),np.linalg.norm(w[:,[1,5,6]])*.180001)
    @unittest.skipUnless((OUT/'matrix.csv').is_file(),'Requires completed cohort')
    def test_matrix(self):
        with (OUT/'matrix.csv').open()as f:v=list(csv.DictReader(f))
        self.assertEqual(len(v),234)
        self.assertEqual(len({r['run_id']for r in v}),234)
        self.assertEqual(Counter(r['source']for r in v),dict(P8=162,P7=72))
        self.assertEqual(len({r['condition']for r in v}),13)
        self.assertEqual(set(Counter(r['scene']for r in v).values()),{13})
        self.assertEqual(len({(r['condition'],r['scene'])for r in v}),234)
        self.assertEqual(len({(r['scene'],r['initial'])for r in v}),18)
        self.assertTrue(all(r['source']=='P8'for r in v if r['subset']=='new'))
        self.assertTrue(all(int(r['strict'])<=int(r['clean20'])<=int(r['lift'])for r in v))
if __name__=='__main__':unittest.main()
