import io
import json
import unittest
from base64 import b64decode
from pathlib import Path
from zipfile import ZipFile
from unittest.mock import patch

from . import inkling, pilot


class BenchmarkTests(unittest.TestCase):
    def test_reference_replay(self):
        report = json.loads((Path(__file__).parents[1] / "results/inkling-replay.json").read_text())
        self.assertEqual(report["reference_revision"], inkling.REVISION)
        self.assertEqual(report["simulator"]["mujoco"], "3.3.2")
        self.assertEqual([r["trial"] for r in report["rows"]], list(range(50)))
        for r in report["rows"]:
            self.assertEqual(r["steps"], r["reference_steps"])
            self.assertEqual(r["success"], r["reference_success"])
        self.assertEqual([r["trial"] for r in report["rows"] if not r["success"]], [27])

    def test_missing_results_are_unscored(self):
        with patch.object(inkling, "bowl", return_value={i: {"success": True} for i in range(50)}):
            r = inkling.compare({0: True, 1: False})
            self.assertEqual(r["inkling"]["trials"], 2)
            self.assertEqual(r["versal"]["successes"], 1)
            for bad in ({}, {1: None}, {51: False}):
                with self.assertRaises(ValueError):
                    inkling.compare(bad)

    def test_code_only_bundle(self):
        with ZipFile(io.BytesIO(b64decode(pilot.payload()))) as z:
            self.assertEqual(sorted(z.namelist()), sorted(pilot.FILES))
            for name in z.namelist():
                self.assertFalse(name.startswith(("/", "runs/", "results/", ".vendor/", ".")))
                self.assertNotIn("..", Path(name).parts)
            self.assertIn(b"--trials 0 1 2", z.read("benchmark/cloud.sh"))

    def test_separate_bounded_training_job(self):
        cmd = pilot.command(False, finetune=True)
        self.assertIn("--dry-run", cmd)
        self.assertNotIn("--detach", cmd)
        self.assertEqual(cmd[cmd.index("--timeout")+1], "105m")
        self.assertEqual(cmd[cmd.index("--flavor")+1], "rtx-pro-6000")
        self.assertEqual(cmd[-1], "finetune")
        with ZipFile(io.BytesIO(b64decode(cmd[-2]))) as z:
            self.assertEqual(sorted(z.namelist()), sorted(pilot.FILES + pilot.TRAINING))
            self.assertTrue(all(n.endswith((".py", ".sh", "assets.json", "requirements.txt"))
                                for n in z.namelist()))
            self.assertIn(b"--trials 0 1 2 --label tuned", z.read("benchmark/cloud.sh"))
            self.assertNotIn(b"inkling.replay", z.read("benchmark/fit.py"))
