"""Pinned recorded LiDAR cross-site replay using the actual C05 Python controller.

No retuning; no actuation; the FR079-style minimum-range proxy is not a
collision label. External mirrors are processed and geometry is assumed.
"""
import argparse
import hashlib
import json
import math
import sys
import urllib.request
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from safe_mode_controller import SafeModeConfig, SafeModeController

SOURCES = {
    "fr079": ("https://raw.githubusercontent.com/xiaofeng419/SLAM-2D-LIDAR-SCAN/d469252f5b33e574bd239ad2625779497ac1d4cc/DataSet/RawData/fr079.clf", "623a2c6ded99c1fb4c0b1ef7697547bec08cf32d", 4934),
    "intel": ("https://raw.githubusercontent.com/YoloPopo/SLAM-Scan-Matching/5a09426d33afbf64db3a18c85d98af24d18ae11c/DataSet/intel.json", "3017aff0d227860e611cff1370e3d43d3d2488be", 910),
    "mit": ("https://raw.githubusercontent.com/YoloPopo/SLAM-Scan-Matching/5a09426d33afbf64db3a18c85d98af24d18ae11c/DataSet/csail.json", "70e4652a40b1f28e9f2f221b98655bdeafefc587", 406),
    "orebro": ("https://raw.githubusercontent.com/Swepz/occupancy-grid-lidar/aa660985d01f4ec3ebb9405a328950db4f3ad533/data/input/orebro.gfs.log", "377161a5cec7cdb59786646d859eb4b49c02c2fa", 237),
}
POLICIES = {"baseline": (.45, 3), "availability": (.90, 2), "pareto": (.65, 5)}
STATES = ("NORMAL", "SAFE_MODE", "EMERGENCY_STOP")


def blob_hash(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def read_site(site, cache):
    url, digest, count = SOURCES[site]
    path = cache / site
    if not path.exists():
        with urllib.request.urlopen(url, timeout=120) as response:
            raw = response.read()
        if blob_hash(raw) != digest:
            raise ValueError(f"{site}: hash mismatch")
        path.write_bytes(raw)
    raw = path.read_bytes()
    if blob_hash(raw) != digest:
        raise ValueError(f"{site}: hash mismatch")
    if site in ("intel", "mit"):
        rows = sorted((float(t), row["range"]) for t, row in json.loads(raw)["map"].items())
    else:
        rows = []
        for line in raw.decode("ascii").splitlines():
            if line.startswith("FLASER "):
                parts = line.split()
                n = int(parts[1])
                if len(parts) != n + 11:
                    raise ValueError(f"{site}: malformed FLASER")
                rows.append((float(parts[n + 10]), list(map(float, parts[2:n+2]))))
    if len(rows) != count:
        raise ValueError(f"{site}: unexpected scan count")
    return rows


def proxy(site, ranges):
    n = len(ranges)
    if n < 2:
        return 1., True
    increment = .5 if site == "fr079" else 180 / (n - 1)
    def valid(x):
        return math.isfinite(x) and x >= 0.05
    values = [x for x in ranges if valid(x)]
    front = [x for i, x in enumerate(ranges) if abs(-90 + increment * i) <= 15]
    fault = len(values) / n < .9 or not front or sum(map(valid, front)) / len(front) < .9
    risk = max(0., min(1., (2 - min(8., *values)) / 1.5)) if values else 1.
    return risk, fault


def evaluate(site, rows):
    timed = all(math.isfinite(t) for t, _ in rows) and all(a[0] < b[0] for a, b in zip(rows, rows[1:], strict=False))
    inputs = [(t, *proxy(site, ranges)) for t, ranges in rows]
    results = {}
    for policy, (threshold, count) in POLICIES.items():
        controller = SafeModeController(SafeModeConfig(emergency_exit_risk=threshold, emergency_exit_count=count))
        partitions = ("train", "holdout") if site == "fr079" else ("all",)
        metrics = {p: Counter({k: 0 for k in ("n", *STATES, "critical_missed", "noncritical_stops", "transitions", "stop_entries")}) for p in partitions}
        rapid = {p: {str(w): 0 for w in (.5, 1, 2)} for p in partitions} if timed else None
        last_exit = None
        for i, (stamp, risk, fault) in enumerate(inputs):
            part = ("train" if i < 2960 else "holdout") if site == "fr079" else "all"
            m = metrics[part]
            before = controller.state.value
            out = controller.update(1. if fault else risk)
            state = out.state.value
            stop = state == "EMERGENCY_STOP"
            m["n"] += 1
            m[state] += 1
            m["critical_missed"] += risk >= .95 and not stop
            m["noncritical_stops"] += risk < .95 and stop
            m["transitions"] += before != state
            if (risk >= .95 or fault) and not stop:
                raise AssertionError("critical invariant")
            if before == "EMERGENCY_STOP" and not stop:
                last_exit = stamp
            if before != "EMERGENCY_STOP" and stop:
                m["stop_entries"] += 1
                if timed and last_exit is not None:
                    for w in (.5, 1, 2):
                        rapid[part][str(w)] += stamp - last_exit <= w
                last_exit = None
        results[policy] = {"partitions": {p: dict(m) for p, m in metrics.items()}, "rapid_stop_reentries": rapid}
    return {"source_blob": SOURCES[site][1], "timestamp_strictly_increasing": timed,
            "coverage_faults": sum(fault for _, _, fault in inputs), "policies": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    data = {site: evaluate(site, read_site(site, args.cache)) for site in SOURCES}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({"scope": "Native offline Python; no watchdog, ROS2, actuation or independent hazard labels", "sites": data}, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
