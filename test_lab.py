"""Local regression tests. No network, model download, display or GPU needed."""
import csv
import json
import unittest
from pathlib import Path

import numpy as np
from desk import LAYOUTS, STRATEGIES, run
from head import command, fit_head
from layers import trial

ROOT = Path(__file__).resolve().parent


class LabTests(unittest.TestCase):
    def test_scores(self):
        for policy, expected in zip(STRATEGIES, [1, 2, 3]):
            success = [run(layout, policy)[0]["success"] for layout in LAYOUTS]
            self.assertEqual(sum(success), expected)

    def test_constraint(self):
        row = trial(5, "cup")
        self.assertTrue(row["in_goal"])
        self.assertTrue(row["cup_contact"])
        self.assertFalse(row["success"])

    def test_sensor_error(self):
        self.assertTrue(trial(0, "easy")["success"])
        self.assertFalse(trial(6, "easy")["success"])

    def test_numeric_head(self):
        from tempfile import TemporaryDirectory
        x = np.eye(4)
        y = np.zeros((4, 7))
        y[:, 6] = [1, -1, 1, -1]
        with TemporaryDirectory() as folder:
            w, bias = fit_head(x, y, Path(folder) / "head.npz")
            np.testing.assert_equal(command(x, w, bias)[:, 6], y[:, 6])

    def test_offline_split_and_totals(self):
        with (ROOT / "results" / "decisions.csv").open() as f:
            records = list(csv.DictReader(f))
        train = {r["demo"] for r in records if r["split"] == "train"}
        test = [r for r in records if r["split"] == "test"]
        ids = {r["demo"] for r in test}
        self.assertEqual((len(train), len(ids), len(test)), (16, 16, 160))
        self.assertTrue(train.isdisjoint(ids))
        metrics = json.loads((ROOT / "results" / "bowl.json").read_text())
        for name, counts in metrics["scores"].items():
            self.assertEqual(sum(r["close"] == r[name] for r in test), counts["correct"])

    def test_paired_trials(self):
        for file, policies in [("rollouts", {"replay", "head", "hybrid"}),
                               ("diagnostic", {"given_arm", "given_grip"})]:
            data = json.loads((ROOT / "results" / f"{file}.json").read_text())
            self.assertEqual(len(data), 3 * len(policies))
            for start in [24, 8, 23]:
                self.assertEqual({r["policy"] for r in data if r["demo"] == start}, policies)


if __name__ == "__main__":
    unittest.main()
