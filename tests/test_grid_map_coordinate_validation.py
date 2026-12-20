"""Regression tests for discrete grid geometry."""

import pytest

from dynnav.planners.grid_map import GridMap


@pytest.mark.parametrize("width", [0, -1, 2.5, True, float("nan")])
def test_invalid_grid_width(width):
    with pytest.raises(ValueError):
        GridMap.from_obstacles(width, 3)


@pytest.mark.parametrize("cell", [(0.5, 1), (True, 1), (-1, 0), (3, 0)])
def test_invalid_cell(cell):
    grid = GridMap.from_obstacles(3, 3)
    assert not grid.in_bounds(cell)
    assert not grid.passable(cell)
    with pytest.raises(ValueError):
        GridMap.from_obstacles(3, 3, [cell])


def test_valid_integer_cell():
    grid = GridMap.from_obstacles(3, 3)
    assert grid.passable((1, 1))
    assert len(grid.neighbors4((1, 1))) == 4
