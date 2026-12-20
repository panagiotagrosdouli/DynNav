"""Critical-cut upper-bound regression tests."""

import pytest

from dynnav.planners.grid_map import GridMap
from dynnav.recoverability_belief import TopologyHazardBelief, exact_safe_return_probability
from dynnav.recoverability_cut import critical_return_cut_upper_bound


@pytest.mark.parametrize("p", [0.0, 0.1, 0.5, 1.0])
def test_single_corridor_cut_matches_oracle(p):
    grid = GridMap.from_obstacles(3, 1)
    hazard = TopologyHazardBelief({(1, 0): p})
    exact = exact_safe_return_probability(grid, (0, 0), {(2, 0)}, hazard)
    estimate = critical_return_cut_upper_bound(grid, (0, 0), {(2, 0)}, hazard)
    assert estimate.probability_upper_bound == pytest.approx(exact)
    assert exact == pytest.approx(1.0 - p)


def test_parallel_paths_bound_is_optimistic():
    grid = GridMap.from_obstacles(2, 2)
    hazard = TopologyHazardBelief({(1, 0): 0.5, (0, 1): 0.5})
    exact = exact_safe_return_probability(grid, (0, 0), {(1, 1)}, hazard)
    estimate = critical_return_cut_upper_bound(grid, (0, 0), {(1, 1)}, hazard)
    assert exact == pytest.approx(0.75)
    assert estimate.probability_upper_bound == 1.0


def test_invalid_safe_cells_do_not_create_return_paths():
    grid = GridMap.from_obstacles(3, 1, [(1, 0)])
    hazard = TopologyHazardBelief({})
    safe = {(1, 0), (3, 0), (0.5, 0)}
    assert exact_safe_return_probability(grid, (0, 0), safe, hazard) == 0.0
    assert critical_return_cut_upper_bound(grid, (0, 0), safe, hazard).probability_upper_bound == 0.0
