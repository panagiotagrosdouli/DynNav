"""Adaptive threshold domain regression tests."""

import numpy as np
import pytest

from core.adaptive_tau_policy import AdaptiveTauConfig, adaptive_tau_from_trust, compute_self_trust, local_mean_I


@pytest.mark.parametrize("radius", [-1, 0.5, True])
def test_invalid_radius(radius):
    with pytest.raises(ValueError):
        AdaptiveTauConfig(local_radius=radius)


@pytest.mark.parametrize("value", [-0.1, 1.1, np.nan, np.inf])
def test_invalid_local_estimates(value):
    with pytest.raises(ValueError):
        compute_self_trust(np.array([[value]]), (0, 0), AdaptiveTauConfig())


def test_invalid_grid_dimensions():
    with pytest.raises(ValueError):
        local_mean_I(np.array([0.2]), (0, 0), 0)


def test_fractional_coordinate_rejected():
    with pytest.raises(ValueError):
        local_mean_I(np.zeros((2, 2)), (0.5, 0), 0)


def test_threshold_endpoints_and_monotonicity():
    cfg = AdaptiveTauConfig()
    thresholds = [adaptive_tau_from_trust(s, cfg) for s in np.linspace(0, 1, 11)]
    assert thresholds[0] == pytest.approx(cfg.tau_max)
    assert thresholds[-1] == pytest.approx(cfg.tau_min)
    assert np.all(np.diff(thresholds) <= 0)
