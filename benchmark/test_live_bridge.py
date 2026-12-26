"""Test the relay on loopback only, with artificial credentials and camera data."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from http.client import HTTPConnection
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch

from . import live_bridge as lb

JOB = "0123456789abcdef01234567"
CHOICES = {"0": {"phase": "GRASP", "grip": "LATCH"}, "2": {"phase": "CARRY", "grip": "CLOSE"}}
PNG = b"\x89PNG\r\n\x1a\nexample"


class BridgeTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.frame = self.folder / "frame.png"
        self.frame.write_bytes(PNG)
        self.enterContext(patch.object(lb, "OUT", self.folder))
        self.enterContext(patch("huggingface_hub.get_token", return_value="test-no-credential"))
        self.messages = self.enterContext(redirect_stdout(StringIO()))

    def test_private_proxy_only(self):
        with patch.object(lb, "HTTPSConnection") as https:
            for job in [".", "../x", JOB + ".example.com", JOB + "/", "abc"]:
                with self.assertRaises(ValueError):
                    lb.fetch(job)
            with self.assertRaises(ValueError):
                lb.decide(JOB, 48, CHOICES)
            https.assert_not_called()
            https.return_value.getresponse.return_value.status = 302
            with self.assertRaisesRegex(RuntimeError, "302"):
                lb.fetch(JOB)
            https.assert_called_once_with(JOB + "--8000.hf.jobs", timeout=15)
            request = https.return_value.request
            request.assert_called_once()
            self.assertEqual(request.call_args.args, ("GET", "/review"))
            self.assertEqual(request.call_args.kwargs["headers"]["Authorization"], "Bearer test-no-credential")
            https.return_value.close.assert_called_once()
            self.assertNotIn("test-no-credential", self.messages.getvalue())

    def test_loopback(self):
        with ThreadPoolExecutor(max_workers=1) as pool:
            try:
                link = self.enterContext(lb.Bridge("127.0.0.1", 0, timeout=5))
            except PermissionError:
                self.skipTest("Loopback sockets disabled by sandbox")
            def local(host, timeout):
                self.assertEqual(host, JOB+"--8000.hf.jobs")
                return HTTPConnection(*link.server.server_address, timeout=timeout)
            with patch.object(lb, "HTTPSConnection", side_effect=local):
                link.set_status("loading")
                self.assertIsNone(lb.fetch(JOB))
                self.assertIn("loading", self.messages.getvalue())
                future = pool.submit(link.review, self.frame, 48, [0, 2])
                deadline = time.monotonic() + 2
                while not link.snapshot()["review"] and time.monotonic() < deadline:
                    time.sleep(.005)
                file = lb.fetch(JOB)
                self.assertEqual(file, self.folder/JOB/"review-48.png")
                self.assertEqual(file.read_bytes(), PNG)
                meta = json.loads(file.with_suffix(".json").read_text())
                self.assertEqual(meta["ids"], [0, 2])
                with self.assertRaisesRegex(RuntimeError, "expired"):
                    lb._request(JOB, dict(step=48, sha256="wrong", choices=CHOICES))
                with self.assertRaisesRegex(RuntimeError, "expired"):
                    lb._request(JOB, dict(step=88, sha256=meta["sha256"], choices=CHOICES))
                with self.assertRaisesRegex(RuntimeError, "400"):
                    lb._request(JOB, dict(step=48, sha256=meta["sha256"], choices={}))
                file.write_bytes(PNG+b"bad")
                with self.assertRaises(ValueError):
                    lb.decide(JOB, 48, CHOICES)
                lb.fetch(JOB)
                with self.assertRaises(ValueError):
                    lb.decide(JOB, 48, {"0": {"grip":"OPEN", "phase":"OTHER"}})
                lb.decide(JOB, 48, CHOICES)
                self.assertEqual(future.result(timeout=2), CHOICES)
                with self.assertRaisesRegex(RuntimeError, "already answered"):
                    lb.decide(JOB, 48, CHOICES)
                self.assertIsNone(lb.fetch(JOB))
                self.assertNotIn("test-no-credential", self.messages.getvalue())

    def test_deadline(self):
        link = lb.Bridge(timeout=.01)
        with self.assertRaises(TimeoutError):
            link.review(self.frame, 88, [0])
        self.assertIsNone(link.snapshot()["review"])
        with self.assertRaises(RuntimeError):
            link.review(self.frame, 88, [0])
        for invalid in (0, 241, -1):
            with self.assertRaises(ValueError):
                lb.Bridge(timeout=invalid)

    def test_bounded_poll(self):
        with patch.object(lb, "_request", return_value={"status":"x","review":None}) as request, \
                patch.object(lb.time, "sleep") as sleep, \
                patch.object(lb.time, "monotonic", side_effect=[1, 1, 4]):
            self.assertIsNone(lb.fetch(JOB, 3))
            self.assertEqual(request.call_count, 2)
            sleep.assert_called_once_with(3.)
