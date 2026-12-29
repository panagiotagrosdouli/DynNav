"""Cross-folder contracts for the legacy module adapters and canonical search."""
import itertools

import numpy as np
import pytest

from dynnav.planners.astar import astar
from dynnav.planners.grid_map import GridMap
from modules.planning.a_star import AStar
from modules.graph_planning.a_star import AStar as GraphAStar
from modules.graph_planning.d_star_lite import DStarLite
from modules.planning.grid_contract import segment_free
from modules.planning.rrt import RRT
from modules.planning.rrt_star import RRTStar
from modules.exploration.frontier_explorer import FrontierExplorer
from modules.mapping.icp import ICP
from modules.control.pure_pursuit import PurePursuit


def test_astar_adapter_parity_all_small_maps():
    cells = [(x,y) for y in range(3) for x in range(3) if (x,y) not in ((0,0),(2,2))]
    for bits in itertools.product((0,1), repeat=len(cells)):
        grid = np.zeros((3,3), dtype=int)
        obstacles = [cell for cell, bit in zip(cells,bits, strict=False) if bit]
        for x,y in obstacles:
            grid[y,x] = 1
        expected = astar(GridMap.from_obstacles(3,3,obstacles), (0,0),(2,2))
        for path in (AStar().plan(grid,(0,0),(2,2)), GraphAStar(grid).plan((0,0),(2,2))):
            assert (path is not None) == expected.success
            if path:
                assert len(path)-1 == expected.cost
                assert all(segment_free(grid,a,b) for a,b in zip(path,path[1:], strict=False))


def test_dynamic_replan_blocks_new_obstacle():
    grid = np.zeros((1,3), dtype=int)
    planner = DStarLite(grid)
    assert planner.replan((0,0),(2,0))
    planner.update_obstacle(1,0)
    assert planner.replan((0,0),(2,0)) is None
    with pytest.raises(ValueError):
        planner.update_obstacle(-1,0)


@pytest.mark.parametrize("planner", [RRT(step=3, max_iter=80, seed=2), RRTStar(step=3, radius=4, max_iter=80, seed=2)])
def test_sampling_planners_clear_and_blocked(planner):
    grid = np.zeros((3,7), dtype=int)
    route = planner.plan(grid,(0,1),(6,1))
    assert route[0] == (0,1) and route[-1] == (6,1)
    assert all(segment_free(grid,a,b) for a,b in zip(route,route[1:], strict=False))
    grid[:,3] = 1
    assert planner.plan(grid,(0,1),(6,1)) is None
    assert planner.plan(grid,(-1,1),(6,1)) is None


def test_segment_rejects_corner_cutting_and_unknown():
    grid = np.array([[0,1],[0,0]])
    assert not segment_free(grid,(0,0),(1,1))
    assert not segment_free(np.array([[0,-1,0]]),(0,0),(2,0))


def test_frontiers_include_edges():
    groups = FrontierExplorer(np.array([[0,-1],[0,0]])).get_frontiers()
    assert {tuple(cell) for group in groups for cell in group} == {(0,0),(1,1)}


def test_icp_returns_proper_rotation():
    source = np.array([[0.,0.],[1.,0.],[0.,2.]])
    transform = ICP().run(source,source + [0.1,0.2])
    assert np.linalg.det(transform[:2,:2]) == pytest.approx(1)
    assert transform[:2,2] == pytest.approx([0.1,0.2])


def test_lookahead_does_not_skip_to_farthest():
    assert PurePursuit(1).compute((0,0,0),[(0,0),(1,0),(0,5)]) == pytest.approx(0)
