import pytest
from dynnav.planners.belief_commitment_astar import BeliefCommitmentAStarConfig
from dynnav.planners.robust_commitment_astar import RobustCommitmentAStarConfig
from dynnav.planners.scenario_commitment_astar import ScenarioCommitmentAStarConfig
from dynnav.planners.compressed_commitment_astar import CompressedCommitmentAStarConfig


@pytest.mark.parametrize("config", [BeliefCommitmentAStarConfig,
    RobustCommitmentAStarConfig, ScenarioCommitmentAStarConfig,
    CompressedCommitmentAStarConfig])
@pytest.mark.parametrize("value", [float("nan"), float("inf"), -1])
def test_invalid_weight(config, value):
    with pytest.raises(ValueError):
        config(recoverability_weight=value).validate()


@pytest.mark.parametrize("config", [BeliefCommitmentAStarConfig,
    RobustCommitmentAStarConfig, CompressedCommitmentAStarConfig])
def test_fractional_budget(config):
    with pytest.raises(ValueError):
        config(max_hazard_cells=1.5).validate()


def test_fractional_belief_precision():
    with pytest.raises(ValueError):
        BeliefCommitmentAStarConfig(belief_round_digits=6.5).validate()
