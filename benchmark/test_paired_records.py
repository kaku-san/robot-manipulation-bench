"""Synthetic paired live logs with an early placement and two timeouts."""
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import random
import tempfile
import unittest
from unittest.mock import patch

from . import collect_tuned, paired_records as paired, weights_log


class PairedTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(paired, "ROOT", self.root / "paired"))
        self.enterContext(patch.object(paired.time, "sleep"))
        self.raw = random.Random(22).randbytes(3100)
        self.adapter = self.root / "adapter.safetensors"
        self.adapter.write_bytes(self.raw)
        sha = hashlib.sha256(self.raw).hexdigest()
        self.active = sha
        self.fit = dict(collect_tuned.FIT, sha256=sha, rotate_starts=True, gripper_weight=3.,
                        initial_val=.9, selected=1, restored_val=.4, elapsed=120., peak_gib=50.,
                        epochs=[dict(epoch=i, updates=67*i, seen=531*i, train=.1, val=.3+i*.1,
                                     elapsed=30.*i) for i in (1,2,3)], stop="validation_patience")
        lengths = (76, 220, 220)
        rng = random.Random(123)
        self.commands = {i: [[rng.uniform(-1,1) for _ in range(6)]+[1.] for _ in range(n)]
                         for i,n in enumerate(lengths)}
        self.reports = {}
        for arm in ("solo", "astra"):
            astra = arm == "astra"
            checks = paired.CHECKS if astra else ()
            rows = [dict(trial=i, steps=n, success=n<220, peak_rise_cm=9., closest_gap_cm=.9,
                         final_gap_cm=1.5, decisions=[dict(after_step=s, grip="CLOSE", phase="CARRY")
                                                      for s in checks if s < n])
                    for i,n in enumerate(lengths)]
            reviews = [dict(step=s, ids=[i for i,n in enumerate(lengths) if n > s],
                            image_sha256="b"*64, seconds=2.) for s in checks]
            self.reports[arm] = dict(policy="live", reviewer="gpt-6.3-astra" if astra else "FOLLOW",
                                     chunk=4, source_sha256=sha, phase_cues=astra, rows=rows,
                                     reviews=reviews, seconds=300., calls=[2.]*129)

    def lines(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            print('BENCHMARK_JSON {"source":"inkling_trace_replay"}')
            print("FIT_JSON", json.dumps(self.fit))
            weights_log.emit(self.adapter)
            print("ACTIVE_ADAPTER", self.active)
            for arm in ("solo", "astra"):
                paired.emit(arm, self.reports[arm], self.commands)
        return buf.getvalue().splitlines()

    def test_roundtrip_and_save(self):
        lines = self.lines()
        self.assertTrue(all(len(line) <= 1500 for line in lines))
        lines.extend(lines[1:15])
        random.Random(17).shuffle(lines)
        lines = ["[evening] " + line for line in lines]
        fit, solo, actions, astra, assisted = paired.collect(iter(lines))
        self.assertEqual(fit, self.fit)
        self.assertEqual((solo, astra), (self.reports["solo"], self.reports["astra"]))
        self.assertEqual(actions, {str(i):a for i,a in self.commands.items()})
        self.assertEqual(actions, assisted)
        path = self.root / "job.log"
        path.write_text("\n".join(lines))
        with patch("sys.argv", ["paired_records", str(path), "123abc"]), redirect_stdout(io.StringIO()):
            paired.main()
        output = paired.save(path, "123abc")
        self.assertEqual(len(list(output.iterdir())), 6)
        self.assertEqual((output/"adapter.safetensors").read_bytes(), self.raw)
        self.assertEqual(json.loads((output/"solo-commands.json").read_text()), actions)
        self.assertEqual(json.loads((output/"astra-report.json").read_text()), astra)
        existing = output/"fit.json"
        existing.write_text("other")
        with self.assertRaises(FileExistsError):
            paired.save(path, "123abc")
        self.assertEqual(existing.read_text(), "other")
        with self.assertRaises(ValueError):
            paired.save(path, "../bad")

    def test_malformed_or_damaged_records(self):
        lines = self.lines()
        for tag in [weights_log.TAG, *paired.TAGS.values()]:
            block = next(line for line in lines if line.startswith(tag + " DATA 0 "))
            damaged = block[:-4] + ("AAAA" if block[-4:] != "AAAA" else "BBBB")
            omit = [line for line in lines if line != block]
            for bad in [omit, omit + [damaged], lines + [damaged], lines + [tag+" BAD"]]:
                with self.assertRaises(ValueError):
                    paired.collect(bad)
        with self.assertRaises(ValueError):
            paired.collect(lines + ["ACTIVE_ADAPTER " + "a"*64])
        self.adapter.write_bytes(b"incorrect")
        with self.assertRaises(ValueError):
            paired.collect(self.lines())

    def test_wrong_run_or_incomplete_checkpoints(self):
        a, b = self.reports["astra"], self.reports["solo"]
        for obj, key, value in [
            (self.fit, "rotate_starts", False), (self.fit, "gripper_weight", 1.), (self.fit, "rank", 8),
            (b, "reviews", a["reviews"]), (b, "calls", []), (a, "policy", "recorded"), (a, "chunk", 8),
            (a, "source_sha256", "c"*64), (a, "phase_cues", False), (a, "reviewer", "console"),
            (a["reviews"][1], "ids", [0,1,2]), (a["rows"][1], "decisions", []),
            (a["rows"][0]["decisions"][0], "grip", "GO"), (a["rows"][0], "success", False),
            (self.commands, 2, [[2.,0,0,0,0,0,1.]]*220), (self.commands, 1, [])]:
            with self.subTest(key=key), patch.dict(obj, {key:value}), self.assertRaises(ValueError):
                paired.collect(self.lines())
