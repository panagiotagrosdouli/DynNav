import math

import pytest

from dynnav.planners.grid_map import GridMap, manhattan


def test_direct_grid_map_construction_validates_layers():
    with pytest.raises(ValueError):
        GridMap(2, 2, risk={(0, 0): math.nan})
    with pytest.raises(ValueError):
        GridMap(2, 2, uncertainty={(2, 0): 0.2})


def test_out_of_bounds_queries_are_conservative():
    grid = GridMap(2, 2)
    assert grid.cell_risk((-1, 0)) == 1.0
    assert grid.cell_uncertainty((2, 0)) == 1.0


def test_manhattan_rejects_non_integer_cells():
    with pytest.raises(ValueError):
        manhattan((0.5, 0), (1, 1))
