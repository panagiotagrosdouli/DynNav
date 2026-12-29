"""Attack impact evaluation for Contribution 25."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from adversarial_attacks import (
    AttackConfig,
    AttackEvent,
    AttackType,
    fgsm_attack,
    lidar_spoof_add,
    lidar_spoof_remove,
    odometry_drift,
    pgd_attack,
)


@dataclass
class AttackResult:
    attack_name: str
    detected: bool
    severity_score: float
    geometry_change: float
    odometry_error_m: float
    mitigation: str

    def to_dict(self) -> dict:
        return {
            "attack_name": self.attack_name,
            "detected": self.detected,
            "severity_score": self.severity_score,
            "geometry_change": self.geometry_change,
            "odometry_error_m": self.odometry_error_m,
            "mitigation": self.mitigation,
        }


def _simple_detector(original: np.ndarray, perturbed: np.ndarray, threshold: float = 0.15) -> bool:
    return float(np.linalg.norm(perturbed - original)) > threshold * len(original) ** 0.5


def evaluate_gradient_attack(attack_name: str, cfg: AttackConfig, seed: int = 25) -> AttackResult:
    rng = np.random.default_rng(seed)
    obs = rng.standard_normal(14).astype(np.float32)

    if attack_name == "fgsm":
        perturbed = fgsm_attack(obs, cfg.epsilon, rng)
    else:
        perturbed = pgd_attack(obs, cfg.epsilon, cfg.pgd_steps, cfg.pgd_step_size, rng)

    detected = _simple_detector(obs, perturbed)
    severity = float(np.linalg.norm(perturbed - obs)) / len(obs)
    geom_change = float(np.linalg.norm(perturbed - obs))
    mitigation = "clip_to_safe_range" if detected else "none"

    return AttackResult(
        attack_name=attack_name,
        detected=detected,
        severity_score=severity,
        geometry_change=geom_change,
        odometry_error_m=0.0,
        mitigation=mitigation,
    )


def evaluate_lidar_attack(attack_name: str, cfg: AttackConfig, seed: int = 25) -> AttackResult:
    rng = np.random.default_rng(seed)
    n_pts = 100
    points = rng.standard_normal((n_pts, 3)).astype(np.float32) * 2.0

    if attack_name == "lidar_spoof_add":
        perturbed = lidar_spoof_add(points, cfg.lidar_n_phantoms, rng)
        severity = cfg.lidar_n_phantoms / n_pts
        geom_change = float(np.linalg.norm(perturbed[:n_pts] - points))
        detected = severity > 0.05
        mitigation = "statistical_outlier_removal"
    elif attack_name == "lidar_spoof_remove":
        perturbed = lidar_spoof_remove(points, cfg.lidar_remove_frac, rng)
        severity = 1.0 - len(perturbed) / n_pts
        geom_change = severity * float(np.linalg.norm(points))
        detected = severity > 0.1
        mitigation = "scan_density_check"
    else:  # sensor_blind
        perturbed = np.zeros((1, 3), dtype=np.float32)
        severity = 1.0
        geom_change = float(np.linalg.norm(points))
        detected = True
        mitigation = "fallback_to_dead_reckoning"

    return AttackResult(
        attack_name=attack_name,
        detected=detected,
        severity_score=float(severity),
        geometry_change=float(geom_change),
        odometry_error_m=0.0,
        mitigation=mitigation,
    )


def evaluate_odometry_attack(cfg: AttackConfig, seed: int = 25) -> AttackResult:
    rng = np.random.default_rng(seed)
    pose = rng.standard_normal(3).astype(np.float32)
    n_steps = 50
    drifted = odometry_drift(pose, cfg.odom_drift_rate, n_steps, rng)
    drift_dist = float(np.linalg.norm(drifted[:2] - pose[:2]))
    detected = drift_dist > 0.5
    severity = min(1.0, drift_dist / 3.0)
    return AttackResult(
        attack_name="odometry_drift",
        detected=detected,
        severity_score=severity,
        geometry_change=drift_dist,
        odometry_error_m=drift_dist,
        mitigation="icp_correction" if detected else "none",
    )


def summarize_detection(results: list[AttackResult]) -> dict[str, float]:
    n_attacks = len(results)
    n_detected = sum(1 for r in results if r.detected)
    # All attacks are "true positives" in this binary scenario
    tp = n_detected
    fp = 0
    fn = n_attacks - n_detected
    precision = tp / max(1, tp + fp)
    recall = tp / max(1, tp + fn)
    f1 = 2 * precision * recall / max(1e-8, precision + recall)
    mean_severity = float(np.mean([r.severity_score for r in results]))
    return {
        "detection_precision": precision,
        "detection_recall": recall,
        "detection_f1": f1,
        "mean_severity": mean_severity,
    }
