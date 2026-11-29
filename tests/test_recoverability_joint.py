from __future__ import annotations

import pytest

from dynnav.planners.grid_map import GridMap
from dynnav.recoverability_joint import (
    JointTopologyHazardBelief,
    exact_joint_safe_return_probability,
)


def test_correlated_joint_oracle_matches_common_cause_known_answer():
    grid = GridMap.from_obstacles(3, 3, obstacles={(1, 1)})
    top = (1, 0)
    bottom = (1, 2)
    hazard = JointTopologyHazardBelief(
        closure_cells=frozenset({top, bottom}),
        realization_probability={
            frozenset(): 0.5,
            frozenset({top, bottom}): 0.5,
        },
    )

    assert hazard.marginals() == {top: 0.5, bottom: 0.5}
    assert exact_joint_safe_return_probability(grid, (2, 1), {(0, 1)}, hazard) == pytest.approx(0.5)


def test_correlated_joint_oracle_preserves_negative_dependence():
    grid = GridMap.from_obstacles(3, 3, obstacles={(1, 1)})
    top = (1, 0)
    bottom = (1, 2)
    hazard = JointTopologyHazardBelief(
        closure_cells=frozenset({top, bottom}),
        realization_probability={
            frozenset({top}): 0.5,
            frozenset({bottom}): 0.5,
        },
    )

    assert hazard.marginals() == {top: 0.5, bottom: 0.5}
    assert exact_joint_safe_return_probability(grid, (2, 1), {(0, 1)}, hazard) == pytest.approx(1.0)


def test_joint_oracle_conditions_correlated_current_cell_open():
    grid = GridMap.from_obstacles(3, 1)
    current = (2, 0)
    between = (1, 0)
    hazard = JointTopologyHazardBelief(
        closure_cells=frozenset({current, between}),
        realization_probability={
            frozenset(): 0.5,
            frozenset({current, between}): 0.5,
        },
    )

    assert exact_joint_safe_return_probability(grid, current, {(0, 0)}, hazard) == pytest.approx(1.0)


def test_joint_oracle_requires_normalized_distribution():
    grid = GridMap.from_obstacles(3, 1)
    hazard = JointTopologyHazardBelief(
        closure_cells=frozenset({(1, 0)}),
        realization_probability={frozenset(): 0.4, frozenset({(1, 0)}): 0.4},
    )

    with pytest.raises(ValueError, match="sum to 1"):
        exact_joint_safe_return_probability(grid, (2, 0), {(0, 0)}, hazard)


def test_joint_oracle_rejects_undeclared_realization_cells():
    grid = GridMap.from_obstacles(3, 1)
    hazard = JointTopologyHazardBelief(
        closure_cells=frozenset({(1, 0)}),
        realization_probability={frozenset({(2, 0)}): 1.0},
    )

    with pytest.raises(ValueError, match="undeclared hazard cells"):
        exact_joint_safe_return_probability(grid, (2, 0), {(0, 0)}, hazard)


def test_joint_oracle_rejects_impossible_current_cell_conditioning():
    grid = GridMap.from_obstacles(3, 1)
    current = (2, 0)
    hazard = JointTopologyHazardBelief(
        closure_cells=frozenset({current}),
        realization_probability={frozenset({current}): 1.0},
    )

    with pytest.raises(ValueError, match="zero probability"):
        exact_joint_safe_return_probability(grid, current, {(0, 0)}, hazard)


def test_joint_oracle_enforces_exact_enumeration_limit():
    grid = GridMap.from_obstacles(4, 1)
    cells = frozenset({(1, 0), (2, 0), (3, 0)})
    hazard = JointTopologyHazardBelief(
        closure_cells=cells,
        realization_probability={frozenset(): 1.0},
    )

    with pytest.raises(ValueError, match="exact enumeration limited"):
        exact_joint_safe_return_probability(
            grid,
            (0, 0),
            {(0, 0)},
            hazard,
            max_hazard_cells=2,
        )
