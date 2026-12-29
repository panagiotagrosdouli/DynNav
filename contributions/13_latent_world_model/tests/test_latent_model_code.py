"""Tests for C13 code/latent_world_model.py subpackage module."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "code_latent_wm", ROOT / "code" / "latent_world_model.py"
)
_mod = importlib.util.module_from_spec(_spec)
sys.modules["code_latent_wm"] = _mod
_spec.loader.exec_module(_mod)

RSSM = _mod.RSSM
RSSMConfig = _mod.RSSMConfig
discounted_return = _mod.discounted_return
recoverability_proxy_from_latent = _mod.recoverability_proxy_from_latent


def test_rssm_config_defaults():
    cfg = RSSMConfig()
    assert cfg.horizon == 12
    assert cfg.latent_dim == 32


def test_discounted_return_decreasing():
    rewards = [1.0, 1.0, 1.0]
    ret = discounted_return(rewards, gamma=0.9)
    assert ret == pytest.approx(1.0 + 0.9 + 0.81, abs=1e-6)


def test_recoverability_proxy_range():
    h = np.zeros(64)
    z = np.zeros(32)
    score = recoverability_proxy_from_latent(h, z)
    assert 0.0 <= score <= 1.0
