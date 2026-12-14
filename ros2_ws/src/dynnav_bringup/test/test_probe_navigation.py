"""Pure map selection tests; no ROS/Gazebo dependency."""
import importlib.util
import math
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "probe_navigation", Path(__file__).resolve().parents[1] / "scripts" / "probe_navigation.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
choose_goal = module.choose_goal


def test_free_map_selects_first_candidate():
    assert choose_goal([0]*1600, 40, 40, 0.1, (0,0,0), (2,2)) == (2.8,2,0)


@pytest.mark.parametrize("fill", [-1, 100, 50])
def test_unobserved_or_occupied_cells_are_not_free(fill):
    assert choose_goal([fill]*1600, 40, 40, 0.1, (0,0,0), (2,2)) is None


def test_near_boundary_rejected():
    assert choose_goal([0]*1600, 40, 40, 0.1, (0,0,0), (0.1,0.1)) is None


def test_rotated_origin():
    assert choose_goal([0]*1600, 40, 40, 0.1, (4,0,math.pi/2), (2,2)) == (2.8,2,0)


def test_wall_rejects_first_direction():
    data = [0]*1600
    data[20*40+27] = 100
    goal = choose_goal(data, 40, 40, 0.1, (0,0,0), (2,2))
    assert goal is not None
    assert goal[2] != 0


@pytest.mark.parametrize("resolution", [0, -0.1, float("nan")])
def test_invalid_resolution(resolution):
    with pytest.raises(ValueError):
        choose_goal([0]*1600, 40, 40, resolution, (0,0,0), (2,2))


def test_candidate_filter_keeps_original_clearance_gate():
    goal = choose_goal([0]*1600, 40, 40, 0.1, (0,0,0), (2,2),
                       candidate_check=lambda g: g[2] == math.pi/2)
    assert goal is not None and goal[2] == math.pi/2
    assert choose_goal([0]*1600, 40, 40, 0.1, (0,0,0), (2,2),
                       candidate_check=lambda g: False) is None


def test_zero_cost_reachability_blocks_inflation_and_unknown():
    bfs = module.zero_cost_reachability([0,1,0,0,0,255], 3, 2, 1., (0.,0.), (.5,.5))
    assert bfs((.5,.5)) == 0
    assert bfs((1.5,1.5)) == 2
    assert bfs((1.5,.5)) is None
    assert bfs((2.5,.5)) is None
    assert bfs((2.5,1.5)) is None
    assert bfs((-1.,0.)) is None


def test_zero_cost_reachability_rejects_nonzero_start():
    bfs = module.zero_cost_reachability([254,0,0,0],2,2,1.,(0.,0.),(.5,.5))
    assert bfs((1.5,1.5)) is None
