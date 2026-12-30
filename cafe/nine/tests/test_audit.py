"""Offline release checks. No external dependencies or renderer."""

import contextlib
import io
import json
import unittest
from nine import audit


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixtures = audit.read(audit.OUT / "fixtures.csv")
        cls.rows = audit.read(audit.OUT / "trials.csv")

    def test_offline_recount(self):
        with contextlib.redirect_stdout(io.StringIO()):
            audit.generate(None)

    def test_changed_camera_is_rejected(self):
        edited = self.rows.copy()
        edited[118] = dict(edited[118], image="0" * 64)
        with self.assertRaisesRegex(ValueError, "unmatched initial state"):
            audit.validate(self.fixtures, edited)

    def test_duplicate_cannot_replace_missing_run(self):
        edited = self.rows.copy()
        edited[1] = edited[0]
        with self.assertRaisesRegex(ValueError, "duplicate"):
            audit.validate(self.fixtures, edited)

    def test_late_touch_fails(self):
        edited = self.rows.copy()
        i = next(i for i, r in enumerate(edited) if r["strict"] == "1")
        edited[i] = dict(edited[i], recontact="1")
        with self.assertRaisesRegex(ValueError, "incorrect release"):
            audit.validate(self.fixtures, edited)

    def test_spill_fails(self):
        edited = self.rows.copy()
        i = next(
            i
            for i, r in enumerate(edited)
            if r["kind"] == "coffee" and r["clean20"] == "1"
        )
        edited[i] = dict(edited[i], spill="1")
        with self.assertRaisesRegex(ValueError, "incorrect clean"):
            audit.validate(self.fixtures, edited)

    def test_balanced_paired_result(self):
        self.assertEqual(audit.exact(5, 5), 1.0)
        self.assertEqual(audit.exact(0, 0), 1.0)
        self.assertEqual(audit.exact(0, 6), 0.03125)
        self.assertEqual(audit.exact(3, 13), audit.exact(13, 3))

    def test_inputs(self):
        training = audit.read(audit.HERE / "index.csv")
        self.assertEqual(len(training), 128)
        split = {
            k: {v["layout_id"] for v in training if v["split"] == k}
            for k in ["train", "validation"]
        }
        self.assertTrue(split["train"].isdisjoint(split["validation"]))
        times = audit.read(audit.OUT / "timing.csv")
        self.assertEqual(
            {r["episode"] for r in times},
            {r["episode_index"] for r in training if r["split"] == "validation"},
        )
        self.assertEqual(len(times), 32)
        self.assertEqual(len(audit.read(audit.HERE / "sources.csv")), 228)

    def test_teacher_access(self):
        features = json.loads((audit.HERE / "teacher_features.json").read_text())
        self.assertEqual(len(features), 23)
        self.assertTrue(all(int(r["scene"][1:]) < 6 for r in features))
        teachers = audit.read(audit.OUT / "teachers.csv")
        self.assertEqual(
            [x["source"] for x in teachers], [x["source"] for x in features]
        )
        weights = json.loads((audit.OUT / "weights.json").read_text())
        for arm in ("student_pi", "student_16b"):
            self.assertEqual(weights[arm]["bottle"], weights["skills"]["bottle"])
        self.assertEqual(weights["student_9b"]["bottle"]["teacher"], 2)

    def test_seed_and_arm_counts(self):
        table = audit.validate(self.fixtures, self.rows)
        for arm in audit.ARMS:
            for kind in ("coffee", "bottle"):
                self.assertEqual(
                    sum(
                        r["arm"] == arm and audit.member(r, kind)
                        for r in table.values()
                    ),
                    50,
                )
        for key in ("image", "initial"):
            self.assertGreaterEqual(
                len({r[key] for r in self.rows if r["split"] == "new"}), 100
            )
