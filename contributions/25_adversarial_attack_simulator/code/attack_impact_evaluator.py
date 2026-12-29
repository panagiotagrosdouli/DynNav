"""Attack impact evaluation for Contribution 25."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from adversarial_attacks import (
    AttackConfig,
    AttackType,
    GradientAttacker,
    LiDARAttacker,
    OdometrySpoofer,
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


def _simple_loss(obs: np.ndarray) -> float:
    return float(np.sum(obs ** 2))


def _detect(original: np.ndarray, perturbed: np.ndarray, threshold: float = 0.15) -> bool:
    return float(np.linalg.norm(perturbed.ravel()[:len(original)] - original)) > threshold * len(original) ** 0.5


def evaluate_gradient_attack(attack_name: str, cfg: AttackConfig, seed: int = 25) -> AttackResult:
    rng = np.random.default_rng(seed)
    obs = rng.standard_normal(14).astype(np.float32)
    attacker_cfg = AttackConfig(
        attack_type=AttackType.FGSM if attack_name == "fgsm" else AttackType.PGD,
        epsilon=cfg.epsilon,
        pgd_steps=cfg.pgd_steps,
        pgd_step_size=cfg.pgd_step_size,
        seed=seed,
    )
    attacker = GradientAttacker(attacker_cfg)
    if attack_name == "fgsm":
        perturbed = attacker.fgsm(obs, _simple_loss)
    else:
        perturbed = attacker.pgd(obs, _simple_loss)

    detected = _detect(obs, perturbed)
    geom = float(np.linalg.norm(perturbed - obs))
    severity = geom / len(obs)
    mitigation = "clip_to_safe_range" if detected else "none"
    return AttackResult(attack_name=attack_name, detected=detected, severity_score=severity,
                        geometry_change=geom, odometry_error_m=0.0, mitigation=mitigation)


def evaluate_lidar_attack(attack_name: str, cfg: AttackConfig, seed: int = 25) -> AttackResult:
    rng = np.random.default_rng(seed)
    n_pts = 100
    points = rng.standard_normal((n_pts, 3)).astype(np.float32) * 2.0

    if attack_name == "lidar_spoof_add":
        la_cfg = AttackConfig(attack_type=AttackType.LIDAR_SPOOF_ADD, lidar_n_phantoms=cfg.lidar_n_phantoms, seed=seed)
        la = LiDARAttacker(la_cfg)
        perturbed = la.spoof_add(points, np.zeros(3, dtype=np.float32))
        severity = (len(perturbed) - n_pts) / n_pts
        geom = float(np.linalg.norm(perturbed[:n_pts] - points))
        detected = severity > 0.05
        mitigation = "statistical_outlier_removal"
    elif attack_name == "lidar_spoof_remove":
        lr_cfg = AttackConfig(attack_type=AttackType.LIDAR_SPOOF_REMOVE, lidar_remove_frac=cfg.lidar_remove_frac, seed=seed)
        lr = LiDARAttacker(lr_cfg)
        perturbed = lr.spoof_remove(points)
        severity = 1.0 - len(perturbed) / n_pts
        geom = severity * float(np.linalg.norm(points))
        detected = severity > 0.1
        mitigation = "scan_density_check"
    else:  # sensor_blind
        lb_cfg = AttackConfig(attack_type=AttackType.SENSOR_BLIND, seed=seed)
        lb = LiDARAttacker(lb_cfg)
        perturbed = lb.sensor_blind(points)
        severity = 1.0
        geom = float(np.linalg.norm(points))
        detected = True
        mitigation = "fallback_to_dead_reckoning"

    return AttackResult(attack_name=attack_name, detected=bool(detected), severity_score=float(severity),
                        geometry_change=float(geom), odometry_error_m=0.0, mitigation=mitigation)


def evaluate_odometry_attack(cfg: AttackConfig, seed: int = 25) -> AttackResult:
    rng = np.random.default_rng(seed)
    pose = rng.standard_normal(3).astype(np.float32)
    sp_cfg = AttackConfig(attack_type=AttackType.ODOM_DRIFT, odom_drift_rate=cfg.odom_drift_rate, seed=seed)
    spoofer = OdometrySpoofer(sp_cfg)
    spoofer.activate()
    drifted = pose.copy()
    for _ in range(50):
        drifted = spoofer.corrupt(drifted)
    drift_dist = float(np.linalg.norm(drifted[:2] - pose[:2]))
    detected = drift_dist > 0.5
    severity = min(1.0, drift_dist / 3.0)
    return AttackResult(attack_name="odometry_drift", detected=detected, severity_score=severity,
                        geometry_change=drift_dist, odometry_error_m=drift_dist,
                        mitigation="icp_correction" if detected else "none")


def summarize_detection(results: list[AttackResult]) -> dict[str, float]:
    n = len(results)
    tp = sum(1 for r in results if r.detected)
    fn = n - tp
    precision = tp / max(1, tp)
    recall = tp / max(1, tp + fn)
    f1 = 2 * precision * recall / max(1e-8, precision + recall)
    mean_sev = float(np.mean([r.severity_score for r in results]))
    return {
        "detection_precision": precision,
        "detection_recall": recall,
        "detection_f1": f1,
        "mean_severity": mean_sev,
    }
