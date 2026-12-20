"""Recoverability A-star configuration regression tests."""

import pytest

from dynnav.planners.grid_map import GridMap
from dynnav.planners.recoverability_astar import PlannerMode, RecoverabilityAStarConfig, recoverability_astar


@pytest.mark.parametrize("name", ["step_cost", "risk_weight", "irreversibility_weight", "heuristic_weight"])
@pytest.mark.parametrize("value", [float("nan"), float("inf"), -1.0])
def test_invalid_config(name, value):
    with pytest.raises(ValueError):
        RecoverabilityAStarConfig(**{name: value}).validate()


def test_empty_safe_set_is_not_defaulted():
    grid = GridMap.from_obstacles(3, 1)
    default = recoverability_astar(grid, (0, 0), (2, 0))
    empty = recoverability_astar(grid, (0, 0), (2, 0), safe_cells=set())
    assert default.success and empty.success
    assert empty.cumulative_irreversibility > default.cumulative_irreversibility


def test_invalid_mode():
    grid = GridMap.from_obstacles(2, 1)
    with pytest.raises(ValueError):
        recoverability_astar(grid, (0, 0), (1, 0), mode="invalid")


def test_shortest_mode_cost():
    grid = GridMap.from_obstacles(3, 1)
    result = recoverability_astar(grid, (0, 0), (2, 0), mode=PlannerMode.SHORTEST)
    assert result.success
    assert result.cost == pytest.approx(2.0)
