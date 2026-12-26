"""Transfer one small adapter through a private job log. Anyone who can read
the log can recover the weights. This module never loads or executes a model.
"""
import argparse
import base64
import hashlib
import os
from pathlib import Path
import re
import stat
import tempfile
import time
import zlib

TAG = "V9_ADAPTER_V1"
LIMIT = 2 * 1024 * 1024
CHUNK = 1020  # 1360 base64 characters, leaving room for prefixes and indices.
MAX_BLOCKS = (LIMIT + 4096 + CHUNK - 1) // CHUNK


def _read(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(path, flags), "rb") as f:
        info = os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= LIMIT:
            raise ValueError("Expected a nonempty regular file of at most 2 MiB")
        raw = f.read(LIMIT + 1)
        if len(raw) != info.st_size:
            raise ValueError("Adapter changed during read")
        return raw


def emit(path):
    """Write a numbered, compressed copy of adapter.safetensors to stdout."""
    path = Path(path)
    if path.name != "adapter.safetensors":
        raise ValueError("Only adapter.safetensors may be exported")
    raw = _read(path)
    digest = hashlib.sha256(raw).hexdigest()
    data = zlib.compress(raw, level=6)
    count = (len(data) + CHUNK - 1) // CHUNK
    print(TAG, "START", len(raw), len(data), count, digest, flush=True)
    for i in range(count):
        block = data[i*CHUNK:(i+1)*CHUNK]
        print(TAG, "DATA", i, base64.b64encode(block).decode("ascii"), flush=True)
        time.sleep(1 / 30)
    print(TAG, "END", digest, flush=True)


def _verified(lines):
    # Accept timestamps, identical repeats and out-of-order lines. Never echo log data.
    records = {}
    for line in lines:
        if TAG not in line:
            continue
        if len(line) > 4096:
            raise ValueError("Oversized adapter log line")
        record = line.partition(TAG)[2].strip()
        if m := re.fullmatch(r"START ([0-9]{1,7}) ([0-9]{1,7}) ([0-9]{1,4}) ([a-f0-9]{64})", record):
            key, value = "start", m.groups()
        elif m := re.fullmatch(r"END ([a-f0-9]{64})", record):
            key, value = "end", m.group(1)
        elif m := re.fullmatch(r"DATA ([0-9]{1,4}) ([A-Za-z0-9+/=]{4,1360})", record):
            key = int(m.group(1))
            if key >= MAX_BLOCKS:
                raise ValueError("Invalid adapter block index")
            value = base64.b64decode(m.group(2), validate=True)
            if base64.b64encode(value).decode("ascii") != m.group(2):
                raise ValueError("Invalid base64 padding")
        else:
            raise ValueError("Malformed adapter record")
        if records.setdefault(key, value) != value:
            raise ValueError("Conflicting adapter records")

    if "start" not in records or "end" not in records:
        raise ValueError("Missing adapter start or end marker")
    size, packed, count, digest = records.pop("start")
    size, packed, count = int(size), int(packed), int(count)
    if (records.pop("end") != digest or not 0 < size <= LIMIT or not 0 < packed <= LIMIT + 4096
            or count != (packed + CHUNK - 1) // CHUNK or records.keys() != set(range(count))):
        raise ValueError("Incomplete or inconsistent adapter log")
    if any(len(records[i]) != min(CHUNK, packed - i*CHUNK) for i in range(count)):
        raise ValueError("Invalid adapter block length")
    decoder = zlib.decompressobj()
    try:
        raw = decoder.decompress(b"".join(records[i] for i in range(count)), size + 1)
    except zlib.error:
        raise ValueError("Invalid compressed adapter") from None
    if (len(raw) != size or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail
            or hashlib.sha256(raw).hexdigest() != digest):
        raise ValueError("Adapter checksum or length mismatch")
    return raw


def recover(lines, output_path):
    """Validate the whole transfer, then link the finished file without overwriting."""
    raw = _verified(lines)
    target = Path(output_path)
    target.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(dir=target.parent) as tmp:
        tmp.write(raw)
        tmp.flush()
        os.fsync(tmp.fileno())
        try:
            os.link(tmp.name, target)
        except FileExistsError:
            if _read(target) != raw:
                raise FileExistsError("Different adapter already exists") from None
    return hashlib.sha256(raw).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        with args.log.open(encoding="utf-8", errors="replace") as stream:
            digest = recover(iter(lambda: stream.readline(4096), ""), args.output)
    except (OSError, ValueError) as exc:
        parser.error(str(exc) if isinstance(exc, ValueError) else "Cannot read log or safely create output")
    print("Verified adapter SHA-256", digest)


if __name__ == "__main__":
    main()
