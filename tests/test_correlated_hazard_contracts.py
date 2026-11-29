from __future__ import annotations

import pytest

from dynnav.activation_belief import ActivationBelief, expected_safe_return_probability
from dynnav.commitment_hazard import CommitmentClosure, CommitmentHazardModel
from dynnav.config import DynNavConfig
from dynnav.experiments.commitment_execution_benchmark import (
    _realize_after_commitment,
    _state_only_marginal_hazard,
)
from dynnav.planners.commitment_cut_astar import commitment_cut_astar
from dynnav.planners.commitment_safe_return_astar import commitment_safe_return_astar
from dynnav.planners.grid_map import GridMap


def _correlated_model() -> CommitmentHazardModel:
    closure_cell = (1, 0)
    return CommitmentHazardModel(
        (CommitmentClosure(((2, 0), (1, 0)), closure_cell, 0.5),),
        {
            frozenset(): 0.5,
            frozenset({closure_cell}): 0.5,
        },
    )


def test_hard_safe_return_planner_rejects_correlated_model() -> None:
    grid = GridMap.from_obstacles(3, 1)
    with pytest.raises(ValueError, match="does not support correlated"):
        commitment_safe_return_astar(
            grid,
            (2, 0),
            (0, 0),
            safe_cells={(0, 0)},
            hazard_model=_correlated_model(),
        )


def test_critical_cut_planner_rejects_correlated_model() -> None:
    grid = GridMap.from_obstacles(3, 1)
    with pytest.raises(ValueError, match="does not support correlated"):
        commitment_cut_astar(
            grid,
            (2, 0),
            (0, 0),
            safe_cells={(0, 0)},
            hazard_model=_correlated_model(),
        )


def test_activation_belief_evaluator_rejects_correlated_model() -> None:
    grid = GridMap.from_obstacles(3, 1)
    with pytest.raises(ValueError, match="does not support correlated"):
        expected_safe_return_probability(
            grid,
            (2, 0),
            {(0, 0)},
            _correlated_model(),
            ActivationBelief.certain_inactive(),
        )


def test_independent_execution_consumers_reject_correlated_model() -> None:
    grid = GridMap.from_obstacles(3, 1)
    model = _correlated_model()
    with pytest.raises(ValueError, match="does not support correlated"):
        _realize_after_commitment(grid, (2, 0), model, {0}, seed=7)
    with pytest.raises(ValueError, match="does not support correlated"):
        _state_only_marginal_hazard(model)


def test_dynnav_yaml_config_rejects_unsupported_correlated_hazard_keys(tmp_path) -> None:
    config_path = tmp_path / "correlated.yaml"
    config_path.write_text("correlated_hazards: []\n", encoding="utf-8")

    with pytest.raises(ValueError, match="not supported by DynNavConfig"):
        DynNavConfig.from_yaml(config_path)



def test_dynnav_yaml_config_allows_unrelated_joint_state_keys(tmp_path) -> None:
    config_path = tmp_path / "joint_state.yaml"
    config_path.write_text("joint_state_topic: /robot/joint_states\nseed: 4\n", encoding="utf-8")

    assert DynNavConfig.from_yaml(config_path).seed == 4
