"""Exercise the paid job's two live paths on an offline, scripted controller."""
from base64 import b64decode
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch
from zipfile import ZipFile

import numpy as np
from . import paired, pilot, supervise, paired_records


class PairedTests(unittest.TestCase):
    def test_paired_command(self):
        cmd = pilot.command(False, paired=True)
        self.assertIn("--dry-run", cmd)
        self.assertNotIn("--detach", cmd)
        self.assertEqual(cmd[cmd.index("--timeout")+1], "80m")
        self.assertEqual(cmd[cmd.index("--expose")+1], "8000")
        self.assertEqual(cmd[-1], "paired")
        self.assertEqual(cmd[cmd.index("--flavor")+1], "rtx-pro-6000")
        with ZipFile(io.BytesIO(b64decode(cmd[-2]))) as z:
            self.assertEqual(sorted(z.namelist()), sorted(pilot.FILES+pilot.TRAINING+pilot.PAIRED))
            self.assertNotIn("benchmark/astra_api.py", z.namelist())
            for name in z.namelist():
                self.assertTrue(name.endswith((".py", ".sh", ".txt", ".json")))
                if name.endswith(".py"):
                    compile(z.read(name), name, "exec")

    def test_matched_evaluation(self):
        img = np.zeros((256,256,3), dtype=np.uint8)
        view = dict(head=img, wrist=img, proprio=np.zeros(20))
        obs = dict(akita_black_bowl_1_pos=np.array([0.,0.,.02]),plate_1_pos=np.array([0.,.1,.02]))
        link = MagicMock()
        link.review.side_effect = lambda path,step,ids: {str(i): dict(phase="CARRY", grip="CLOSE") for i in ids}
        def envs():
            env = MagicMock()
            env.step.return_value = obs,0,False,{}
            return env, [0,1,2]
        with tempfile.TemporaryDirectory() as tmp, patch.object(paired.bowl,"make_env",side_effect=envs), \
                patch.object(paired.bowl,"reset", return_value=obs), \
                patch.object(paired.bowl,"cameras", return_value=view), \
                patch.object(supervise,"osc_action",return_value=[0]*6+[-1]):
            baseline = None
            for arm in ("solo", "astra"):
                query = MagicMock()
                report, moves = paired.evaluate(arm,link,query,"a"*64,Path(tmp)/arm)
                paired_records._validate(arm, dict(arm=arm,report=report,
                                          commands={str(i):v for i,v in moves.items()}), "a"*64)
                self.assertEqual(query.call_count, 165)
                seeds = [c.args[3] for c in query.call_args_list]
                if arm == "solo":
                    self.assertFalse(link.review.called)
                    self.assertEqual(moves[0][-1][-1],-1)
                    baseline = seeds
                else:
                    self.assertEqual(link.review.call_count, 5)
                    self.assertEqual(seeds,baseline)
                    self.assertEqual(moves[0][47][-1],-1)
                    self.assertEqual(moves[0][48][-1],1)
                    self.assertEqual(query.call_args.args[2],supervise.CUES["CARRY"])
