"""Reproduce the recorded Intel scan novelty experiment; no generated scans."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

REFERENCE = Path(__file__).resolve().parents[3] / "evidence/c07_intel_recorded_novelty_2026-12-10.json"


def cell(x, y):
    return math.floor(x / .25), math.floor(y / .25)


def ray(x, y, xx, yy):
    dx, dy = abs(xx-x), -abs(yy-y)
    sx, sy = (1 if x < xx else -1), (1 if y < yy else -1)
    error = dx + dy
    while True:
        yield x, y
        if (x, y) == (xx, yy):
            return
        z = 2 * error
        if z >= dy:
            error += dy
            x += sx
        if z <= dx:
            error += dx
            y += sy


def parse(raw, source):
    if len(raw) != source["bytes"]:
        raise ValueError("Source size changed")
    if hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() != source["git_blob"]:
        raise ValueError("Source Git blob changed")
    scans = []
    for line in raw.decode("ascii").splitlines():
        if not line.startswith("FLASER "):
            continue
        t = line.split()
        n = int(t[1])
        if n != 180 or len(t) != 191:
            raise ValueError("Unexpected FLASER schema")
        ranges = list(map(float, t[2:n+2]))
        x, y, yaw = map(float, t[n+2:n+5])
        time = float(t[n+8])
        if not all(map(math.isfinite, [x, y, yaw, time, *ranges])):
            raise ValueError("Nonfinite scan")
        scans.append((time, len(scans), x, y, yaw, ranges))
    if len(scans) != 910:
        raise ValueError("Unexpected scan count")
    inversions = [{"index": i, "previous": scans[i-1][0], "current": s[0]}
                  for i, s in enumerate(scans) if i and s[0] < scans[i-1][0]]
    return sorted(scans, key=lambda s: (s[0], s[1])), inversions


def evaluate(scans):
    grid, rows, prefix = {}, [], []
    previous = 0
    for i, (time, source_index, x, y, yaw, ranges) in enumerate(scans):
        origin = cell(x, y)
        predicted, measured = set(), {}
        beams = 0
        for j in range(0, 180, 3):
            angle = yaw - math.pi/2 + j*math.pi/180
            c, s = math.cos(angle), math.sin(angle)
            for k in ray(*origin, *cell(x+8*c, y+8*s)):
                if grid.get(k) == 1:
                    break
                if k not in grid:
                    predicted.add(k)
            v = ranges[j]
            if v < .05:
                continue
            beams += 1
            d = min(v, 8)
            cells = list(ray(*origin, *cell(x+d*c, y+d*s)))
            for q, k in enumerate(cells):
                occupied = int(q == len(cells)-1 and v < 8)
                measured[k] = max(measured.get(k, 0), occupied)
        gain = sum(k not in grid for k in measured)
        if i < 455:
            prefix.append(gain)
        else:
            rows.append({"scan_index": i, "source_index": source_index,
                         "recorded_time": time, "valid_beams": beams,
                         "observed_new_cells": gain,
                         "optimistic_ray_score": len(predicted),
                         "previous_gain": previous,
                         "prefix_mean_gain": sum(prefix)/len(prefix)})
        grid.update(measured)
        previous = gain
    n = len(rows)
    metrics = {}
    for key in ("optimistic_ray_score", "previous_gain", "prefix_mean_gain"):
        errors = [r[key]-r["observed_new_cells"] for r in rows]
        metrics[key] = {"mae_cells": sum(map(abs, errors))/n,
                        "rmse_cells": math.sqrt(sum(e*e for e in errors)/n),
                        "mean_predicted_cells": sum(r[key] for r in rows)/n}
    total = sum(r["observed_new_cells"] for r in rows)
    return {"final_observed_cells": len(grid), "eval_new_cells": total,
            "eval_valid_beams": sum(r["valid_beams"] for r in rows),
            "mean_observed_gain": total/n, "metrics": metrics}, rows


def novelty_diagnostics(rows):
    """Descriptive held-out errors, without selecting a new viewpoint policy."""
    if not rows:
        raise ValueError("held-out scans required")
    result = {}
    for name in ("optimistic_ray_score", "previous_gain", "prefix_mean_gain"):
        errors = [r[name]-r["observed_new_cells"] for r in rows]
        result[name] = dict(n=len(errors), mean_signed_error_cells=sum(errors)/len(errors),
                            overprediction=sum(e>0 for e in errors),
                            underprediction=sum(e<0 for e in errors),
                            exact=sum(e==0 for e in errors))
        zero = [r[name] for r in rows if r["observed_new_cells"]==0]
        result[name]["zero_observed_gain"] = dict(n=len(zero),
            mean_prediction_cells=sum(zero)/len(zero) if zero else None)
    return result


def compare(actual, expected):
    if isinstance(expected, dict):
        if set(actual) != set(expected):
            raise AssertionError("Different keys")
        for key in expected:
            compare(actual[key], expected[key])
    elif isinstance(expected, list):
        if len(actual) != len(expected):
            raise AssertionError("Different lengths")
        for a, b in zip(actual, expected, strict=True):
            compare(a, b)
    elif isinstance(expected, float):
        if not math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12):
            raise AssertionError(f"Different value: {actual} != {expected}")
    elif actual != expected:
        raise AssertionError(f"Different value: {actual} != {expected}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-file", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    ref = json.loads(REFERENCE.read_text(encoding="utf-8"))
    src = ref["source"]
    if args.download and not args.source_file.exists():
        url = ("https://raw.githubusercontent.com/" + src["repository"] + "/"
               + src["commit"] + "/" + quote(src["path"]))
        with urlopen(url, timeout=120) as response:
            raw = response.read(src["bytes"] + 1)
        parse(raw, src)
        args.source_file.parent.mkdir(parents=True, exist_ok=True)
        args.source_file.write_bytes(raw)
    raw = args.source_file.read_bytes()
    scans, inversions = parse(raw, src)
    result, rows = evaluate(scans)
    # Never publish a successful replay flag before all verification checks.
    compare(inversions, ref["protocol"]["timestamp_inversions"])
    compare(result, ref["results"])
    compare(rows, ref["evaluation_rows"])
    report = {**ref, "source_sha256": hashlib.sha256(raw).hexdigest(),
              "results": result, "evaluation_rows": rows,
              "independent_python_replay": True,
              "held_out_novelty_diagnostics": novelty_diagnostics(rows),
              "diagnostic_scope": "Observed scan poses only; no counterfactual viewpoint outcomes or active exploration claim."}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
