"""Tests for C27: Recoverability Theory — code/recoverability_theory.py."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "recoverability_theory", ROOT / "code" / "recoverability_theory.py"
)
_mod = importlib.util.module_from_spec(_spec)
sys.modules["recoverability_theory"] = _mod
_spec.loader.exec_module(_mod)

RecoverabilityConfig = _mod.RecoverabilityConfig
ReturnabilityEstimator = _mod.ReturnabilityEstimator
dynnav_cost = _mod.dynnav_cost


def test_config_defaults():
    cfg = RecoverabilityConfig()
    assert cfg.lambda_weight == pytest.approx(0.5)
    assert cfg.history_len == 10


def test_estimator_returns_half_without_history():
    cfg = RecoverabilityConfig()
    est = ReturnabilityEstimator(cfg)
    r = est.estimate(np.array([0.0, 0.0]))
    assert r == pytest.approx(0.5)


def test_estimator_learns_from_history():
    cfg = RecoverabilityConfig(sigma_rbf=2.0)
    est = ReturnabilityEstimator(cfg)
    # Robot always returned from origin → R should approach 1.0
    for _ in range(5):
        est.add_to_history(np.array([0.0, 0.0]), returned=1.0)
    r = est.estimate(np.array([0.1, 0.1]))
    assert r > 0.7


def test_dynnav_cost_increases_with_risk():
    cfg = RecoverabilityConfig(lambda_weight=1.0)
    # low returnability → high cost
    cost_low_r = dynnav_cost(d=1.0, returnability=0.1, lambda_weight=cfg.lambda_weight)
    cost_high_r = dynnav_cost(d=1.0, returnability=0.9, lambda_weight=cfg.lambda_weight)
    assert cost_low_r > cost_high_r


def test_dynnav_cost_formula():
    # c = d + λ(1 - R)
    cost = dynnav_cost(d=2.0, returnability=0.6, lambda_weight=0.5)
    assert cost == pytest.approx(2.0 + 0.5 * (1 - 0.6), abs=1e-9)


def test_mc_estimate_in_range():
    cfg = RecoverabilityConfig(n_mc_samples=20, seed=42)
    est = ReturnabilityEstimator(cfg)
    est.add_to_history(np.array([1.0, 0.0]), returned=0.8)
    mean, std = est.mc_estimate(np.array([1.0, 0.0]))
    assert 0.0 <= mean <= 1.0
    assert std >= 0.0
