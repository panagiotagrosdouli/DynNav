import numpy as np
import pytest

from core.theory_risk_models import (
    Path, path_cost, path_risk_integral, sample_sigma_from_grid, choose_meta_policy,
)
from core.adaptive_risk_policy import AdaptiveRiskPolicy, RiskContext


def test_grid_axis_and_boundary():
    grid = np.array([[1, 2, 3], [4, 5, 6]])
    np.testing.assert_array_equal(
        sample_sigma_from_grid([[2, 1], [1e30, -1e30]], grid, (0, 0), 1),
        [6, 3],
    )


@pytest.mark.parametrize("resolution", [0, -1, np.nan])
def test_invalid_resolution(resolution):
    with pytest.raises(ValueError):
        sample_sigma_from_grid([[0, 0]], [[1]], (0, 0), resolution)


@pytest.mark.parametrize("values", [[-1], [np.nan], [[1]], []])
def test_invalid_risk(values):
    with pytest.raises(ValueError):
        path_risk_integral(Path([[0, 0]]), values)


def test_empty_mean_and_invalid_lambda():
    assert path_risk_integral(Path(np.empty((0, 2))), [], "mean") == 0
    with pytest.raises(ValueError):
        path_cost(Path([[0, 0]]), [1], -1)


def test_numpy_trust_scores():
    assert choose_meta_policy(np.array([0.3, 0.9]), 0.5) == "SAFE"
    with pytest.raises(ValueError):
        choose_meta_policy([np.nan], 0.5)


def test_overflow_target_preserves_lambda():
    policy = AdaptiveRiskPolicy(target_risk=1.7e308)
    old = policy.get_lambda()
    with pytest.raises(ValueError):
        policy.update(0, RiskContext(distance_to_goal=10))
    assert policy.get_lambda() == old
