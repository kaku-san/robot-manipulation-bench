"""Offline, synthetic logs. No model or simulator is loaded."""
from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from . import collect_tuned as tuned, weights_log


class TunedTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.enterContext(patch.object(tuned, "ROOT", self.root))
        self.log = self.root / "synthetic.log"
        self.results = self.root / "results"
        self.results.mkdir()
        self.base = self.results / "versal-pilot.json"
        self.base.write_text("baseline")
        self.adapter = self.root / "runs/versal/trained/adapter.safetensors"
        self.raw = b"synthetic bytes"
        self.sha = hashlib.sha256(self.raw).hexdigest()
        source = self.root / "adapter.safetensors"
        source.write_bytes(self.raw)
        buf = io.StringIO()
        with redirect_stdout(buf), patch.object(weights_log.time, "sleep"):
            weights_log.emit(source)
        self.weights = buf.getvalue()
        self.active = self.sha
        epochs = [dict(epoch=i, updates=67*i, seen=531*i, train=0.8/i, val=0.1*i, elapsed=i*15)
                  for i in (1, 2, 3)]
        self.fit = dict(tuned.FIT, initial_val=0.5, epochs=epochs, stop="validation_patience",
                        sha256=self.sha, selected=1, restored_val=0.101, peak_gib=37.0, elapsed=48)
        rows = [dict(trial=i, steps=1, success=True, seconds=0.5, reference_success=True,
                     reference_steps=ref, policy_seconds=[0.3]) for i, ref in enumerate((76, 74, 78))]
        wins = dict(successes=3, trials=3, percent=100.0)
        paired = dict(trial_ids=[0, 1, 2], inkling=wins, versal=wins, both=3,
                      versal_only=0, inkling_only=0, neither=0)
        self.report = dict(tuned.collect.HEADER, source="versal9b_lora",
                           adapter_sha256=self.sha, rows=rows, paired_results=paired)

    def write_log(self):
        self.log.write_text('BENCHMARK_JSON {"source":"inkling_trace_replay"}\n'
                            + "FIT_JSON " + json.dumps(self.fit) + "\n" + self.weights
                            + "[time] ACTIVE_ADAPTER " + self.active + "\n"
                            + "".join(f"PILOT_ACTIONS {i} 0 [[0,0,0,0,0,0,-1]]\n" for i in range(3))
                            + "BENCHMARK_JSON " + json.dumps(self.report) + "\n")

    def test_round_trip(self):
        self.write_log()
        self.assertEqual(tuned.save(self.log), self.sha)
        self.assertEqual(self.adapter.read_bytes(), self.raw)
        self.assertEqual(self.base.read_text(), "baseline")
        self.assertEqual(json.loads((self.results / "tuned-fit.json").read_text()), self.fit)
        self.assertEqual(json.loads((self.results / "tuned-pilot.json").read_text()), self.report)
        self.assertEqual(len(json.loads((self.results / "tuned-actions.json").read_text())), 3)
        self.adapter.write_bytes(b"old")
        with self.assertRaises(FileExistsError):
            tuned.save(self.log)
        self.assertEqual(self.adapter.read_bytes(), b"old")

    def test_reject_mismatch(self):
        for obj, key, value in ((self.fit, "sha256", "f"*64), (self.report, "source", "versal9b"),
                                (self.report, "adapter_sha256", "a"*64), (self.fit, "rank", 8),
                                (self.fit, "selected", 3), (self.fit, "seed", 3),
                                (self.report, "chunk", 4), (self.report, "rows", [])):
            with patch.dict(obj, {key: value}), self.assertRaises(ValueError):
                self.write_log()
                tuned.save(self.log)
        self.active = "b"*64
        self.write_log()
        with self.assertRaises(ValueError):
            tuned.save(self.log, scores_only=True)
        self.report["adapter_sha256"] = self.fit["sha256"] = self.active
        self.write_log()
        with self.assertRaises(ValueError):
            tuned.save(self.log)
        self.assertFalse(self.adapter.exists())
        self.assertEqual(list(self.results.iterdir()), [self.base])

    def test_explicit_scores_only(self):
        self.weights = ""
        self.fit.update(epochs=[dict(epoch=1, updates=1, seen=8, train=.9, val=.7, elapsed=1)],
                        stop="evaluation_reserve")
        self.write_log()
        with self.assertRaises(ValueError):
            tuned.save(self.log)
        self.assertEqual(list(self.results.iterdir()), [self.base])
        stderr = io.StringIO()
        with patch("sys.argv", ["collect_tuned", str(self.log), "--scores-only"]), \
                redirect_stdout(io.StringIO()), redirect_stderr(stderr):
            tuned.main()
        self.assertIn("not recovered", stderr.getvalue())
        self.assertFalse(self.adapter.exists())
        self.assertTrue((self.results / "tuned-pilot.json").exists())
