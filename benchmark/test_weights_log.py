"""Offline tests with synthetic byte strings only."""
from contextlib import redirect_stdout
import hashlib
import io
from pathlib import Path
import random
import tempfile
import unittest
from unittest.mock import patch

from . import weights_log as log


class TransferTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.src = self.root / "adapter.safetensors"
        self.dst = self.root / "recovered" / "adapter.safetensors"
        self.raw = random.Random(21).randbytes(690_000)
        self.src.write_bytes(self.raw)
        stdout = io.StringIO()
        with redirect_stdout(stdout), patch.object(log.time, "sleep"):
            log.emit(self.src)
        self.lines = stdout.getvalue().splitlines()

    def test_round_trip_unordered_and_repeated(self):
        self.assertTrue(all(len(line) <= 1500 for line in self.lines))
        lines = self.lines + self.lines[:2] + self.lines[-2:]
        random.Random(42).shuffle(lines)
        digest = log.recover(("12:00:00 " + s for s in ["job setup"] + lines), self.dst)
        self.assertEqual(digest, hashlib.sha256(self.raw).hexdigest())
        self.assertEqual(self.dst.read_bytes(), self.raw)
        # Re-running recovery is harmless, even when the target already exists.
        self.assertEqual(log.recover(self.lines, self.dst), digest)

    def test_invalid_data_is_never_written(self):
        start, block, *body, end = self.lines
        damaged = block[:-4] + ("AAAA" if not block.endswith("AAAA") else "BBBB")
        wrong = start.rsplit(" ", 1)[0] + " " + "0"*64
        for lines in (self.lines[1:], self.lines[:-1], [start, *body, end],
                      self.lines + [damaged], [start, damaged, *body, end],
                      [wrong, block, *body, log.TAG + " END " + "0"*64],
                      [start.replace("690000", "689999"), block, *body, end],
                      [start.replace("690000", "9999999"), block, *body, end],
                      self.lines + [log.TAG + " DATA 9999 AAAA"],
                      self.lines + [log.TAG + " DATA 1 " + "A"*5000]):
            with self.assertRaises(ValueError):
                log.recover(lines, self.dst)
            self.assertFalse(self.dst.exists())

    def test_never_clobber_other_files(self):
        self.dst.parent.mkdir()
        self.dst.write_bytes(b"other")
        with self.assertRaises(FileExistsError):
            log.recover(self.lines, self.dst)
        self.assertEqual(self.dst.read_bytes(), b"other")
        self.assertEqual(list(self.dst.parent.iterdir()), [self.dst])

    def test_restrict_input(self):
        other = self.root / "other"
        self.src.rename(other)
        self.src.symlink_to(other)
        with self.assertRaises(ValueError):
            log.emit(other)
        with self.assertRaises(OSError):
            log.emit(self.src)
        self.src.unlink()
        self.src.write_bytes(bytes(log.LIMIT + 1))
        with self.assertRaises(ValueError):
            log.emit(self.src)
