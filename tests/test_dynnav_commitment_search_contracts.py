import pytest
from dynnav.planners.grid_map import GridMap
from dynnav.planners.commitment_aware_astar import commitment_aware_astar
from dynnav.planners.commitment_cut_astar import commitment_cut_astar, CommitmentCutAStarConfig
from dynnav.planners.commitment_safe_return_astar import commitment_safe_return_astar, SafeReturnConstraintConfig


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -1])
def test_invalid_cut_weight(value):
    with pytest.raises(ValueError):
        CommitmentCutAStarConfig(recoverability_weight=value).validate()


@pytest.mark.parametrize("value", [True, 1.5, -1])
def test_invalid_hazard_budget(value):
    with pytest.raises(ValueError):
        SafeReturnConstraintConfig(max_hazard_cells=value).validate()


@pytest.mark.parametrize("planner", [commitment_aware_astar, commitment_cut_astar, commitment_safe_return_astar])
def test_no_hazard_shortest_path(planner):
    result = planner(GridMap(4, 3), (0, 0), (3, 2))
    assert result.success
    assert result.geometric_length == 5


@pytest.mark.parametrize("planner", [commitment_aware_astar, commitment_cut_astar, commitment_safe_return_astar])
def test_empty_safe_set(planner):
    with pytest.raises(ValueError):
        planner(GridMap(3, 3), (0, 0), (2, 2), safe_cells=set())
