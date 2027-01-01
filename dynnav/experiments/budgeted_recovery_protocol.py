"""Frozen exploratory synthetic protocol; no physical or holdout claims.

80 seeds per graph family, budgets 1..5, four weighted fixed hidden worlds.
Exact paired fixed/adaptive/clairvoyant probabilities; bootstrap by whole seed
at budget 4 (2000 draws). No tuning or exclusions. Timing is descriptive.
"""

import csv
import hashlib
import json
import random
import statistics
import time
from pathlib import Path

from dynnav.recovery_policy_reference import recovery_bounds

FAMILIES = {
    "fork": ((0, 1), (0, 2), (1, 3), (2, 3)),
    "bottleneck": ((0, 1), (0, 2), (1, 2), (2, 3)),
    "cycle": ((0, 1), (0, 2), (1, 0), (1, 3), (2, 1), (2, 3)),
}


def main(out):
    """Command line."""
    out.mkdir(parents=True, exist_ok=True)
    rows, summary = [], {}
    for family_id, (name, links) in enumerate(FAMILIES.items()):
        selected, started = [], time.perf_counter()
        for seed in range(80):
            rng = random.Random(10000 * family_id + seed)
            edges = tuple((u, v, rng.randint(1, 2)) for u, v in links)
            worlds = tuple((rng.randint(1, 4), {i for i in range(len(edges)) if rng.random() < .6})
                           for _ in range(4))
            previous = 0
            for budget in range(1, 6):
                r = recovery_bounds(range(4), edges, worlds, 0, {3}, budget)
                assert r.fixed_path <= r.adaptive <= r.clairvoyant
                assert r.adaptive >= previous
                previous = r.adaptive
                rows.append([name, seed, budget, str(r.fixed_path), str(r.adaptive),
                             str(r.clairvoyant), r.adaptive_states])
                if budget == 4:
                    selected.append((float(r.adaptive-r.fixed_path), float(r.clairvoyant-r.adaptive)))
        elapsed = time.perf_counter() - started
        rng = random.Random(9000 + family_id)
        boot = [[], []]
        for _ in range(2000):
            sample = [selected[rng.randrange(len(selected))] for _ in selected]
            for i in range(2):
                boot[i].append(statistics.mean(v[i] for v in sample))
        summary[name] = {
            "mean_gaps": [statistics.mean(v[i] for v in selected) for i in range(2)],
            "positive_gaps": [sum(v[i] > 0 for v in selected) for i in range(2)],
            "bootstrap_percentile_95": [[sorted(b)[50], sorted(b)[1949]] for b in boot],
            "elapsed_s": elapsed,
        }
    path = out / "trials.csv"
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["family", "seed", "budget", "fixed", "adaptive", "clairvoyant", "states"])
        writer.writerows(rows)
    report = {"rows": len(rows), "trials_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
              "gap_order": ["adaptive_minus_fixed", "clairvoyant_minus_adaptive"],
              "summary_budget_4": summary}
    (out / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    main(parser.parse_args().out)
