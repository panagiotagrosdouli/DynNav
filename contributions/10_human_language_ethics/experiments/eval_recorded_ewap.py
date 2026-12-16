"""Replay the frozen C10 EWAP pedestrian-only diagnostic; no generated data."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from urllib.request import urlopen

REFERENCE = Path(__file__).resolve().parents[3] / "evidence/c10_ewap_pedestrian_context_2026-12-10.json"


def analyze(raw, step):
    if isinstance(step, bool) or not isinstance(step, int) or step <= 0:
        raise ValueError("Frame step must be a positive integer")
    frames, tracks = {}, set()
    rows = 0
    for line in raw.decode("ascii").splitlines():
        if not line.strip():
            continue
        v = list(map(float, line.split()))
        if len(v) != 8 or not all(map(math.isfinite, v)) or not v[0].is_integer() or not v[1].is_integer():
            raise ValueError("Malformed annotation")
        t, ident = map(int, v[:2])
        frame = frames.setdefault(t, {})
        if ident in frame:
            raise ValueError("Duplicate track-frame")
        frame[ident] = (v[2], v[4])
        tracks.add(ident)
        rows += 1
    triples = n = nn = 0
    metrics = {k: dict(pos_abs=0., pos_sq=0., nn_signed=0., nn_abs=0.,
                       tp=0, fp=0, tn=0, fn=0)
               for k in ("stationary", "constant_velocity")}
    for t in sorted(frames):
        if t-step not in frames or t+step not in frames:
            continue
        prev, cur, nxt = (frames[t-step], frames[t], frames[t+step])
        ids = sorted(prev.keys() & cur.keys() & nxt.keys())
        if not ids:
            continue
        triples += 1
        n += len(ids)
        if len(ids) >= 2:
            nn += len(ids)
        truth = [nxt[i] for i in ids]
        predictions = {
            "stationary": [cur[i] for i in ids],
            "constant_velocity": [tuple(2*a-b for a, b in zip(cur[i], prev[i], strict=True)) for i in ids],
        }
        for name, pred in predictions.items():
            m = metrics[name]
            for i, point in enumerate(pred):
                error = math.dist(point, truth[i])
                if not math.isfinite(error) or not math.isfinite(error * error):
                    raise ValueError("Nonfinite prediction error")
                m["pos_abs"] += error
                m["pos_sq"] += error**2
                if len(ids) < 2:
                    continue
                d = min(math.dist(point, p) for j, p in enumerate(pred) if j != i)
                y = min(math.dist(truth[i], p) for j, p in enumerate(truth) if j != i)
                if not math.isfinite(d) or not math.isfinite(y):
                    raise ValueError("Nonfinite neighbor distance")
                m["nn_signed"] += d-y
                m["nn_abs"] += abs(d-y)
                m[("tp" if y < 1 else "fp") if d < 1 else ("fn" if y < 1 else "tn")] += 1
    if not n or not nn:
        raise ValueError("Insufficient eligible observations")
    return dict(rows=rows, unique_tracks=len(tracks), frames=len(frames),
                eligible_triples=triples, scored_track_frames=n,
                neighbor_scored_track_frames=nn, models={
                    k: dict(position_mae_m=m["pos_abs"]/n,
                            position_rmse_m=math.sqrt(m["pos_sq"]/n),
                            nearest_signed_error_m=m["nn_signed"]/nn,
                            nearest_mae_m=m["nn_abs"]/nn,
                            **{q: m[q] for q in ("tp", "fp", "tn", "fn")})
                    for k, m in metrics.items()})


def compare(a, b):
    if isinstance(b, dict):
        if not isinstance(a, dict) or a.keys() != b.keys():
            raise AssertionError("Result keys differ")
        for k in b:
            compare(a[k], b[k])
    elif isinstance(b, float):
        if isinstance(a, bool) or not isinstance(a, (int, float)) or not math.isclose(a, b, rel_tol=1e-10, abs_tol=1e-12):
            raise AssertionError((a, b))
    elif type(a) is not type(b) or a != b:
        raise AssertionError((a, b))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    ref = json.loads(REFERENCE.read_text())
    source = ref["source"]
    results = {}
    for item in source["files"]:
        path = args.data_dir / item["path"]
        if args.download and not path.exists():
            url = f'https://raw.githubusercontent.com/{source["repository"]}/{source["commit"]}/{item["path"]}'
            with urlopen(url, timeout=120) as stream:
                raw = stream.read(item["bytes"] + 1)
        else:
            raw = path.read_bytes()
        digest = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
        if len(raw) != item["bytes"] or digest != item["git_blob"]:
            raise ValueError("Original source blob mismatch")
        if args.download and not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        results[item["scene"]] = analyze(raw, item["step"])
    compare(results, ref["results"])
    report = dict(ref, results=results, independent_python_replay=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
