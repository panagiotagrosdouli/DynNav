"""Recoverability theory benchmark for Contribution 27.

Sweeps λ over [0, 0.25, 0.5, 0.75, 1.0] and evaluates augmented cost,
path selection, and returnability estimates on synthetic scenarios.

Run from the repository root:

    python contributions/27_Recoverability_Theory/experiments/eval_recoverability_theory.py

Output:

    contributions/27_Recoverability_Theory/results/c27_recoverability_theory.csv
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

MODULE_ROOT = Path(__file__).resolve().parents[1]
if str(MODULE_ROOT) not in sys.path:
    sys.path.insert(0, str(MODULE_ROOT))

from code.recoverability_theory import RecoverabilityConfig, RecoverabilityMeasure  # noqa: E402

import numpy as np

RESULTS_DIR = Path("contributions/27_Recoverability_Theory/results")
DEFAULT_OUT = RESULTS_DIR / "c27_recoverability_theory.csv"
LAMBDAS = [0.0, 0.25, 0.5, 0.75, 1.0]


def build_scenario(seed: int = 27) -> tuple[np.ndarray, np.ndarray, list[np.ndarray], list[tuple[np.ndarray, float]]]:
    rng = np.random.default_rng(seed)
    start = np.array([0.0, 0.0], dtype=np.float32)
    goal = rng.uniform(2.0, 5.0, 2).astype(np.float32)
    # Candidate intermediate waypoints
    candidates = [rng.uniform(0.5, 4.5, 2).astype(np.float32) for _ in range(8)]
    # History: positions near start have high returnability, far ones low
    history = []
    for _ in range(10):
        pos = rng.uniform(-1, 1, 2).astype(np.float32)
        dist_to_start = float(np.linalg.norm(pos - start))
        returned = max(0.0, 1.0 - dist_to_start / 3.0 + rng.standard_normal() * 0.1)
        returned = float(np.clip(returned, 0, 1))
        history.append((pos, returned))
    return start, goal, candidates, history


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="C27 recoverability theory λ sweep.")
    parser.add_argument("--lambdas", nargs="+", type=float, default=LAMBDAS)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    start, goal, candidates, history = build_scenario()
    rows = []
    for lam in args.lambdas:
        cfg = RecoverabilityConfig(lambda_weight=lam)
        measure = RecoverabilityMeasure(cfg)
        for pos, ret in history:
            measure.estimator.add_to_history(pos, ret)

        R_goal = measure.returnability(goal)
        d_goal = measure.distance(start, goal)
        aug_cost = measure.augmented_cost(start, goal)
        comparison = measure.safe_path_vs_short_path(start, goal, candidates)

        rows.append({
            "lambda": lam,
            "distance_to_goal": round(d_goal, 4),
            "returnability_at_goal": round(R_goal, 4),
            "augmented_cost": round(aug_cost, 4),
            "penalty": round(lam * (1.0 - R_goal), 4),
            "direct_aug_cost": round(comparison["direct_aug_cost"], 4),
            "best_aug_cost": round(comparison["best_aug_cost"], 4),
            "cost_reduction": round(comparison["cost_reduction"], 4),
            "direct_geom": round(comparison["direct_geom"], 4),
            "best_geom": round(comparison["best_geom"], 4),
        })

    write_csv(args.out, rows)
    print(f"Saved C27 recoverability λ sweep to {args.out}")
    print(f"{'lambda':<8} {'d_goal':<8} {'R_goal':<8} {'aug_cost':<10} {'cost_red':<10}")
    for row in rows:
        print(
            f"{row['lambda']:<8.2f} {row['distance_to_goal']:<8.4f} {row['returnability_at_goal']:<8.4f} "
            f"{row['augmented_cost']:<10.4f} {row['cost_reduction']:<10.4f}"
        )


if __name__ == "__main__":
    main()
