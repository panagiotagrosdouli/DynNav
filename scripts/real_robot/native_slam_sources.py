"""Pinned sources and predeclared stream counts for native Dingo SLAM replay."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

from dynnav.recorded_dingo_adapter import DINGO_BYTES, DINGO_SHA256, DINGO_SOURCE

ROOT = Path(__file__).resolve().parents[2]
SEQUENCES = {
    "dynamics_0": dict(scan_count=2400, odom_count=2328, max_duration_s=300),
    "lt_changes_0": dict(scan_count=6540, odom_count=6347, max_duration_s=900),
}


def source_spec(sequence="dynamics_0"):
    if sequence not in SEQUENCES:
        raise ValueError("unapproved native SLAM sequence")
    manifest = json.loads((ROOT / "docs/lilocbench_common_sources.json").read_text())
    source = manifest["files"][sequence + "_bag"]
    if (type(source["bytes"]) is not int or source["bytes"] <= 0
            or not isinstance(source["sha256"], str) or len(source["sha256"]) != 64
            or any(c not in "0123456789abcdef" for c in source["sha256"])):
        raise ValueError("native SLAM source is not fully pinned")
    if sequence == "dynamics_0" and (source["bytes"], source["sha256"], source["uri"]) != (
            DINGO_BYTES, DINGO_SHA256, DINGO_SOURCE):
        raise ValueError("canonical dynamics source changed")
    return dict(sequence=sequence, source=source["uri"], bytes=source["bytes"],
                sha256=source["sha256"], license=manifest["license"], **SEQUENCES[sequence])


def verify_bag(path, source):
    path = Path(path)
    if path.stat().st_size != source["bytes"]:
        raise ValueError("incorrect original recording size")
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else _digest(stream)
    if digest != source["sha256"]:
        raise ValueError("original recording hash mismatch")
    return digest


def _digest(stream):
    h = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        h.update(chunk)
    return h.hexdigest()


def acquire(path, sequence):
    source = source_spec(sequence)
    path = Path(path)
    if path.exists():
        return verify_bag(path, source)
    partial = path.with_suffix(path.suffix + ".part")
    try:
        remaining = source["bytes"]
        with urlopen(source["source"], timeout=180) as src, partial.open("xb") as dst:
            while remaining:
                chunk = src.read(min(remaining, 1024 * 1024))
                if not chunk:
                    raise ValueError("truncated original recording")
                dst.write(chunk)
                remaining -= len(chunk)
            if src.read(1):
                raise ValueError("source exceeds pinned byte count")
        digest = verify_bag(partial, source)
        partial.replace(path)
        return digest
    finally:
        partial.unlink(missing_ok=True)
