"""Tests for C12 code/diffusion_occupancy.py subpackage module."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "code_diffusion_occ", ROOT / "code" / "diffusion_occupancy.py"
)
_mod = importlib.util.module_from_spec(_spec)
sys.modules["code_diffusion_occ"] = _mod
_spec.loader.exec_module(_mod)

DiffusionOccupancyConfig = _mod.DiffusionOccupancyConfig
DiffusionOccupancyPredictor = _mod.DiffusionOccupancyPredictor
cosine_beta_schedule = _mod.cosine_beta_schedule
brier_score = _mod.brier_score


def test_config_defaults():
    cfg = DiffusionOccupancyConfig()
    assert cfg.T == 50
    assert cfg.grid_h == 64
    assert cfg.n_samples == 10


def test_cosine_beta_schedule_shape():
    betas, alphas_cp = cosine_beta_schedule(50)
    assert betas.shape == (50,)
    assert alphas_cp.shape == (50,)
    assert (betas >= 0).all() and (betas <= 1).all()


def test_brier_score_perfect_prediction():
    pred = np.array([0.9, 0.1, 0.8])
    obs = np.array([1.0, 0.0, 1.0])
    score = brier_score(pred, obs)
    assert score < 0.05
