"""Recoverability theory for DynNav Contribution 27.

Implements the DynNav cost function:
    c(z, z') = d(x, x') + λ(1 - R(z'))

where R(z') = Pr(z' → S | G_ω, H) is the returnability estimate.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


@dataclass
class RecoverabilityConfig:
    lambda_weight: float = 0.5
    history_len: int = 10
    sigma_rbf: float = 1.0
    n_mc_samples: int = 50
    seed: int = 27


class ReturnabilityEstimator:
    """Estimates R(z') = Pr(z' → S | G_ω, H) via RBF kernel over history."""

    def __init__(self, cfg: RecoverabilityConfig) -> None:
        self.cfg = cfg
        self.rng = np.random.default_rng(cfg.seed)
        self._history: list[tuple[np.ndarray, float]] = []

    def add_to_history(self, pos: np.ndarray, returned: float) -> None:
        self._history.append((pos.copy(), returned))
        if len(self._history) > self.cfg.history_len:
            self._history.pop(0)

    def estimate(self, pos: np.ndarray) -> float:
        """R(pos) in [0, 1]."""
        if not self._history:
            return 0.5
        weights = []
        values = []
        for hist_pos, hist_ret in self._history:
            dist = float(np.linalg.norm(pos - hist_pos))
            w = math.exp(-0.5 * (dist / self.cfg.sigma_rbf) ** 2)
            weights.append(w)
            values.append(hist_ret)
        w_arr = np.array(weights)
        v_arr = np.array(values)
        total_w = w_arr.sum()
        if total_w < 1e-10:
            return 0.5
        return float(np.clip((w_arr * v_arr).sum() / total_w, 0.0, 1.0))

    def mc_estimate(self, pos: np.ndarray) -> tuple[float, float]:
        """Monte Carlo estimate with uncertainty (mean, std)."""
        K = self.cfg.n_mc_samples
        samples = []
        for _ in range(K):
            noise = self.rng.standard_normal(len(pos)).astype(np.float32) * 0.05
            samples.append(self.estimate(pos + noise))
        return float(np.mean(samples)), float(np.std(samples))


class RecoverabilityMeasure:
    """DynNav augmented cost c(z, z') = d(x, x') + λ(1 - R(z'))."""

    def __init__(self, cfg: RecoverabilityConfig | None = None) -> None:
        self.cfg = cfg or RecoverabilityConfig()
        self.estimator = ReturnabilityEstimator(self.cfg)

    @property
    def lambda_weight(self) -> float:
        return self.cfg.lambda_weight

    def distance(self, pos_a: np.ndarray, pos_b: np.ndarray) -> float:
        return float(np.linalg.norm(pos_a - pos_b))

    def returnability(self, pos: np.ndarray) -> float:
        return self.estimator.estimate(pos)

    def augmented_cost(self, pos_a: np.ndarray, pos_b: np.ndarray) -> float:
        """c(z, z') = d(x, x') + λ(1 - R(z'))."""
        d = self.distance(pos_a, pos_b)
        R = self.returnability(pos_b)
        return d + self.cfg.lambda_weight * (1.0 - R)

    def path_cost(self, waypoints: list[np.ndarray]) -> float:
        """Total augmented cost along a path."""
        if len(waypoints) < 2:
            return 0.0
        return sum(
            self.augmented_cost(waypoints[i], waypoints[i + 1])
            for i in range(len(waypoints) - 1)
        )

    def safe_path_vs_short_path(
        self,
        start: np.ndarray,
        goal: np.ndarray,
        candidates: list[np.ndarray],
    ) -> dict[str, float]:
        """Compare direct path vs. returnability-aware detour."""
        direct = [start, goal]
        direct_cost = self.path_cost(direct)
        direct_geom = self.distance(start, goal)

        best_aug_cost = direct_cost
        best_path_len = direct_geom
        for mid in candidates:
            path = [start, mid, goal]
            aug = self.path_cost(path)
            geom = self.distance(start, mid) + self.distance(mid, goal)
            if aug < best_aug_cost:
                best_aug_cost = aug
                best_path_len = geom

        return {
            "direct_aug_cost": direct_cost,
            "best_aug_cost": best_aug_cost,
            "direct_geom": direct_geom,
            "best_geom": best_path_len,
            "cost_reduction": direct_cost - best_aug_cost,
        }

    def lambda_sensitivity(
        self, pos_a: np.ndarray, pos_b: np.ndarray, lambdas: list[float]
    ) -> list[dict[str, float]]:
        """Sweep λ and report augmented cost at each value."""
        results = []
        d = self.distance(pos_a, pos_b)
        R = self.returnability(pos_b)
        for lam in lambdas:
            cost = d + lam * (1.0 - R)
            results.append({
                "lambda": lam,
                "distance": d,
                "returnability": R,
                "augmented_cost": cost,
                "penalty": lam * (1.0 - R),
            })
        return results
