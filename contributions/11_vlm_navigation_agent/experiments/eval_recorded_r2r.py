"""Replay the C11 language-only R2R audit; no RGB or VLM inference."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from pathlib import Path
from statistics import median
from urllib.request import urlopen

REFERENCE = Path(__file__).resolve().parents[3] / "evidence/c11_r2r_annotation_context_2026-12-10.json"


def mean(values):
    values = list(values)
    return sum(values) / len(values)


def evaluate(raws):
    if len(raws) != 2:
        raise ValueError("Expected development and held-out annotation files")
    ids, groups, excluded = set(), [], 0
    for i, raw in enumerate(raws):
        rows = []
        data = json.loads(raw)
        if not isinstance(data, list) or not data:
            raise ValueError("Expected nonempty annotation array")
        for obj in data:
            if not isinstance(obj, dict):
                raise ValueError("Invalid annotation object")
            scan, ident, distance = obj["scan"], obj["path_id"], obj["distance"]
            instructions, path = obj["instructions"], obj["path"]
            if (not isinstance(scan, str) or not scan.strip() or type(ident) is not int or ident in ids
                    or type(distance) not in (int, float) or not math.isfinite(distance) or distance <= 0
                    or not isinstance(path, list) or not path
                    or any(not isinstance(node, str) or not node.strip() for node in path)
                    or not isinstance(instructions, list)
                    or any(not isinstance(x, str) or not x.strip() for x in instructions)):
                raise ValueError("Invalid annotation")
            ids.add(ident)
            if i == 0 and ident == 757 and len(instructions) == 4:
                excluded += 1
                continue
            if len(instructions) != 3:
                raise ValueError("Unexpected instruction count")
            words = mean(len(re.findall(r"[A-Za-z0-9]+", x)) for x in instructions)
            rows.append((scan, words, distance))
        groups.append(rows)
    if excluded != 1:
        raise ValueError("Frozen schema exclusion not reproduced")
    dev, held = groups
    ds, hs = {x[0] for x in dev}, {x[0] for x in held}
    if not dev or not held:
        raise ValueError("Empty development or held-out cohort")
    if ds & hs:
        raise ValueError("Building overlap")
    mx, my = mean(x[1] for x in dev), mean(x[2] for x in dev)
    variance = sum((x-mx)**2 for _, x, _ in dev)
    if variance <= 0 or not math.isfinite(variance):
        raise ValueError("Degenerate development word-count variance")
    slope = sum((x-mx)*(y-my) for _, x, y in dev) / variance
    intercept = my-slope*mx
    center = median(x[2] for x in dev)
    models = {"median": lambda x: center, "word_count": lambda x: max(0, intercept+slope*x)}
    def metrics(rows):
        result = {}
        for name, predictor in models.items():
            errors = [predictor(x)-y for _, x, y in rows]
            result[name] = dict(mae_m=mean(map(abs, errors)),
                                rmse_m=math.sqrt(mean(e*e for e in errors)),
                                mean_signed_error_m=mean(errors))
        return result
    per_scan = {}
    for scan in sorted(hs):
        rows = [r for r in held if r[0] == scan]
        per_scan[scan] = dict(routes=len(rows), models=metrics(rows))
    return dict(counts=dict(development_routes=len(dev), development_scans=len(ds),
                            evaluation_routes=len(held), evaluation_scans=len(hs),
                            instructions=3*(len(dev)+len(held)), excluded_development_routes=excluded),
                fit=dict(median_m=center, slope_m_per_word=slope, intercept_m=intercept),
                results=dict(overall=metrics(held), per_scan=per_scan,
                             macro_scan_mae_m={k: mean(v["models"][k]["mae_m"] for v in per_scan.values())
                                               for k in models}))


def compare(a, b):
    if isinstance(b, dict):
        if not isinstance(a, dict) or a.keys() != b.keys():
            raise AssertionError("Mismatched keys")
        for key in b:
            compare(a[key], b[key])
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
    raws = []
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
            raise ValueError("Source identity mismatch")
        if args.download and not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        raws.append(raw)
    actual = evaluate(raws)
    compare(actual, {k: ref[k] for k in ("counts", "fit", "results")})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump({**ref, **actual, "independent_python_replay": True}, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
