from dynnav.commitment_hazard import CommitmentClosure, CommitmentHazardModel
from dynnav.planners.commitment_aware_astar import (
    CommitmentPlannerMode,
    commitment_aware_astar,
)
from dynnav.planners.grid_map import GridMap


def test_empty_safe_set_is_preserved_when_hazard_model_is_explicit():
    grid = GridMap.from_obstacles(4, 3, obstacles={(1, 0), (1, 2)})
    model = CommitmentHazardModel(
        (CommitmentClosure(((2, 1), (3, 1)), (1, 1), 0.8),)
    )
    result = commitment_aware_astar(
        grid,
        (0, 1),
        (3, 1),
        safe_cells=set(),
        hazard_model=model,
        mode=CommitmentPlannerMode.SHORTEST,
    )
    assert result.success
    assert result.final_return_probability == 0.0
