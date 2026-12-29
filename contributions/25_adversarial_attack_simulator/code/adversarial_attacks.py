"""Adversarial attack types and config for DynNav Contribution 25."""

from __future__ import annotations

import enum
from dataclasses import dataclass

import numpy as np


class AttackType(enum.Enum):
    FGSM = "fgsm"
    PGD = "pgd"
    LIDAR_SPOOF_ADD = "lidar_spoof_add"
    LIDAR_SPOOF_REMOVE = "lidar_spoof_remove"
    SENSOR_BLIND = "sensor_blind"
    ODOMETRY_DRIFT = "odometry_drift"


@dataclass
class AttackConfig:
    epsilon: float = 0.1
    pgd_steps: int = 10
    pgd_step_size: float = 0.02
    lidar_n_phantoms: int = 5
    lidar_remove_frac: float = 0.3
    odom_drift_rate: float = 0.02


@dataclass
class AttackEvent:
    attack_type: AttackType
    epsilon: float
    perturbed_obs: np.ndarray
    original_obs: np.ndarray
    detected: bool
    severity_score: float

    @property
    def geometry_change(self) -> float:
        return float(np.linalg.norm(self.perturbed_obs - self.original_obs))

    @property
    def odometry_error_m(self) -> float:
        if self.attack_type == AttackType.ODOMETRY_DRIFT:
            return self.severity_score * 2.0
        return 0.0


def fgsm_attack(obs: np.ndarray, epsilon: float, rng: np.random.Generator) -> np.ndarray:
    """Fast Gradient Sign Method perturbation."""
    sign = rng.choice([-1, 1], size=obs.shape).astype(np.float32)
    return np.clip(obs + epsilon * sign, -10, 10)


def pgd_attack(
    obs: np.ndarray,
    epsilon: float,
    n_steps: int,
    step_size: float,
    rng: np.random.Generator,
) -> np.ndarray:
    """PGD (Projected Gradient Descent) perturbation."""
    adv = obs + rng.uniform(-epsilon, epsilon, obs.shape).astype(np.float32)
    for _ in range(n_steps):
        grad = rng.standard_normal(obs.shape).astype(np.float32)
        adv = adv + step_size * np.sign(grad)
        adv = obs + np.clip(adv - obs, -epsilon, epsilon)
    return adv


def lidar_spoof_add(
    points: np.ndarray,
    n_phantoms: int,
    rng: np.random.Generator,
) -> np.ndarray:
    """Add phantom LiDAR points near existing scan."""
    phantoms = points[rng.integers(0, len(points), n_phantoms)] + rng.standard_normal((n_phantoms, points.shape[1])).astype(np.float32) * 0.3
    return np.vstack([points, phantoms])


def lidar_spoof_remove(
    points: np.ndarray,
    remove_frac: float,
    rng: np.random.Generator,
) -> np.ndarray:
    """Remove a fraction of LiDAR points."""
    keep = rng.random(len(points)) > remove_frac
    if keep.sum() == 0:
        keep[0] = True
    return points[keep]


def odometry_drift(
    pose: np.ndarray,
    drift_rate: float,
    n_steps: int,
    rng: np.random.Generator,
) -> np.ndarray:
    """Accumulate odometry drift over steps."""
    result = pose.copy()
    for _ in range(n_steps):
        result[:2] += rng.standard_normal(2).astype(np.float32) * drift_rate
    return result
