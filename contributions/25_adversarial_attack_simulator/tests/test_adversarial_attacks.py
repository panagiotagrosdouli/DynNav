"""Tests for C25: Adversarial Attack Simulator."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pytest

from adversarial_attacks import (
    AttackConfig,
    AttackType,
    GradientAttacker,
    LiDARAttacker,
    OdometrySpoofer,
    RobustnessEvaluator,
)


@pytest.fixture
def cfg_fgsm():
    return AttackConfig(attack_type=AttackType.FGSM, epsilon=0.1)


@pytest.fixture
def cfg_pgd():
    return AttackConfig(attack_type=AttackType.PGD, epsilon=0.05, pgd_steps=5)


def simple_loss(obs: np.ndarray) -> float:
    return float(np.sum(obs ** 2))


def test_attack_types_exist():
    assert AttackType.FGSM
    assert AttackType.PGD
    assert AttackType.LIDAR_SPOOF_ADD
    assert AttackType.LIDAR_SPOOF_REMOVE
    assert AttackType.ODOM_DRIFT
    assert AttackType.SENSOR_BLIND


def test_fgsm_perturbation_bounded(cfg_fgsm):
    attacker = GradientAttacker(cfg_fgsm)
    obs = np.random.rand(10).astype(np.float64)
    adv = attacker.fgsm(obs, simple_loss)
    assert adv.shape == obs.shape
    assert np.max(np.abs(adv - obs)) <= cfg_fgsm.epsilon + 1e-6


def test_pgd_perturbation_bounded(cfg_pgd):
    attacker = GradientAttacker(cfg_pgd)
    obs = np.random.rand(8).astype(np.float64)
    adv = attacker.pgd(obs, simple_loss)
    assert adv.shape == obs.shape
    assert np.max(np.abs(adv - obs)) <= cfg_pgd.epsilon + 1e-6


def test_lidar_spoof_add_increases_points():
    cfg = AttackConfig(attack_type=AttackType.LIDAR_SPOOF_ADD, lidar_n_phantoms=3)
    la = LiDARAttacker(cfg)
    pc = np.random.rand(20, 3)
    spoofed = la.spoof_add(pc, robot_pos=np.array([1.0, 0.0, 0.0]))
    assert spoofed.shape[0] > pc.shape[0]
    assert spoofed.shape[1] == 3


def test_lidar_spoof_remove_reduces_points():
    cfg = AttackConfig(attack_type=AttackType.LIDAR_SPOOF_REMOVE, lidar_remove_frac=0.5)
    la = LiDARAttacker(cfg)
    pc = np.random.rand(20, 3)
    spoofed = la.spoof_remove(pc)
    assert spoofed.shape[0] < pc.shape[0]


def test_odometry_spoofer_drift(cfg_fgsm):
    cfg = AttackConfig(attack_type=AttackType.ODOM_DRIFT, odom_drift_rate=0.1)
    spoofer = OdometrySpoofer(cfg)
    spoofer.activate()
    odom = np.array([1.0, 0.0, 0.0])
    corrupted = spoofer.corrupt(odom)
    assert corrupted.shape == odom.shape
    assert not np.allclose(corrupted, odom)
    assert spoofer.total_drift_m >= 0.0


def test_robustness_evaluator_returns_dict():
    evaluator = RobustnessEvaluator()
    obs_samples = [np.random.rand(8) for _ in range(3)]
    result = evaluator.evaluate(obs_samples=obs_samples, loss_fn=simple_loss)
    assert isinstance(result, dict)
    assert len(result) > 0


def test_robustness_evaluator_with_pointclouds():
    evaluator = RobustnessEvaluator()
    obs_samples = [np.random.rand(8) for _ in range(2)]
    pcs = [np.random.rand(15, 3) for _ in range(2)]
    result = evaluator.evaluate(obs_samples=obs_samples, loss_fn=simple_loss,
                                point_clouds=pcs)
    assert isinstance(result, dict)
