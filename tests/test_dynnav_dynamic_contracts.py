import pytest
from dynnav.planners.grid_map import GridMap
from dynnav.planners.dynamic_self_aware_astar import (
    DynamicSelfAwareAStarConfig, dynamic_self_aware_astar, apply_grid_updates,
)
from dynnav.planners.recoverability_astar import recoverability_astar, PlannerMode
from dynnav.planners.recoverability_dstar_lite import RecoverabilityDStarLite


@pytest.mark.parametrize("kwargs", [{"max_steps": -1}, {"sensor_radius": 0.5},
                                    {"risk_replan_threshold": float("nan")}])
def test_invalid_dynamic_config(kwargs):
    with pytest.raises(ValueError):
        DynamicSelfAwareAStarConfig(**kwargs).validate()


def test_current_cell_blocked_before_motion():
    result = dynamic_self_aware_astar(GridMap(4, 3), (0, 0), (3, 0),
        lambda step, grid, current: apply_grid_updates(grid, [current]))
    assert not result.success
    assert result.path == [(0, 0)]


def test_resize_rejected():
    with pytest.raises(ValueError):
        dynamic_self_aware_astar(GridMap(4, 3), (0, 0), (3, 0),
            lambda step, grid, current: GridMap(5, 3))


def test_incremental_cost_matches_fresh_search():
    planner = RecoverabilityDStarLite(GridMap(5, 4), (0, 0), (4, 0),
                                     mode=PlannerMode.SHORTEST)
    assert planner.plan().success
    planner.update_obstacles({(2, 0): True})
    result = planner.replan()
    fresh = recoverability_astar(planner.grid, (0, 0), (4, 0),
                                 mode=PlannerMode.SHORTEST)
    assert result.success and fresh.success
    assert result.cost == pytest.approx(fresh.cost)
    assert (2, 0) not in result.path


def test_invalid_occupancy_update():
    planner = RecoverabilityDStarLite(GridMap(3, 3), (0, 0), (2, 2))
    with pytest.raises(ValueError):
        planner.update_obstacles({(1, 1): "false"})
    assert not planner.grid.obstacles
