import math

import numpy as np
import pytest
from dynnav.core.grid_primitives import Pose, GridMap
from dynnav.core.information_gain import expected_information_gain, binary_entropy
from dynnav.core.navigation_state import NavigationState, PathEvaluation
from dynnav.core.self_aware_cost import SelfAwareCostWeights, self_aware_path_cost
from dynnav.core.self_awareness import SelfAwarenessScore, estimate_self_awareness


@pytest.mark.parametrize("value", [0.5, True, float("nan")])
def test_invalid_pose(value):
    with pytest.raises(ValueError):
        Pose(value, 0)


def test_numpy_pose_normalization():
    assert type(Pose(np.int64(1), 0).x) is int


def test_outside_pose_has_no_neighbors():
    assert list(GridMap(np.zeros((2, 2))).neighbors4(Pose(-1, 0))) == []


@pytest.mark.parametrize("radius", [-1, 0.5, True])
def test_invalid_sensor_radius(radius):
    with pytest.raises(ValueError):
        expected_information_gain([(0, 0)], {(0, 0): 0.5}, radius)


def test_entropy_deduplicates_visible_cells():
    assert expected_information_gain(np.array([[0, 0], [0, 0]]), {(0, 0): 0.5}, 0) == 1


def test_cost_overflow():
    evaluation = PathEvaluation([], 1e308, 0, 0, 0, 0, 0, 1)
    with pytest.raises(ValueError):
        self_aware_path_cost(evaluation, SelfAwareCostWeights(alpha_length=1e308))


def test_navigation_contracts_validate_at_construction():
    with pytest.raises(ValueError):
        NavigationState((0, 0), (1, 1), math.nan, 0.0, 1.0, 1.0, 0.0, 1.0)
    with pytest.raises(ValueError):
        NavigationState((True, 0), (1, 1), 0.0, 0.0, 1.0, 1.0, 0.0, 1.0)
    evaluation = PathEvaluation(((0, 0), (1, 0)), 1.0, 0.2, 0.3, 0.1, 0.1, 0.4, 0.8)
    assert evaluation.path_length == 1.0
    with pytest.raises(ValueError):
        PathEvaluation(((0, 0),), math.inf, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0)


def test_information_gain_rejects_non_finite_probability_and_bad_cells():
    with pytest.raises(ValueError):
        binary_entropy(math.nan)
    with pytest.raises(ValueError):
        expected_information_gain([(True, 0)], {(0, 0): 0.5})
    assert binary_entropy(np.float64(0.5)) == pytest.approx(1.0)


def test_self_awareness_score_validates_public_values():
    score = estimate_self_awareness(
        NavigationState((0, 0), (2, 2), 0.1, 0.2, 0.9, 0.8, 0.1, 0.9)
    )
    assert score.recommended_mode in {"NOMINAL", "CAUTIOUS", "ACTIVE_SENSE", "SAFE_STOP"}
    with pytest.raises(ValueError):
        SelfAwarenessScore(math.nan, 0.0, 0.0, 0.0, "NOMINAL")
    with pytest.raises(ValueError):
        SelfAwarenessScore(0.5, 0.0, 0.0, 0.0, "UNKNOWN")
