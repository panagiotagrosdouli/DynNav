from __future__ import annotations

import json
import pytest

from dynnav.commitment_hazard import (
    CommitmentClosure,
    CommitmentHazardModel,
    exact_history_conditioned_return_probability,
)
from dynnav.planners.grid_map import GridMap
from dynnav.recoverability_belief import TopologyHazardBelief, exact_safe_return_probability
from dynnav.recoverability_joint import JointTopologyHazardBelief


def test_same_geometric_state_can_have_different_recoverability_after_commitment() -> None:
    grid = GridMap.from_obstacles(4, 3, obstacles={(1, 0), (1, 2)})
    safe = {(0, 1)}
    current = (3, 1)
    model = CommitmentHazardModel(
        (
            CommitmentClosure(
                trigger=((2, 2), (3, 2)),
                closure_cell=(1, 1),
                closure_probability=0.8,
            ),
        )
    )

    uncommitted_path = ((0, 1), (1, 1), (2, 1), (2, 0), (3, 0), current)
    committed_path = ((0, 1), (1, 1), (2, 1), (2, 2), (3, 2), current)

    uncommitted = exact_history_conditioned_return_probability(
        grid, uncommitted_path, safe, model
    )
    committed = exact_history_conditioned_return_probability(
        grid, committed_path, safe, model
    )

    assert uncommitted == pytest.approx(1.0)
    assert committed == pytest.approx(0.2)


def test_state_only_oracle_cannot_represent_trigger_history_without_augmented_state() -> None:
    grid = GridMap.from_obstacles(4, 3, obstacles={(1, 0), (1, 2)})
    current = (3, 1)
    safe = {(0, 1)}

    state_only = exact_safe_return_probability(
        grid,
        current,
        safe,
        TopologyHazardBelief({}),
    )

    assert state_only == pytest.approx(1.0)


def test_model_only_activates_hazards_from_traversed_directed_edges() -> None:
    grid = GridMap.from_obstacles(3, 2)
    closure = CommitmentClosure(
        trigger=((1, 0), (2, 0)),
        closure_cell=(1, 0),
        closure_probability=0.6,
    )
    model = CommitmentHazardModel((closure,))

    forward = model.activated_hazard_for_path(grid, ((0, 0), (1, 0), (2, 0)))
    reverse = model.activated_hazard_for_path(grid, ((2, 0), (1, 0), (0, 0)))

    assert forward.closure_probability == {(1, 0): 0.6}
    assert reverse.closure_probability == {}


def test_commitment_model_rejects_non_adjacent_trigger() -> None:
    grid = GridMap.from_obstacles(4, 1)
    model = CommitmentHazardModel(
        (
            CommitmentClosure(
                trigger=((0, 0), (2, 0)),
                closure_cell=(1, 0),
                closure_probability=0.5,
            ),
        )
    )

    with pytest.raises(ValueError, match="not a traversable grid edge"):
        model.validate(grid)


def test_history_evaluator_rejects_non_traversable_path() -> None:
    grid = GridMap.from_obstacles(4, 1)
    model = CommitmentHazardModel(())

    with pytest.raises(ValueError, match="non-traversable transition"):
        model.activated_hazard_for_path(grid, ((0, 0), (2, 0)))


def test_same_closure_cell_rejects_conflicting_probabilities() -> None:
    grid = GridMap.from_obstacles(4, 2)
    model = CommitmentHazardModel(
        (
            CommitmentClosure(((0, 0), (1, 0)), (2, 0), 0.2),
            CommitmentClosure(((0, 1), (1, 1)), (2, 0), 0.8),
        )
    )

    with pytest.raises(ValueError, match="same closure cell"):
        model.validate(grid)



def test_joint_history_oracle_distinguishes_equal_marginals_with_dependence() -> None:
    grid = GridMap.from_obstacles(3, 3, obstacles={(1, 1)})
    top = (1, 0)
    bottom = (1, 2)
    closures = (
        CommitmentClosure(((2, 0), (1, 0)), top, 0.5),
        CommitmentClosure(((1, 2), (2, 2)), bottom, 0.5),
    )
    path = (
        (2, 1),
        (2, 0),
        top,
        (0, 0),
        (0, 1),
        (0, 2),
        bottom,
        (2, 2),
        (2, 1),
    )
    positively_dependent = CommitmentHazardModel(
        closures,
        {
            frozenset(): 0.5,
            frozenset({top, bottom}): 0.5,
        },
    )
    negatively_dependent = CommitmentHazardModel(
        closures,
        {
            frozenset({top}): 0.5,
            frozenset({bottom}): 0.5,
        },
    )

    positive_probability = exact_history_conditioned_return_probability(
        grid, path, {(0, 1)}, positively_dependent
    )
    negative_probability = exact_history_conditioned_return_probability(
        grid, path, {(0, 1)}, negatively_dependent
    )

    assert positive_probability == pytest.approx(0.5)
    assert negative_probability == pytest.approx(1.0)


