"""Relay camera reviews through a *private* HF Jobs port (hf jobs run --expose 8000).

HF authenticates at its proxy. Do not use a public port or a public network
group. The worker never requests credentials. Only the Mac CLI reads an HF token.
"""
import argparse
import base64
import hashlib
from http.client import HTTPSConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
from threading import Condition, Thread
import time

from .supervise import CHECKS, validate

OUT = Path(__file__).resolve().parents[1] / "runs/versal/paired"
MAX_RESPONSE = 5 * 1024 * 1024


def _job(value):
    if not re.fullmatch("[0-9a-f]{24}", value):
        raise ValueError("Use the 24-character HF job ID without the namespace.")
    return value


def _check_frame(step, ids, data, digest):
    if (type(step) is not int or step not in CHECKS or not isinstance(ids, list)
            or not 1 <= len(ids) <= 6 or any(type(i) is not int or i not in range(50) for i in ids)
            or len(set(ids)) != len(ids) or not data.startswith(b"\x89PNG\r\n\x1a\n")
            or len(data) > 3 * 1024 * 1024 or hashlib.sha256(data).hexdigest() != digest):
        raise ValueError("Invalid or modified camera sheet.")


class _Handler(BaseHTTPRequestHandler):
    timeout = 10

    def log_message(self, *args):
        pass  # Never log requests, paths, headers, or proxy errors.

    def reply(self, code, obj):
        body = json.dumps(obj, separators=(",", ":")).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path != "/review":
            return self.reply(404, {})
        self.reply(200, self.server.link.snapshot())

    def do_POST(self):
        if self.path != "/decision":
            return self.reply(404, {})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if (not 0 < size <= 4096 or self.headers.get("Transfer-Encoding")
                    or self.headers.get_content_type() != "application/json"):
                return self.reply(400, {})
            body = self.rfile.read(size)
            if len(body) != size:
                return self.reply(400, {})
            accepted = self.server.link.submit(json.loads(body))
        except (ValueError, TypeError, RecursionError):
            return self.reply(400, {})
        if not accepted:
            return self.reply(409, {})
        self.reply(200, {"accepted": True})


class Bridge:
    """One pending sheet per job. Start on the job's token-protected port only."""

    def __init__(self, host="0.0.0.0", port=8000, timeout=240):
        if not 0 < timeout <= 240:
            raise ValueError("Review timeout must be in (0, 240] seconds")
        self.address, self.timeout = (host, port), timeout
        self._lock = Condition()
        self._status = "starting"
        self._sheet = self._answer = None
        self._closed = False
        self._last = -1

    def __enter__(self):
        self.server = ThreadingHTTPServer(self.address, _Handler)
        self.server.link = self
        self.thread = Thread(target=self.server.serve_forever, args=(.1,), daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *_):
        with self._lock:
            self._closed = True
            self._lock.notify_all()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def set_status(self, status):
        with self._lock:
            self._status = str(status)[:240]

    def snapshot(self):
        with self._lock:
            return {"status": self._status, "review": self._sheet if self._answer is None else None}

    def submit(self, item):
        if not isinstance(item, dict) or set(item) != {"step", "sha256", "choices"}:
            raise ValueError("Bad decision format")
        with self._lock:
            sheet = self._sheet
            if (self._closed or not sheet or self._answer is not None
                    or time.monotonic() >= self._expires or type(item["step"]) is not int
                    or sheet["step"] != item["step"] or sheet["sha256"] != item["sha256"]):
                return False
            self._answer = validate(item["choices"], sheet["ids"])
            self._lock.notify_all()
            return True

    def review(self, path, step, ids):
        data = Path(path).read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        ids = list(ids)
        _check_frame(step, ids, data, digest)
        sheet = dict(step=step, ids=ids, sha256=digest, png=base64.b64encode(data).decode())
        with self._lock:
            if self._closed or self._sheet is not None or step <= self._last:
                raise RuntimeError("Overlapping, repeated or closed review")
            self._sheet, self._last = sheet, step
            self._expires = time.monotonic() + self.timeout
            try:
                print(f"REVIEW_READY step={step} rows={ids} sha256={digest}", flush=True)
                self._lock.wait_for(lambda: self._answer is not None or self._closed, self.timeout)
                if self._answer is None:
                    raise TimeoutError(f"No decision received at step {step}. Stop this trial.")
                return self._answer
            finally:
                self._sheet = self._answer = None


