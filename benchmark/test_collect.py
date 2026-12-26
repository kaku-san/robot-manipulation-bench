"""Synthetic records only. No external downloads, GPU or simulator needed."""
import json
import unittest
from unittest.mock import patch

from . import collect, inkling


class CollectTests(unittest.TestCase):
    def setUp(self):
        self.lines = ['setup', 'BENCHMARK_JSON {"source":"inkling_trace_replay"}']
        self.rows = []
        for i, n in enumerate((1, 9, 220)):
            self.rows.append(dict(trial=i, steps=n, success=i != 2, seconds=3.0,
                                  reference_success=True, reference_steps=(76, 74, 78)[i],
                                  policy_seconds=[0.1]*((n+7)//8)))
            for offset in range(0, n, 8):
                block = [[0.2, -0.1, 0, 0, 0, 0, -1]] * min(8, n-offset)
                self.lines.append(f"[time] PILOT_ACTIONS {i} {offset} {json.dumps(block)}")
        with patch.object(inkling, "bowl", return_value={i: {"success": True} for i in range(3)}):
            counts = inkling.compare({r["trial"]: r["success"] for r in self.rows})
        self.report = dict(collect.HEADER, rows=self.rows, paired_results=counts)

    def final(self):
        return "BENCHMARK_JSON " + json.dumps(self.report)

    def test_complete(self):
        report, controls = collect.collect(self.lines[::-1] + [self.final()])
        self.assertEqual(report, self.report)
        self.assertEqual({k: len(v) for k, v in controls.items()}, {"0": 1, "1": 9, "2": 220})
        self.assertEqual(controls["2"][-1], [0.2, -0.1, 0, 0, 0, 0, -1])

    def test_reject_incomplete_and_conflicting(self):
        for lines in (self.lines, self.lines[:-1] + [self.final()],
                      self.lines + [self.lines[-1].replace("0.2", "0.3"), self.final()]):
            with self.assertRaises(ValueError):
                collect.collect(lines)

    def test_reject_invalid_data(self):
        for value in ("NaN", "2", "false", '"0.2"'):
            with self.assertRaises(ValueError):
                collect.collect([s.replace("0.2", value) for s in self.lines] + [self.final()])
        for key, value in (("checkpoint_revision", "unknown"), ("paired_results", {}),
                           ("rows", self.rows[:-1]), ("unrelated", "extra")):
            with self.assertRaises(ValueError):
                collect.collect(self.lines + ["BENCHMARK_JSON " + json.dumps({**self.report, key: value})])
