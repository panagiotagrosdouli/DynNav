"""Dynamic goal and safe-set regression tests."""

import pytest

from dynnav.planners.grid_map import GridMap
from dynnav.planners.recoverability_astar import PlannerMode
from dynnav.planners.recoverability_dstar_lite import RecoverabilityDStarLite


def test_goal_blocked_then_restored():
    grid = GridMap.from_obstacles(3, 1)
    planner = RecoverabilityDStarLite(grid, (0, 0), (2, 0), mode=PlannerMode.SHORTEST)
    assert planner.plan().success
    planner.update_obstacles({(2, 0): True})
    assert not planner.plan().success
    planner.update_obstacles({(2, 0): False})
    result = planner.plan()
    assert result.success
    assert result.cost == pytest.approx(2.0)


def test_initially_blocked_goal():
    grid = GridMap.from_obstacles(3, 1, [(2, 0)])
    planner = RecoverabilityDStarLite(grid, (0, 0), (2, 0))
    assert not planner.plan().success
    planner.update_obstacles({(2, 0): False})
    assert planner.plan().success


def test_explicit_empty_safe_set():
    grid = GridMap.from_obstacles(3, 1)
    planner = RecoverabilityDStarLite(grid, (0, 0), (2, 0), safe_cells=set())
    assert planner.safe_cells == set()
    assert planner.states[(0, 0)].return_failure == 1.0


def test_invalid_mode():
    grid = GridMap.from_obstacles(3, 1)
    with pytest.raises(ValueError):
        RecoverabilityDStarLite(grid, (0, 0), (2, 0), mode="invalid")
