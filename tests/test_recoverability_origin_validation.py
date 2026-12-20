"""Structural recoverability origin regression tests."""

import pytest

from dynnav.planners.grid_map import GridMap
from dynnav.recoverability import bottleneck_exposure, escape_option_count


@pytest.mark.parametrize("cell", [(-1, 0), (3, 0), (1, 1), (0.5, 0)])
def test_invalid_origin(cell):
    grid = GridMap.from_obstacles(3, 3, [(1, 1)])
    with pytest.raises(ValueError):
        escape_option_count(grid, cell)
    with pytest.raises(ValueError):
        bottleneck_exposure(grid, cell)


def test_corridor_escape_branches():
    grid = GridMap.from_obstacles(3, 1)
    assert escape_option_count(grid, (1, 0)) == 2
    assert escape_option_count(grid, (0, 0)) == 1
    assert bottleneck_exposure(grid, (0, 0)) == 1.0


def test_open_grid_connected_exits():
    grid = GridMap.from_obstacles(3, 3)
    assert escape_option_count(grid, (1, 1)) == 1
    assert bottleneck_exposure(grid, (1, 1)) == 0.0
