import random
import numpy as np
import pytest

from core.multi_sampling_based_planners import collision_free, prm, rrt, rrt_star, fmt_star, bit_star


@pytest.mark.parametrize("planner", [prm, rrt, rrt_star, fmt_star, bit_star])
def test_invalid_and_identical_endpoints(planner):
    grid = np.zeros((3, 7), dtype=int)
    grid[1, 1] = 1
    assert planner(grid, (1, 1), (2, 6)) is None
    assert planner(grid, (0, 0), (3, 6)) is None
    assert planner(grid, (0, 0), (0, 0)) == [(0, 0)]


def test_corner_collision_is_symmetric():
    grid = np.zeros((3, 7), dtype=int)
    grid[0, 1] = 1
    assert not collision_free((0, 0), (1, 1), grid)
    assert not collision_free((1, 1), (0, 0), grid)
    assert collision_free((2, 0), (2, 6), grid)


@pytest.mark.parametrize("planner,kwargs", [
    (prm, dict(n_samples=30)), (rrt, dict(max_iters=100)),
    (rrt_star, dict(max_iters=100)), (fmt_star, dict(n_samples=30)),
    (bit_star, dict(batches=2, samples_per_batch=30)),
])
def test_rectangular_grid_path_integrity(planner, kwargs):
    grid = np.zeros((5, 9), dtype=int)
    grid[:, 4] = 1
    state = random.getstate()
    try:
        random.seed(17)
        assert planner(grid, (0, 0), (4, 8), **kwargs) is None
    finally:
        random.setstate(state)