def _request(job, decision=None):
    from huggingface_hub import get_token
    host = _job(job) + "--8000.hf.jobs"
    token = get_token()
    if not token:
        raise RuntimeError("Sign in with hf auth login first.")
    headers = {"Authorization": "Bearer " + token, "Cache-Control": "no-cache"}
    connection = HTTPSConnection(host, timeout=15)
    try:
        if decision is None:
            connection.request("GET", "/review", headers=headers)
        else:
            headers["Content-Type"] = "application/json"
            connection.request("POST", "/decision", json.dumps(decision).encode(), headers)
        response = connection.getresponse()
        if response.status == 409:
            raise RuntimeError("Sheet expired, changed, or already answered. Fetch the current review.")
        if response.status != 200:
            raise RuntimeError(f"Jobs proxy returned HTTP {response.status}. No redirect or retry.")
        body = response.read(MAX_RESPONSE+1)
        if len(body) > MAX_RESPONSE:
            raise ValueError("Response too large")
        return json.loads(body)
    finally:
        connection.close()


def fetch(job, wait=0):
    folder = OUT / _job(job)
    deadline = time.monotonic() + wait
    last = None
    while True:
        result = _request(job)
        if result["status"] != last:
            last = result["status"]
            print("Status", json.dumps(last), flush=True)
        sheet = result["review"]
        if sheet is not None:
            data = base64.b64decode(sheet["png"], validate=True)
            step, ids, digest = sheet["step"], sheet["ids"], sheet["sha256"]
            _check_frame(step, ids, data, digest)
            folder.mkdir(parents=True, exist_ok=True)
            file = folder / f"review-{step}.png"
            file.write_bytes(data)
            file.with_suffix(".json").write_text(json.dumps(dict(step=step, ids=ids, sha256=digest)))
            print(f"Review step={step} ids={ids} path={file}", flush=True)
            return file
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            print("No pending review", flush=True)
            return None
        time.sleep(min(3., remaining))


def decide(job, step, choices):
    if type(step) is not int or step not in CHECKS:
        raise ValueError("Unknown review step")
    file = OUT / _job(job) / f"review-{step}.png"
    if not file.is_file() or not file.with_suffix(".json").is_file():
        raise ValueError("Fetch the current sheet before deciding.")
    meta = json.loads(file.with_suffix(".json").read_text())
    if meta["step"] != step:
        raise ValueError("Saved step mismatch")
    _check_frame(step, meta["ids"], file.read_bytes(), meta["sha256"])
    body = dict(step=step, sha256=meta["sha256"], choices=validate(choices, meta["ids"]))
    if _request(job, body).get("accepted") is not True:
        raise RuntimeError("Decision unconfirmed. Check job status before any further action.")
    print(f"Decision accepted for step {step}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", type=_job)
    commands = parser.add_subparsers(dest="command", required=True)
    query = commands.add_parser("fetch")
    query.add_argument("--wait", type=int, default=0, help="Poll for a sheet for up to 600 seconds.")
    answer = commands.add_parser("decide")
    answer.add_argument("step", type=int, choices=CHECKS)
    answer.add_argument("choices", type=json.loads)
    args = parser.parse_args()
    try:
        if args.command == "fetch":
            if not 0 <= args.wait <= 600:
                parser.error("Use --wait 0 through 600")
            fetch(args.job, args.wait)
        else:
            decide(args.job, args.step, args.choices)
    except (ValueError, RuntimeError) as exc:
        parser.exit(1, f"Review failed. {exc}\n")
    except (OSError, HTTPException, KeyError, TypeError, RecursionError):
        parser.exit(1, "Review connection, response or saved sheet failed. Check status before retrying.\n")


if __name__ == "__main__":
    main()
