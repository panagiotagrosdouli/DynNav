"""Tests for ROS-independent frontier navigation helpers."""
import math

import pytest

from scripts.dedicated_robot.frontier_navigation import (
    grid_to_world,
    heading_to,
    nearest_free_cell,
    world_to_grid,
)


def test_cell_center_round_trip_with_rotated_origin():
    origin = (1.2, -0.7, math.pi / 2)
    point = grid_to_world((2, 3), 0.5, *origin)
    assert world_to_grid(point, 0.5, *origin) == (2, 3)


def test_nearest_free_cell_recovers_from_unknown_start():
    grid = [[-1, 0], [100, 0]]
    assert nearest_free_cell(grid, (0, 0)) == (1, 0)


def test_heading_to_goal():
    assert heading_to((0.0, 0.0), (0.0, 1.0)) == pytest.approx(math.pi / 2)
