"""Regression tests for the legacy coverage/frontier planner, without ROS."""

import math

import numpy as np
import pytest

from cpp_extension.coverage_grid import CoverageGrid
from cpp_extension.cpp_manager import CPPManager
from cpp_extension.frontier_selector import find_frontiers


def test_rotated_origin_and_cell_centers():
    grid = CoverageGrid(4, 3, 0.5, 2.0, -3.0, math.pi / 2)
    for y in range(3):
        for x in range(4):
            assert grid.world_to_cell(*grid.cell_center((x, y))) == (x, y)
    assert grid.mark_visited(*grid.cell_center((1, 2))) == (1, 2)
    assert grid.coverage[2, 1] == 1
    assert grid.coverage_ratio() == pytest.approx(1/12)


def test_negative_coordinates_not_truncated_to_zero():
    grid = CoverageGrid(2, 2, 1.0)
    assert grid.mark_visited(-0.1, 0.1) is None
    assert grid.mark_visited(float("nan"), 0.1) is None
    assert grid.coverage_ratio() == 0


@pytest.mark.parametrize("size,resolution", [(0, 1), (3, 0), (3, float("nan"))])
def test_invalid_geometry(size, resolution):
    with pytest.raises(ValueError):
        CoverageGrid(size, 3, resolution)


def test_boundary_frontier_and_diagonal_only_unknown():
    occupancy = np.array([[0, -1], [0, 0]])
    assert set(find_frontiers(occupancy, np.zeros_like(occupancy))) == {(0, 0), (1, 1)}
    with pytest.raises(ValueError):
        find_frontiers(occupancy, np.zeros((3, 3)))


def test_nearest_reachable_frontier_not_first_scan_order():
    occupancy = np.array([
        [-1, 0, 100, -1, 0],
        [0, 0, 100, 0, 0],
        [0, 0, 100, 0, -1],
        [0, 0, 100, 0, 0],
    ])
    manager = CPPManager(5, 4, 1.0)
    assert manager.decide_next_goal(occupancy) is None
    manager.update_pose(3.5, 2.5)
    assert manager.decide_next_goal(occupancy) == (3, 1)


def test_disconnected_frontier_returns_none():
    occupancy = np.array([[0, 100, 0, -1], [0, 100, 0, 100]])
    manager = CPPManager(4, 2, 1)
    manager.update_pose(0.5, 0.5)
    assert manager.decide_next_goal(occupancy) is None
    manager.update_pose(-0.1, 0.5)
    assert manager.decide_next_goal(occupancy) is None