def test_joint_model_rejects_marginals_inconsistent_with_closure_declarations() -> None:
    grid = GridMap.from_obstacles(3, 3, obstacles={(1, 1)})
    model = CommitmentHazardModel(
        (
            CommitmentClosure(((2, 0), (1, 0)), (1, 0), 0.4),
            CommitmentClosure(((2, 2), (1, 2)), (1, 2), 0.5),
        ),
        {
            frozenset(): 0.5,
            frozenset({(1, 0), (1, 2)}): 0.5,
        },
    )

    with pytest.raises(ValueError, match="marginals must match"):
        model.validate(grid)



def test_raw_joint_undeclared_cells_are_rejected_before_active_projection() -> None:
    top = (1, 0)
    bottom = (1, 2)
    undeclared = (0, 0)
    model = CommitmentHazardModel(
        (
            CommitmentClosure(((2, 0), (1, 0)), top, 0.5),
            CommitmentClosure(((1, 2), (2, 2)), bottom, 0.5),
        ),
        {
            frozenset(): 0.5,
            frozenset({top, undeclared}): 0.5,
        },
    )

    with pytest.raises(ValueError, match="undeclared hazard cells"):
        model.joint_belief_for_active_closures(frozenset({0}))


def test_raw_negative_joint_mass_cannot_become_valid_after_projection() -> None:
    top = (1, 0)
    bottom = (1, 2)
    model = CommitmentHazardModel(
        (
            CommitmentClosure(((2, 0), (1, 0)), top, 1.0),
            CommitmentClosure(((1, 2), (2, 2)), bottom, 1.0),
        ),
        {
            frozenset({top}): -0.1,
            frozenset({top, bottom}): 1.1,
        },
    )

    with pytest.raises(ValueError, match="finite and non-negative"):
        model.joint_belief_for_active_closures(frozenset({0}))


def test_malformed_realization_key_is_rejected_before_projection() -> None:
    top = (1, 0)
    model = CommitmentHazardModel(
        (CommitmentClosure(((2, 0), (1, 0)), top, 1.0),),
        {(top,): 1.0},
    )

    with pytest.raises(ValueError, match="must be frozensets"):
        model.joint_belief_for_active_closures(frozenset({0}))


def test_joint_model_defensively_copies_probability_mappings() -> None:
    top = (1, 0)
    source = {frozenset(): 0.5, frozenset({top}): 0.5}
    belief = JointTopologyHazardBelief(frozenset({top}), source)
    model = CommitmentHazardModel(
        (CommitmentClosure(((2, 0), (1, 0)), top, 0.5),),
        source,
    )
    source[frozenset()] = 0.0
    source[frozenset({top})] = 1.0

    assert belief.marginals() == {top: 0.5}
    assert model.joint_belief_for_active_closures(frozenset({0})).marginals() == {top: 0.5}
    with pytest.raises(TypeError):
        belief.realization_probability[frozenset()] = 1.0
    with pytest.raises(TypeError):
        model.joint_realization_probability[frozenset()] = 1.0


def test_duplicate_triggers_for_one_cell_share_one_joint_event() -> None:
    grid = GridMap.from_obstacles(3, 2)
    shared_cell = (1, 0)
    model = CommitmentHazardModel(
        (
            CommitmentClosure(((0, 0), (1, 0)), shared_cell, 0.5),
            CommitmentClosure(((2, 0), (1, 0)), shared_cell, 0.5),
        ),
        {
            frozenset(): 0.5,
            frozenset({shared_cell}): 0.5,
        },
    )

    model.validate(grid)
    hazard = model.joint_belief_for_active_closures(frozenset({0, 1}))

    assert hazard.closure_cells == frozenset({shared_cell})
    assert hazard.marginals() == {shared_cell: 0.5}


def test_joint_model_has_explicit_json_safe_serialization() -> None:
    top = (1, 0)
    bottom = (1, 2)
    model = CommitmentHazardModel(
        (
            CommitmentClosure(((0, 0), (1, 0)), top, 0.5),
            CommitmentClosure(((0, 2), (1, 2)), bottom, 0.5),
        ),
        {
            frozenset(): 0.5,
            frozenset({top, bottom}): 0.5,
        },
    )

    payload = model.to_dict()
    encoded = json.dumps(payload, sort_keys=True)
    restored = CommitmentHazardModel.from_dict(json.loads(encoded))

    assert restored.joint_belief_for_active_closures(frozenset({0, 1})).marginals() == {
        top: 0.5,
        bottom: 0.5,
    }
    assert restored.joint_belief_for_active_closures(frozenset({0, 1})).realization_probability == (
        model.joint_belief_for_active_closures(frozenset({0, 1})).realization_probability
    )


def test_joint_model_serialization_rejects_invalid_mass() -> None:
    payload = {
        "closures": [
            {
                "source": [0, 0],
                "target": [1, 0],
                "closure_cell": [1, 0],
                "closure_probability": 0.5,
            }
        ],
        "joint_realization_probability": [
            {"realized_cells": [], "probability": -0.1},
            {"realized_cells": [[1, 0]], "probability": 1.1},
        ],
    }

    with pytest.raises(ValueError, match="finite and non-negative"):
        CommitmentHazardModel.from_dict(payload)
