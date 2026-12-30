"""Randomised recovery of an injected mechanism fault in the C14 SCM.

Each episode draws nominal unit-variance noise for every node and adds one shock
to one node. Methods see node values only, optionally with measurement noise,
never the injected noise or the label. The SCM is hand-specified and known to the
methods: this measures recovery under a correct model, not causal discovery.

    python contributions/14_causal_risk_attribution/experiments/eval_root_cause_recovery.py --out recovery.csv
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from causal_risk import NavigationSCM  # noqa: E402

NEUTRAL = {"sensor_noise": 0.0, "localization_error": 0.0, "map_accuracy": 1.0,
           "obstacle_detection": 1.0, "path_risk": 0.0}
CAUSES = tuple(NEUTRAL)


def zero_intervention(scm, values, _std):
    return scm.root_cause_ranking(scm.abduct_noise(values), n_samples=1)


def neutral_intervention(scm, values, _std):
    noise = scm.abduct_noise(values)
    scores = {c: values["collision"] - scm.counterfactual_query(noise, {c: NEUTRAL[c]})["collision"] for c in CAUSES}
    return sorted(scores.items(), key=lambda item: -item[1])


def outcome_magnitude(_scm, values, _std):
    return sorted(((c, abs(values[c] - NEUTRAL[c])) for c in CAUSES), key=lambda item: -item[1])


def mechanism_anomaly(scm, values, std):
    return scm.mechanism_anomaly_ranking(values, measurement_std=std)


METHODS = {"outcome_magnitude": outcome_magnitude, "zero_intervention": zero_intervention,
           "neutral_intervention": neutral_intervention, "mechanism_anomaly": mechanism_anomaly}


def evaluate(episodes: int, seed: int, shock: tuple[float, float], measurement_std: float) -> list[dict]:
    scm = NavigationSCM()
    rng = np.random.default_rng(seed)
    hits = {m: {c: [] for c in CAUSES} for m in METHODS}
    ranks = {m: [] for m in METHODS}
    for episode in range(episodes):
        cause = CAUSES[episode % len(CAUSES)]
        noise = {name: float(rng.standard_normal()) for name in scm.nodes}
        noise[cause] += float(rng.choice([-1, 1]) * rng.uniform(*shock))
        truth = scm.observational_query(noise)
        values = {name: v + float(rng.normal(0, measurement_std)) for name, v in truth.items()}
        for method, rank in METHODS.items():
            order = [name for name, _ in rank(scm, values, measurement_std)]
            hits[method][cause].append(order[0] == cause)
            ranks[method].append(order.index(cause) + 1)
    rows = []
    for method in METHODS:
        flat = [h for c in CAUSES for h in hits[method][c]]
        p = float(np.mean(flat))
        rows.append({"method": method, "measurement_std": measurement_std, "episodes": episodes,
                     "top1_accuracy": p, "top1_standard_error": float(np.sqrt(p * (1 - p) / len(flat))),
                     "mean_true_cause_rank": float(np.mean(ranks[method])), "chance_top1": 1 / len(CAUSES),
                     **{f"top1_{c}": float(np.mean(hits[method][c])) for c in CAUSES}})
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--episodes", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--shock", type=float, nargs=2, default=(3.0, 6.0))
    parser.add_argument("--measurement-std", type=float, nargs="+", default=[0.0, 0.02, 0.05, 0.1])
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.episodes < len(CAUSES):
        parser.error("--episodes must cover every cause")
    rows = [row for std in args.measurement_std for row in evaluate(args.episodes, args.seed, tuple(args.shock), std)]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print(f"noise={row['measurement_std']:<5} {row['method']:<21} top1={row['top1_accuracy']:.3f} "
              f"rank={row['mean_true_cause_rank']:.2f}  " + " ".join(f"{c}={row[f'top1_{c}']:.2f}" for c in CAUSES))


if __name__ == "__main__":
    main()
