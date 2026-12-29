"""Numerical contracts for the canonical structural recoverability score."""

import math
from fractions import Fraction

import pytest

from dynnav.planners.grid_map import GridMap
from dynnav.recoverability import RecoverabilityWeights, analyze_recoverability, recoverability_map


@pytest.mark.parametrize("scale", [5e-324, 1e-308, 1.0, 1e308])
def test_equal_weights_on_isolated_safe_cell(scale):
    result = analyze_recoverability(GridMap(1, 1), (0, 0), {(0, 0)},
                                    RecoverabilityWeights(scale, scale, scale))
    assert result.irreversibility == pytest.approx(2 / 3)


@pytest.mark.parametrize("weights", [(1e308, 5e307, 2.5e307), (1e-308, 2e-308, 3e-308),
                                     (1e308, 5e-324, 0), (0, 0, 1), (1, 2, 3)])
def test_weighted_score_matches_rational_reference(weights):
    grid = GridMap.from_obstacles(4, 3, {(1, 1), (2, 1)})
    for result in recoverability_map(grid, {(0, 0)}, RecoverabilityWeights(*weights)).values():
        metrics = (result.escape_deficit, result.bottleneck_exposure, result.return_failure)
        exact = sum(Fraction(w) * Fraction(v) for w, v in zip(weights, metrics, strict=False)) / sum(map(Fraction, weights))
        assert math.isfinite(result.irreversibility)
        assert 0 <= result.irreversibility <= 1
        assert result.irreversibility == pytest.approx(float(exact), rel=1e-12, abs=1e-15)


@pytest.mark.parametrize("index", range(3))
@pytest.mark.parametrize("bad", [math.nan, math.inf, -math.inf, -1.0])
def test_invalid_weight_rejected_even_on_empty_free_map(index, bad):
    weights = [1., 1., 1.]
    weights[index] = bad
    with pytest.raises(ValueError):
        recoverability_map(GridMap(1, 1), {(0, 0)}, RecoverabilityWeights(*weights))
    with pytest.raises(ValueError):
        recoverability_map(GridMap.from_obstacles(1, 1, {(0, 0)}), set(), RecoverabilityWeights(*weights))


def test_all_zero_weights_rejected_even_on_empty_free_map():
    with pytest.raises(ValueError):
        recoverability_map(GridMap.from_obstacles(1, 1, {(0, 0)}), set(), RecoverabilityWeights(0, 0, 0))
