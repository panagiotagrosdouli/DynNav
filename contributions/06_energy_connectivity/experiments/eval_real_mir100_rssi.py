"""Reproduce the C06 actual MiR100 RSSI cross-day diagnostic.

No data generation. Fetch the four pinned source files into a temporary directory
or read an existing local copy, verify hashes before use, and retain aggregate
metrics only. RSSI is not a packet-delivery probability.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
from urllib.parse import quote
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[3]
REFERENCE = ROOT / "evidence/c06_mir100_rssi_holdout_2026-12-10.json"
FIELDS = ["TIMESTAMP", "MAC_ADDRESS", "RSSI", "POSITION_X", "POSITION_Y",
          "ORIENTATION", "VELOCITY_LINEAR", "VELOCITY_ANGULAR", "TRAJ"]


def read_recording(raw, item, day):
    if len(raw) != item["bytes"] or hashlib.sha256(raw).hexdigest() != item["sha256"]:
        raise ValueError(f"Original recording differs: {item['path']}")
    blob = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    if blob != item["git_blob"]:
        raise ValueError("Git blob mismatch")
    reader = csv.reader(io.StringIO(raw.decode("ascii")), delimiter=";")
    if next(reader) != FIELDS:
        raise ValueError("Unexpected source header")
    rows, excluded, count = [], Counter(), 0
    for v in reader:
        count += 1
        if len(v) != 9 or not v[0].startswith(day) or not v[1] or not v[8]:
            raise ValueError("Malformed source row or recording day")
        r, x, y = map(float, v[2:5])
        if not all(map(math.isfinite, (r, x, y))):
            raise ValueError("Nonfinite recorded measurement")
        if not -150 <= r <= 0:
            excluded[v[2]] += 1
            continue
        rows.append((v[1].lower(), r, x, y, v[8]))
    actual = {"raw_rows": count, "accepted_rows": len(rows),
              "excluded_rssi_values": dict(excluded)}
    if any(actual[k] != item[k] for k in actual):
        raise ValueError("Source accounting differs from first acquisition")
    return rows


def evaluate(train, test, *, diagnostics=None):
    if not train or not test:
        raise ValueError("Both original recording groups are required")
    anchors, cells = defaultdict(list), defaultdict(list)
    for a, r, x, y, _ in train:
        anchors[a].append(r)
        cells[(a, math.floor(x), math.floor(y))].append(r)
    anchor_medians = {k: median(v) for k, v in anchors.items()}
    cell_medians = {k: median(v) for k, v in cells.items() if len(v) >= 5}
    fallback = median([r[1] for r in train])
    ea, es, counts, routes = [], [], Counter(), defaultdict(Counter)
    strata = defaultdict(lambda: [0, 0., 0., 0.])
    for a, r, x, y, route in test:
        base = anchor_medians.get(a, fallback)
        key = (a, math.floor(x), math.floor(y))
        pred = cell_medians.get(key, base)
        counts["cell_supported"] += key in cell_medians
        counts["unknown_anchor"] += a not in anchors
        counts["weak_packets"] += r < -75
        ea.append(base-r)
        es.append(pred-r)
        group = "supported_cell" if key in cell_medians else "known_anchor_only" if a in anchors else "unknown_anchor"
        acc = strata[group]
        acc[0] += 1
        acc[1] += abs(base-r)
        acc[2] += abs(pred-r)
        acc[3] += pred-r
        routes[route]["packets"] += 1
        routes[route]["below_minus75"] += r < -75
    if diagnostics is not None:
        for name in ("supported_cell", "known_anchor_only", "unknown_anchor"):
            n, aerr, serr, signed = strata[name]
            diagnostics[name] = dict(n=n, anchor_mae_db=aerr/n if n else None,
                                     spatial_mae_db=serr/n if n else None,
                                     spatial_mean_signed_error_db=signed/n if n else None)
    return {
        "train_packets": len(train), "test_packets": len(test),
        "train_anchors": len(anchors), "cell_supported": counts["cell_supported"],
        "unknown_anchor": counts["unknown_anchor"],
        "anchor_mae_db": sum(map(abs, ea))/len(ea),
        "anchor_rmse_db": math.sqrt(sum(x*x for x in ea)/len(ea)),
        "spatial_mae_db": sum(map(abs, es))/len(es),
        "spatial_rmse_db": math.sqrt(sum(x*x for x in es)/len(es)),
        "weak_packets": counts["weak_packets"],
        "route_observed_packet_counts": {k: dict(v) for k, v in routes.items()},
    }


def assert_match(actual, expected):
    if isinstance(expected, dict):
        if set(actual) != set(expected):
            raise AssertionError("Result keys differ")
        for key in expected:
            assert_match(actual[key], expected[key])
    elif isinstance(expected, float):
        if not math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12):
            raise AssertionError(f"Numerical replay mismatch: {actual} != {expected}")
    elif actual != expected:
        raise AssertionError(f"Replay mismatch: {actual} != {expected}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    ref = json.loads(REFERENCE.read_text(encoding="utf-8"))
    data = {}
    for item in ref["manifest"]:
        path = args.data_dir / item["path"]
        if args.download and not path.exists():
            url = ("https://raw.githubusercontent.com/" + ref["source_repo"] + "/"
                   + ref["source_commit"] + "/" + quote(item["path"]))
            with urlopen(url, timeout=120) as source:
                raw = source.read(item["bytes"] + 1)
            # Verify before writing, and do not silently replace any local input.
            read_recording(raw, item, ref["protocol"][item["split"]+"_day"])
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        data[(item["radio"], item["split"])] = read_recording(
            path.read_bytes(), item, ref["protocol"][item["split"]+"_day"],
        )
    strata = {radio: {} for radio in ("BLE", "WiFi")}
    result = {radio: evaluate(data[(radio, "train")], data[(radio, "test")], diagnostics=strata[radio])
              for radio in ("BLE", "WiFi")}
    # Never publish a successful replay flag before numerical verification.
    assert_match(result, ref["results"])
    report = {**ref, "results": result, "independent_python_replay": True,
              "support_strata": strata,
              "support_scope": "Fit-day support only; packet-weighted errors on received RSSI, not delivery probability, measured energy or independent trials."}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    encoded = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
    args.output.write_text(encoded, encoding="utf-8")
    print(encoded)


if __name__ == "__main__":
    main()
