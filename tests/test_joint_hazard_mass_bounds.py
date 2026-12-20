"""Joint hazard probability regression tests."""

import pytest

from dynnav.planners.grid_map import GridMap
from dynnav.recoverability_joint import JointTopologyHazardBelief, exact_joint_safe_return_probability


@pytest.mark.parametrize("mass", [1.0000000000001, -0.1, float("nan"), float("inf")])
def test_invalid_mass(mass):
    hazard = JointTopologyHazardBelief(frozenset(), {frozenset(): mass})
    with pytest.raises(ValueError):
        hazard.validate_distribution()


def test_correlated_parallel_closures():
    grid = GridMap.from_obstacles(2, 2)
    cells = frozenset({(1, 0), (0, 1)})
    hazard = JointTopologyHazardBelief(cells, {frozenset(): 0.5, cells: 0.5})
    assert exact_joint_safe_return_probability(grid, (0, 0), {(1, 1)}, hazard) == pytest.approx(0.5)


def test_conditioning_correlated_current_cell():
    grid = GridMap.from_obstacles(3, 1)
    cells = frozenset({(0, 0), (1, 0)})
    hazard = JointTopologyHazardBelief(cells, {frozenset(): 0.5, cells: 0.5})
    assert exact_joint_safe_return_probability(grid, (0, 0), {(2, 0)}, hazard) == pytest.approx(1.0)
