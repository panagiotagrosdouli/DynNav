import numpy as np
import pytest
from core.multi_planners_grid import bfs, dijkstra, astar, greedy
from core.abstract_planner import AbstractPlanner
from core.world_templates import world_bottleneck, world_culdesac, world_noisy_corridor


@pytest.mark.parametrize("planner", [bfs, dijkstra, astar, greedy])
def test_invalid_grid_endpoint(planner):
    assert planner(np.zeros((3, 4)), (0.5, 0), (2, 3)) == (None, 0)


def test_unit_cost_search_agreement():
    grid = np.zeros((3, 5))
    grid[1, 1:4] = 1
    paths = [p(grid, (1, 0), (1, 4))[0] for p in (bfs, dijkstra, astar)]
    assert all(len(path) == 7 for path in paths)


@pytest.mark.parametrize("world", [world_bottleneck, world_culdesac, world_noisy_corridor])
def test_world_preserves_blocked_cells(world):
    grid = np.full((8, 8), 0.2)
    grid[4, 4] = np.nan
    result, _ = world(grid)
    assert np.isnan(result[4, 4])
    assert grid[0, 0] == 0.2


def test_safe_mode_diagnostics():
    planner = AbstractPlanner()
    planner.update_parameters(1, 1, 1, True)
    assert planner.debug_state()["safe_mode"] is True
    assert planner.max_linear_velocity <= 0.2
    planner.update_parameters(1, 1, 1, False)
    assert planner.debug_state()["safe_mode"] is False
