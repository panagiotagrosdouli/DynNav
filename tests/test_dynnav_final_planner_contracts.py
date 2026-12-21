import pytest
from dynnav.planners.grid_map import GridMap
from dynnav.planners.hazard_reliability_astar import hazard_reliability_astar, HazardReliabilityMode
from dynnav.planners.online_recoverability import OnlineRecoverabilityPlanner, ObstacleUpdate


def test_string_mode():
    result = hazard_reliability_astar(GridMap(3, 3), (0, 0), (2, 2), mode="shortest")
    assert result.success
    assert result.mode is HazardReliabilityMode.SHORTEST
    assert result.cost == 4


def test_invalid_mode():
    with pytest.raises(ValueError):
        hazard_reliability_astar(GridMap(3, 3), (0, 0), (2, 2), mode="unknown")


def test_empty_safe_set():
    result = hazard_reliability_astar(GridMap(3, 3), (0, 0), (2, 2), safe_cells=set())
    assert result.success  # Soft objective, not a safety guarantee.
    assert result.minimum_estimated_return_probability == 0.0
    assert result.cumulative_return_fragility == result.geometric_length


@pytest.mark.parametrize("safe", [set(), {(-1, 0)}])
def test_invalid_online_safe_set(safe):
    with pytest.raises(ValueError):
        OnlineRecoverabilityPlanner(GridMap(3, 3), (0, 0), (2, 2), safe_cells=safe)


def test_invalid_occupancy_update():
    grid = GridMap(3, 3)
    with pytest.raises(ValueError):
        OnlineRecoverabilityPlanner._apply_updates(grid, [ObstacleUpdate((1, 1), "false")])
    assert not grid.obstacles
