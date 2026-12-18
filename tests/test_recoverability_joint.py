from __future__ import annotations

import pytest

from dynnav.planners.grid_map import GridMap
from dynnav.recoverability_belief import TopologyHazardBelief, exact_safe_return_probability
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



def test_joint_oracle_handles_empty_hazards_and_probability_endpoints():
    grid = GridMap.from_obstacles(5, 1)
    empty = JointTopologyHazardBelief(
        closure_cells=frozenset(),
        realization_probability={frozenset(): 1.0},
    )
    assert exact_joint_safe_return_probability(grid, (4, 0), {(0, 0)}, empty) == pytest.approx(1.0)

    closure = (2, 0)
    never_closes = JointTopologyHazardBelief(
        closure_cells=frozenset({closure}),
        realization_probability={frozenset(): 1.0, frozenset({closure}): 0.0},
    )
    always_closes = JointTopologyHazardBelief(
        closure_cells=frozenset({closure}),
        realization_probability={frozenset(): 0.0, frozenset({closure}): 1.0},
    )

    assert exact_joint_safe_return_probability(grid, (4, 0), {(0, 0)}, never_closes) == pytest.approx(1.0)
    assert exact_joint_safe_return_probability(grid, (4, 0), {(0, 0)}, always_closes) == pytest.approx(0.0)


def test_joint_oracle_rejects_negative_and_nonfinite_probability_mass():
    grid = GridMap.from_obstacles(3, 1)
    cell = (1, 0)
    for invalid_mass in (-0.1, float("nan"), float("inf")):
        hazard = JointTopologyHazardBelief(
            closure_cells=frozenset({cell}),
            realization_probability={
                frozenset(): 1.0 - invalid_mass,
                frozenset({cell}): invalid_mass,
            },
        )
        with pytest.raises(ValueError, match="finite and non-negative"):
            exact_joint_safe_return_probability(grid, (2, 0), {(0, 0)}, hazard)



def test_independent_joint_distribution_matches_independent_oracle():
    grid = GridMap.from_obstacles(3, 3, obstacles={(1, 1)})
    top = (1, 0)
    bottom = (1, 2)
    p_top = 0.2
    p_bottom = 0.3
    joint = JointTopologyHazardBelief(
        closure_cells=frozenset({top, bottom}),
        realization_probability={
            frozenset(): (1.0 - p_top) * (1.0 - p_bottom),
            frozenset({top}): p_top * (1.0 - p_bottom),
            frozenset({bottom}): (1.0 - p_top) * p_bottom,
            frozenset({top, bottom}): p_top * p_bottom,
        },
    )

    joint_probability = exact_joint_safe_return_probability(
        grid, (2, 1), {(0, 1)}, joint
    )
    independent_probability = exact_safe_return_probability(
        grid,
        (2, 1),
        {(0, 1)},
        TopologyHazardBelief({top: p_top, bottom: p_bottom}),
    )

    assert joint_probability == pytest.approx(independent_probability)


def test_joint_oracle_accepts_multiple_safe_targets():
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

    assert exact_joint_safe_return_probability(
        grid, (2, 1), {(0, 0), (0, 2)}, hazard
    ) == pytest.approx(0.5)


@pytest.mark.parametrize('limit', [True, -1, 1.5, float('nan'), float('inf'), -float('inf')])
def test_joint_oracle_rejects_invalid_enumeration_limit(limit):
    grid = GridMap.from_obstacles(2, 1)
    hazard = JointTopologyHazardBelief(frozenset(), {frozenset(): 1.0})
    with pytest.raises(ValueError, match='max_hazard_cells'):
        exact_joint_safe_return_probability(grid, (1, 0), {(0, 0)}, hazard, max_hazard_cells=limit)
