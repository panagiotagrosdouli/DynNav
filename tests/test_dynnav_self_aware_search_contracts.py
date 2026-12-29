import math
import pytest
from dynnav.planners.grid_map import GridMap
from dynnav.planners.self_aware_astar import (
    SelfAwareAStarWeights, self_aware_astar, _transition_cost,
)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -1])
def test_invalid_weights(value):
    with pytest.raises(ValueError):
        self_aware_astar(GridMap(3, 3), (0, 0), (2, 2),
                         SelfAwareAStarWeights(risk_cost=value))


def test_returned_path_matches_scored_cost():
    grid = GridMap.from_obstacles(5, 4, [(2, 1)],
        risk={(1, 0): 0.9}, uncertainty={(1, 2): 0.8})
    weights = SelfAwareAStarWeights()
    result = self_aware_astar(grid, (0, 0), (4, 3), weights)
    assert result.success
    assert all(b in grid.neighbors4(a) for a, b in zip(result.path, result.path[1:], strict=False))
    assert math.isclose(result.cost, sum(
        _transition_cost(grid, result.path[:i], result.path[i], weights)
        for i in range(1, len(result.path))))


def test_invalid_neighbor_origins():
    grid = GridMap.from_obstacles(3, 3, [(1, 1)])
    assert grid.neighbors4((-1, 0)) == []
    assert grid.neighbors4((1, 1)) == []
    assert not grid.in_bounds((0,))
