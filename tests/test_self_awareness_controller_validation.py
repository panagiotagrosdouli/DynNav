"""Self-trust controller regression tests."""

import pytest

from neural_uncertainty.self_awareness_controller import (
    NavigationMode,
    SelfAwarenessController,
    SelfTrustConfig,
)


@pytest.mark.parametrize("value", [-1.0, float("nan"), float("inf")])
def test_invalid_observations_stop(value):
    controller = SelfAwarenessController(SelfTrustConfig(1.0, 1.0))
    assert controller.evaluate_step(value, 0.0) == (0.0, NavigationMode.SAFE_STOP)
    assert controller.evaluate_step(0.0, value) == (0.0, NavigationMode.SAFE_STOP)


@pytest.mark.parametrize("value", [-0.1, 1.1, float("nan"), float("inf"), 0.0])
def test_invalid_or_zero_trust_stops(value):
    controller = SelfAwarenessController(SelfTrustConfig(1.0, 1.0))
    assert controller.choose_mode(value) is NavigationMode.SAFE_STOP


@pytest.mark.parametrize(
    "trust,mode",
    [(0.39, NavigationMode.SAFE_STOP), (0.4, NavigationMode.CAUTIOUS),
     (0.69, NavigationMode.CAUTIOUS), (0.7, NavigationMode.NORMAL), (1.0, NavigationMode.NORMAL)],
)
def test_mode_boundaries(trust, mode):
    controller = SelfAwarenessController(SelfTrustConfig(1.0, 1.0))
    assert controller.choose_mode(trust) is mode


@pytest.mark.parametrize(
    "overrides",
    [
        {"base_mse": -1.0},
        {"base_var": float("nan")},
        {"alpha_err": -1.0},
        {"alpha_var": float("inf")},
        {"eps": 0.0},
        {"normal_threshold": 0.2},
        {"cautious_threshold": -0.1},
        {"normal_threshold": 1.1},
    ],
)
def test_invalid_config(overrides):
    config = {"base_mse": 1.0, "base_var": 1.0}
    config.update(overrides)
    with pytest.raises(ValueError):
        SelfAwarenessController(SelfTrustConfig(**config))
