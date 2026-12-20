import numpy as np
import pytest
from dynnav.core.grid_primitives import Pose, GridMap
from dynnav.core.information_gain import expected_information_gain
from dynnav.core.navigation_state import PathEvaluation
from dynnav.core.self_aware_cost import SelfAwareCostWeights, self_aware_path_cost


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
