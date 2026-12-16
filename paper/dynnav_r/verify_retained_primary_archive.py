"""Read-only independent audit of the frozen publication archive (artifact 10865996586)."""

import argparse
import collections
import csv
import hashlib
import io
import json
import math
import random
import statistics
import zipfile
from pathlib import Path


DIGEST = "0c9c9cf46f4fd81034f6e91381cd298b1ff0071d5658c50cada4a22afc624958"
REVISION = "d8625dc1032da07ec26eaeeb8766a76f07f08cfe"
PLANNERS = ("shortest", "state_only_exact", "state_only_single", "history_exact")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def close(a, b):
    return math.isclose(a, b, rel_tol=0, abs_tol=1e-10)


def rows(archive, name):
    with io.TextIOWrapper(archive.open(name), encoding="utf-8") as stream:
        yield from csv.DictReader(stream)


def quantile(values, q):
    index = (len(values) - 1) * q
    lo, hi = math.floor(index), math.ceil(index)
    return values[lo] + (index - lo) * (values[hi] - values[lo])


def audit(path):
    require(hashlib.sha256(path.read_bytes()).hexdigest() == DIGEST, "Archive digest mismatch")
    with zipfile.ZipFile(path) as archive:
        require(archive.testzip() is None, "Archive CRC mismatch")
        require(archive.read("source_revision.txt").decode().strip() == REVISION,
                "Source revision mismatch")
        records = collections.defaultdict(dict)
        for row in rows(archive, "unavoidable_96/trials.csv"):
            key = row["scenario"], int(row["seed"])
            planner = row["planner"]
            require(planner not in records[key], "Duplicate planner record")
            require(row["return_infeasible"] in ("True", "False"), "Non-binary outcome")
            records[key][planner] = (
                row["return_infeasible"] == "True", int(row["path_length"]),
                float(row["final_exact_return_probability"]), int(row["activated_closure_count"]),
                row["activated_hazard_indices"], int(row["realized_closure_count"]),
            )
        expected = {(f"frozen_{i:02d}", s) for i in range(96) for s in range(250)}
        require(set(records) == expected, "Scenario/seed coverage mismatch")
        require(all(set(v) == set(PLANNERS) for v in records.values()), "Missing planner record")
        source = json.loads(archive.read("unavoidable_96/summary.json"))["aggregate"]
        result = {}
        for planner in PLANNERS:
            data = [v[planner] for v in records.values()]
            result[planner] = {
                "trials": len(data), "failures": sum(r[0] for r in data),
                "mean_return_infeasible_rate": statistics.mean(r[0] for r in data),
                "mean_path_length": statistics.mean(r[1] for r in data),
                "mean_final_exact_return_probability": statistics.mean(r[2] for r in data),
                "mean_activated_closure_count": statistics.mean(r[3] for r in data),
            }
            for k, v in result[planner].items():
                if k != "failures":
                    require(close(v, source[planner][k]), f"Aggregate mismatch: {planner}/{k}")
        require(all(v["shortest"] == v["state_only_exact"] == v["state_only_single"]
                    for v in records.values()), "Retained control equivalence mismatch")
        paired = collections.Counter((v["state_only_exact"][0], v["history_exact"][0])
                                     for v in records.values())
        deltas = []
        for i in range(96):
            sample = [records[f"frozen_{i:02d}", s] for s in range(250)]
            a = sum(v["state_only_exact"][0] for v in sample)
            b = sum(v["history_exact"][0] for v in sample)
            deltas.append(b / 250 - a / 250)
        rng = random.Random(20260925)
        estimates = sorted(statistics.mean(rng.choices(deltas, k=96)) for _ in range(10000))
        ci = [estimates[250], estimates[9749]]
        require(all(close(a, b) for a, b in zip(ci, [-0.109, -0.04983333333333333])),
                "Bootstrap interval mismatch")
        counts = [sum(d < 0 for d in deltas), sum(d == 0 for d in deltas), sum(d > 0 for d in deltas)]
        require(counts == [36, 60, 0], "Scenario outcome mismatch")
        require([paired[True, True], paired[False, False], paired[True, False], paired[False, True]]
                == [15765, 5918, 2097, 220], "Paired outcome mismatch")
        timings = collections.defaultdict(dict)
        for row in rows(archive, "repeated_timings/trials.csv"):
            key = row["benchmark"], row["method"]
            repetition = int(row["repetition"])
            require(repetition not in timings[key], "Duplicate timing repetition")
            timings[key][repetition] = row
        require(set(timings) == {("oracle_h12", "exact"), ("oracle_h12", "critical_cut"),
                                 ("planner_m6", "shortest_augmented"), ("planner_m6", "history_cut"),
                                 ("planner_m6", "history_exact")}, "Timing coverage mismatch")
        timing_source = json.loads(archive.read("repeated_timings/summary.json"))
        timing_result = {}
        for (benchmark, method), data in sorted(timings.items()):
            require(set(data) == set(range(100)), "Timing repetition coverage mismatch")
            elapsed = sorted(float(r["elapsed_ms"]) for r in data.values())
            metrics = {"median_ms": statistics.median(elapsed), "p95_ms": quantile(elapsed, 0.95),
                       "iqr_ms": quantile(elapsed, 0.75) - quantile(elapsed, 0.25)}
            original = timing_source[benchmark][method]
            for k, v in metrics.items():
                require(close(v, original[k]), f"Timing mismatch: {benchmark}/{method}/{k}")
            if benchmark == "planner_m6":
                require(all(int(r["nodes_expanded"]) == original["nodes_expanded"]
                            and int(r["geometric_length"]) == original["geometric_length"]
                            for r in data.values()), "Planner timing metadata mismatch")
            timing_result[f"{benchmark}/{method}"] = metrics
        return {"passed": True, "sha256": DIGEST, "source_revision": REVISION,
                "raw_rows": sum(v["trials"] for v in result.values()), "matched_pairs": len(records),
                "planner_aggregates": result, "scenario_improved_tied_worse": counts,
                "bootstrap_95": ci, "both_fail": paired[True, True], "both_feasible": paired[False, False],
                "state_only_fails": paired[True, False], "history_fails": paired[False, True],
                "timing_rows": sum(map(len, timings.values())), "timings": timing_result}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    print(json.dumps(audit(parser.parse_args().archive), indent=2, allow_nan=False))
