"""Online replanning budget regression tests."""

import pytest

from dynnav.planners.grid_map import GridMap
from dynnav.planners.online_recoverability import EpisodeStatus, OnlineRecoverabilityPlanner


def test_step_budget():
    planner = OnlineRecoverabilityPlanner(GridMap.from_obstacles(4, 1), (0, 0), (3, 0))
    result = planner.run(max_steps=1)
    assert result.status == EpisodeStatus.STEP_LIMIT
    assert result.path_length == 1


def test_goal_at_exact_budget():
    planner = OnlineRecoverabilityPlanner(GridMap.from_obstacles(2, 1), (0, 0), (1, 0))
    assert planner.run(max_steps=1).success


def test_blocked_initial_position():
    planner = OnlineRecoverabilityPlanner(GridMap.from_obstacles(2, 1, [(0, 0)]), (0, 0), (1, 0))
    assert planner.run().status == EpisodeStatus.IRREVERSIBLE_FAILURE


@pytest.mark.parametrize("limit", [0, -1, 1.5, True])
def test_invalid_step_limit(limit):
    planner = OnlineRecoverabilityPlanner(GridMap.from_obstacles(2, 1), (0, 0), (1, 0))
    with pytest.raises(ValueError):
        planner.run(max_steps=limit)


def test_fractional_update_step():
    planner = OnlineRecoverabilityPlanner(GridMap.from_obstacles(2, 1), (0, 0), (1, 0))
    with pytest.raises(ValueError):
        planner.run({0.5: []})
