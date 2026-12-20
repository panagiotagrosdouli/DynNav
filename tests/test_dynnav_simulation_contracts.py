import numpy as np
import pytest

from dynnav.research_pipeline import dynamic_obstacles, make_grid
from dynnav.simulation.grid_world import fields as exported_fields


def _config(count=3):
    return {
        "seed": 7,
        "map_size": [8, 10],
        "start": [1, 1],
        "goal": [8, 6],
        "obstacle_density": 0.1,
        "dynamic_obstacle_count": count,
    }


def test_simulation_grid_world_imports_and_exports_fields():
    assert callable(exported_fields)


def test_dynamic_obstacles_are_seeded_free_and_in_bounds():
    cfg = _config()
    grid = make_grid(cfg)
    first = dynamic_obstacles(cfg, grid)
    second = dynamic_obstacles(cfg, grid)
    assert first == second
    assert len(first) == 3
    assert all(grid[y, x] == 0 for x, y in first)
    assert all(0 <= x < grid.shape[1] and 0 <= y < grid.shape[0] for x, y in first)


def test_dynamic_obstacles_reject_excessive_count():
    cfg = _config(count=10_000)
    with pytest.raises(ValueError):
        dynamic_obstacles(cfg, np.zeros((2, 2), dtype=np.int8))
