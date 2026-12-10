"""Offline NAVBOT25 scenario-label audit; never downloads or generates observations.

Manifest entries must describe complete, independently documented original captures.
A curated manifest is a human provenance assertion, not proof of capture independence.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
from statistics import median

FEATURES = (
    "Flow Duration", "Tot Fwd Pkts", "Tot Bwd Pkts",
    "Fwd Pkt Len Mean", "Bwd Pkt Len Mean",
)
ALPHA = 0.05
MODELS = ("duration", "robust_multivariate")


def read_groups(manifest, root):
    if manifest.get("dataset_doi") != "10.5281/zenodo.18210878":
        raise ValueError("This evaluator accepts NAVBOT25 only")
    for key in ("version", "license", "source_url", "boundary_evidence"):
        if not isinstance(manifest.get(key), str) or not manifest[key].strip():
            raise ValueError("Missing provenance: " + key)
    if manifest.get("partition_unit") != "original_complete_capture":
        raise ValueError("Only documented complete captures are supported")
    ids, digests, groups = set(), set(), []
    label_map = manifest["label_map"]
    if not label_map or any(type(v) is not bool for v in label_map.values()):
        raise ValueError("Explicit Boolean scenario label mapping required")
    for item in manifest["captures"]:
        group = item["capture_id"]
        digest = item["sha256"]
        split = item["split"]
        if not group or group in ids or digest in digests:
            raise ValueError("Duplicate capture identity or content")
        if split not in ("development", "calibration", "evaluation"):
            raise ValueError("Invalid split")
        if not item.get("boundary_reference") or item.get("whole_capture") is not True:
            raise ValueError("Incomplete capture provenance")
        path = (root / item["path"]).resolve()
        if not path.is_relative_to(root.resolve()) or path.suffix.lower() != ".csv":
            raise ValueError("Invalid local input path")
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("Input SHA-256 mismatch: " + group)
        ids.add(group)
        digests.add(digest)
        rows, invalid, total = [], 0, 0
        with io.StringIO(raw.decode("utf-8-sig"), newline="") as stream:
            reader = csv.reader(stream)
            header = [x.strip() for x in next(reader)]
            if len(set(header)) != len(header):
                raise ValueError("Duplicate column name")
            indexes = [header.index(x) for x in FEATURES]
            li = header.index("Label")
            for row in reader:
                total += 1
                if len(row) != len(header):
                    raise ValueError("Malformed CSV row")
                label = row[li].strip()
                if label not in label_map:
                    raise ValueError("Unknown scenario label")
                truth = label_map[label]
                if split != "evaluation" and truth:
                    raise ValueError("Non-benign development/calibration capture")
                try:
                    values = tuple(float(row[i]) for i in indexes)
                except ValueError:
                    invalid += 1
                    continue
                if not all(math.isfinite(x) and x >= 0 for x in values):
                    invalid += 1
                    continue
                rows.append((values, truth))
        if not rows:
            raise ValueError("No valid observations in " + group)
        groups.append(dict(capture_id=group, split=split, rows=rows,
                           invalid_rows=invalid, total_rows=total))
    return groups


def fit(rows):
    if not rows:
        raise ValueError("Missing benign development observations")
    centers = [median(column) for column in zip(*rows, strict=True)]
    mads = [median(abs(v[i] - c) for v in rows) for i, c in enumerate(centers)]
    if not mads[0]:
        raise ValueError("Duration baseline has zero MAD; do not silently substitute")
    active = [i for i, scale in enumerate(mads) if scale > 0]
    if len(active) < 2:
        raise ValueError("Insufficient nonconstant robust features")
    return centers, mads, active


def score(values, fitted, model):
    centers, mads, active = fitted
    indices = [0] if model == "duration" else active
    scores = [abs(values[i] - centers[i]) / mads[i] for i in indices]
    if not all(math.isfinite(x) for x in scores):
        raise ValueError("Nonfinite anomaly score")
    return max(scores)


def threshold(scores):
    ordered = sorted(scores)
    # Strictly greater than threshold is anomalous; ties are benign.
    # Empirical calibration quantile, not a row-IID conformal guarantee.
    if len(ordered) < 20:
        raise ValueError("At least 20 calibration observations required")
    return ordered[math.ceil((1 - ALPHA) * len(ordered)) - 1]


def ratio(a, b):
    return a / b if b else None


def evaluate(groups):
    by_split = {s: [g for g in groups if g["split"] == s]
                for s in ("development", "calibration", "evaluation")}
    if not all(by_split.values()):
        raise ValueError("Three disjoint capture partitions required")
    development = [x for g in by_split["development"] for x, _ in g["rows"]]
    calibration = [x for g in by_split["calibration"] for x, _ in g["rows"]]
    held = by_split["evaluation"]
    if not any(all(not y for _, y in g["rows"]) for g in held):
        raise ValueError("Independent benign evaluation capture required")
    if not any(y for g in held for _, y in g["rows"]):
        raise ValueError("Anomalous scenario evaluation capture required")
    fitted = fit(development)
    result = {}
    for model in MODELS:
        cutoff = threshold([score(x, fitted, model) for x in calibration])
        reports = []
        for g in held:
            tp = tn = fp = fn = 0
            for values, truth in g["rows"]:
                pred = score(values, fitted, model) > cutoff
                tp += int(pred and truth)
                fp += int(pred and not truth)
                tn += int(not pred and not truth)
                fn += int(not pred and truth)
            reports.append(dict(capture_id=g["capture_id"], tp=tp, fp=fp, tn=tn, fn=fn,
                                valid_rows=len(g["rows"]), invalid_rows=g["invalid_rows"],
                                total_rows=g["total_rows"], fpr=ratio(fp, fp + tn),
                                recall=ratio(tp, tp + fn), precision=ratio(tp, tp + fp)))
        macro = {}
        for key in ("fpr", "recall", "precision"):
            values = [g[key] for g in reports if g[key] is not None]
            macro[key] = dict(mean=ratio(sum(values), len(values)), captures=len(values))
        result[model] = dict(threshold=cutoff, captures=reports, macro=macro)
    return dict(models=result, features=list(FEATURES), alpha=ALPHA,
                development_medians=fitted[0], development_mads=fitted[1],
                excluded_zero_mad=[FEATURES[i] for i in range(len(FEATURES))
                                   if i not in fitted[2]],
                partition_audit=[dict(capture_id=g["capture_id"], split=g["split"],
                                      total_rows=g["total_rows"], invalid_rows=g["invalid_rows"],
                                      valid_rows=len(g["rows"])) for g in groups],
                label_scope="scenario association, not event-level attack truth",
                delay_available=False, physical_mitigation_validated=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    manifest_bytes = args.manifest.read_bytes()
    manifest = json.loads(manifest_bytes.decode("utf-8"))
    report = evaluate(read_groups(manifest, args.data_dir))
    report["manifest_sha256"] = hashlib.sha256(manifest_bytes).hexdigest()
    report["provenance_review"] = "capture boundaries supplied by manifest; not independently certified"
    report["dataset_doi"] = manifest["dataset_doi"]
    # No success report until every validation step finishes.
    encoded = json.dumps(report, indent=2, allow_nan=False) + "\n"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        stream.write(encoded)


if __name__ == "__main__":
    main()
