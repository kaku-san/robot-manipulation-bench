"""No model downloads, API requests or simulator required."""
import json
from pathlib import Path
import unittest
from unittest.mock import MagicMock, patch

import numpy as np
from . import astra_api, supervise as s


class SupervisionTests(unittest.TestCase):
    def test_recorded_decisions_match_every_logged_command(self):
        import hashlib
        root = Path(__file__).resolve().parents[1] / "results"
        folder = root / "supervision"
        base = json.loads((root/"tuned-actions.json").read_text())
        log = json.loads((folder/"decisions.json").read_text())
        actual = json.loads((folder/"commands.json").read_text())
        report = json.loads((folder/"astra-console.json").read_text())
        rule = json.loads((folder/"latch.json").read_text())
        self.assertEqual(hashlib.sha256((root/"tuned-actions.json").read_bytes()).hexdigest(),
                         report["source_sha256"])
        for r in report["reviews"]:
            path = folder / f"review-{r['step']}.png"
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), r["image_sha256"])
        for idx, moves in base.items():
            grip, last, prev_rule = "FOLLOW", -1, -1
            for step, move in enumerate(moves):
                if step in s.CHECKS:
                    grip = s.validate(log[str(step)], [0,1,2])[idx]["grip"]
                supervised = s.control(move, grip, last)
                control = s.control(move, "LATCH" if step >= s.CHECKS[0] else "FOLLOW", prev_rule)
                self.assertEqual(supervised, actual[idx][step])
                self.assertEqual(supervised, control)
                last, prev_rule = supervised[-1], control[-1]
            for k in ("success","steps","peak_rise_cm","closest_gap_cm","final_gap_cm"):
                self.assertEqual(report["rows"][int(idx)][k], rule["rows"][int(idx)][k])

    def test_gripper_is_only_change(self):
        for directive, expected in (("LATCH", [-1,1,1]), ("FOLLOW", [-1,1,-1]),
                                    ("OPEN", [-1,-1,-1]), ("CLOSE", [1,1,1])):
            last, results = -1, []
            for cmd in [-1,1,-1]:
                move = [.2,.7,.03,-.1,-.5,0.,cmd]
                applied = s.control(move, directive, last)
                self.assertEqual(applied[:6], move[:6])
                self.assertEqual(move[-1], cmd)
                last = applied[-1]
                results.append(last)
            self.assertEqual(results, expected)

    def test_strict_decisions(self):
        for invalid in [{}, {"2":{"phase":"GRASP","grip":"FOLLOW"}},
                        {"0":{"phase":"TASK","grip":"OPEN","score":1}},
                        {"0":{"phase":"DONE","grip":"OPEN"}},
                        {"0":{"phase":"PLACE","grip":"MOVE"}}]:
            with self.assertRaises(ValueError):
                s.validate(invalid, [0])
        with self.assertRaises(ValueError):
            s.control([0]*5 + [float("nan"),1], "CLOSE", 1)

    @patch.dict("os.environ", {"OPENAI_API_KEY":"only-a-test"})
    @patch("benchmark.astra_api.HTTPSConnection")
    def test_api_shape_and_refusal(self, http):
        data = {"2":{"phase":"TASK", "grip":"FOLLOW"}}
        mock = http.return_value
        response = mock.getresponse.return_value
        response.status = 200
        image = MagicMock()
        image.read_bytes.return_value = b"example"
        for status in ("completed", "incomplete"):
            response.read.return_value = json.dumps(dict(status=status, output=[
                dict(type="reasoning"), dict(type="message", content=[
                    dict(type="output_text", text=json.dumps(data))])]))
            if status == "completed":
                self.assertEqual(astra_api.review(image, "instruction", [2])[0], data)
            else:
                with self.assertRaises(RuntimeError):
                    astra_api.review(image, "instruction", [2])
        body = json.loads(mock.request.call_args.args[2])
        self.assertEqual(body["model"], "gpt-6.3-astra")
        self.assertFalse(body["store"])
        self.assertEqual(body["text"]["format"]["schema"]["required"], ["2"])
        self.assertNotIn("only-a-test", json.dumps(body))
        self.assertEqual(mock.request.call_count, 2)

    def test_subtask_start_and_live_updates(self):
        scene = s.Scene.__new__(s.Scene)
        scene.first = np.zeros(1)
        scene.phase = "TASK"
        scene.history = []
        scene.view = lambda: {"head": np.ones(1)}
        choice = dict(phase="GRASP", grip="LATCH")
        scene.decide(48, choice, False)
        self.assertEqual(scene.phase, "TASK")
        self.assertEqual(scene.first.item(), 0.)
        scene.decide(88, choice, True)
        self.assertEqual(scene.phase, "GRASP")
        first = scene.first
        scene.decide(128, choice, True)
        self.assertIs(scene.first, first)
        self.assertEqual(scene.first.item(), 1.)
        scene.actions = []
        scene.env = MagicMock()
        scene.env.step.return_value = ({}, 0., False, {})
        scene.last = -1
        scene.measure = MagicMock()
        worker = MagicMock()
        with patch.object(s, "osc_action", return_value=[0.]*6+[1.]):
            scene.advance(8, worker, 4)
        self.assertEqual(worker.call_count, 2)
        self.assertEqual(worker.call_args.args[2:], (s.CUES["GRASP"],43))
        self.assertEqual(scene.env.step.call_count, 8)
        self.assertTrue(all(step % c == 0 for step in s.CHECKS for c in [2,4,8]))
