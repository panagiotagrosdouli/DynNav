"""Adversarial attack types and config for DynNav Contribution 25.

Provides AttackConfig, AttackType, GradientAttacker, LiDARAttacker,
OdometrySpoofer, and RobustnessEvaluator.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Callable

import numpy as np


class AttackType(enum.Enum):
    FGSM = "fgsm"
    PGD = "pgd"
    LIDAR_SPOOF_ADD = "lidar_spoof_add"
    LIDAR_SPOOF_REMOVE = "lidar_spoof_remove"
    ODOM_DRIFT = "odometry_drift"
    SENSOR_BLIND = "sensor_blind"


@dataclass
class AttackConfig:
    attack_type: AttackType = AttackType.FGSM
    epsilon: float = 0.1
    pgd_steps: int = 10
    pgd_step_size: float = 0.02
    lidar_n_phantoms: int = 5
    lidar_remove_frac: float = 0.3
    odom_drift_rate: float = 0.02
    seed: int = 25


class GradientAttacker:
    """Gradient-based adversarial attacks (FGSM, PGD)."""

    def __init__(self, cfg: AttackConfig) -> None:
        self.cfg = cfg
        self.rng = np.random.default_rng(cfg.seed)

    def _numerical_grad(self, obs: np.ndarray, loss_fn: Callable) -> np.ndarray:
        eps = 1e-5
        grad = np.zeros_like(obs)
        for i in range(len(obs)):
            x_plus = obs.copy(); x_plus[i] += eps
            x_minus = obs.copy(); x_minus[i] -= eps
            grad[i] = (loss_fn(x_plus) - loss_fn(x_minus)) / (2 * eps)
        return grad

    def fgsm(self, obs: np.ndarray, loss_fn: Callable[[np.ndarray], float]) -> np.ndarray:
        """Fast Gradient Sign Method."""
        grad = self._numerical_grad(obs, loss_fn)
        return np.clip(obs + self.cfg.epsilon * np.sign(grad), obs - self.cfg.epsilon, obs + self.cfg.epsilon)

    def pgd(self, obs: np.ndarray, loss_fn: Callable[[np.ndarray], float]) -> np.ndarray:
        """Projected Gradient Descent attack."""
        adv = obs + self.rng.uniform(-self.cfg.epsilon, self.cfg.epsilon, obs.shape).astype(obs.dtype)
        for _ in range(self.cfg.pgd_steps):
            grad = self._numerical_grad(adv, loss_fn)
            adv = adv + self.cfg.pgd_step_size * np.sign(grad)
            adv = obs + np.clip(adv - obs, -self.cfg.epsilon, self.cfg.epsilon)
        return adv


class LiDARAttacker:
    """LiDAR point cloud attacks."""

    def __init__(self, cfg: AttackConfig) -> None:
        self.cfg = cfg
        self.rng = np.random.default_rng(cfg.seed)

    def spoof_add(self, pc: np.ndarray, robot_pos: np.ndarray) -> np.ndarray:
        """Add phantom points near the robot."""
        n = self.cfg.lidar_n_phantoms
        offsets = self.rng.standard_normal((n, pc.shape[1])).astype(pc.dtype) * 0.5
        phantoms = robot_pos[:pc.shape[1]] + offsets
        return np.vstack([pc, phantoms])

    def spoof_remove(self, pc: np.ndarray) -> np.ndarray:
        """Remove a fraction of points."""
        keep = self.rng.random(len(pc)) > self.cfg.lidar_remove_frac
        if keep.sum() == 0:
            keep[0] = True
        return pc[keep]

    def sensor_blind(self, pc: np.ndarray) -> np.ndarray:
        """Return empty point cloud (sensor blackout)."""
        return np.zeros((0, pc.shape[1]), dtype=pc.dtype)


class OdometrySpoofer:
    """Gradually drifts odometry reports."""

    def __init__(self, cfg: AttackConfig) -> None:
        self.cfg = cfg
        self.rng = np.random.default_rng(cfg.seed)
        self._active = False
        self._accumulated_drift = np.zeros(3, dtype=np.float32)
        self.total_drift_m: float = 0.0

    def activate(self) -> None:
        self._active = True

    def deactivate(self) -> None:
        self._active = False

    def corrupt(self, odom: np.ndarray) -> np.ndarray:
        if not self._active:
            return odom.copy()
        noise = self.rng.standard_normal(len(odom)).astype(odom.dtype) * self.cfg.odom_drift_rate
        self._accumulated_drift[:len(odom)] += noise
        self.total_drift_m = float(np.linalg.norm(self._accumulated_drift[:2]))
        return odom + noise


class RobustnessEvaluator:
    """Evaluate model robustness under multiple attack types."""

    def __init__(self, seed: int = 25) -> None:
        self.rng = np.random.default_rng(seed)

    def evaluate(
        self,
        obs_samples: list[np.ndarray],
        loss_fn: Callable[[np.ndarray], float],
        point_clouds: list[np.ndarray] | None = None,
    ) -> dict[str, float]:
        results: dict[str, float] = {}
        for attack_type in [AttackType.FGSM, AttackType.PGD]:
            cfg = AttackConfig(attack_type=attack_type, epsilon=0.1, pgd_steps=5, seed=self.rng.integers(0, 2**31))
            attacker = GradientAttacker(cfg)
            losses = []
            for obs in obs_samples:
                if attack_type == AttackType.FGSM:
                    adv = attacker.fgsm(obs, loss_fn)
                else:
                    adv = attacker.pgd(obs, loss_fn)
                losses.append(loss_fn(adv) - loss_fn(obs))
            results[attack_type.value + "_mean_loss_increase"] = float(np.mean(losses))

        if point_clouds:
            la_cfg = AttackConfig(attack_type=AttackType.LIDAR_SPOOF_ADD, lidar_n_phantoms=5, seed=42)
            la = LiDARAttacker(la_cfg)
            lr_cfg = AttackConfig(attack_type=AttackType.LIDAR_SPOOF_REMOVE, lidar_remove_frac=0.3, seed=42)
            lr = LiDARAttacker(lr_cfg)
            added_fracs = []
            removed_fracs = []
            for pc in point_clouds:
                spoofed = la.spoof_add(pc, np.zeros(pc.shape[1]))
                added_fracs.append((len(spoofed) - len(pc)) / max(1, len(pc)))
                removed = lr.spoof_remove(pc)
                removed_fracs.append(1 - len(removed) / max(1, len(pc)))
            results["lidar_add_frac"] = float(np.mean(added_fracs))
            results["lidar_remove_frac"] = float(np.mean(removed_fracs))

        return results
