from __future__ import annotations

import pytest

from dynnav.commitment_hazard import CommitmentClosure, CommitmentHazardModel
from dynnav.planners import commitment_aware_astar as commitment_module
from dynnav.planners.commitment_aware_astar import (
    CommitmentAwareAStarConfig,
    CommitmentPlannerMode,
    commitment_aware_astar,
)
from dynnav.planners.grid_map import GridMap


def _trap_problem():
    # The left safe region is connected to a right-side loop through the sole
    # bridge (1,1). The direct edge into the goal is a commitment trigger: using
    # it can close the bridge behind the robot with probability 0.8. A two-step
    # detour through the upper loop reaches the same goal without activating it.
    grid = GridMap.from_obstacles(4, 3, obstacles={(1, 0), (1, 2)})
    start = (0, 1)
    goal = (3, 1)
    model = CommitmentHazardModel(
        (
            CommitmentClosure(
                trigger=((2, 1), (3, 1)),
                closure_cell=(1, 1),
                closure_probability=0.8,
            ),
        )
    )
    return grid, start, goal, model


def test_shortest_planner_commits_to_risky_direct_edge() -> None:
    grid, start, goal, model = _trap_problem()

    result = commitment_aware_astar(
        grid,
        start,
        goal,
        safe_cells={start},
        hazard_model=model,
        mode=CommitmentPlannerMode.SHORTEST,
    )

    assert result.success
    assert result.geometric_length == 3
    assert result.activated_closure_count == 1
    assert result.final_return_probability == pytest.approx(0.2)


def test_history_aware_planner_takes_detour_to_preserve_return_reliability() -> None:
    grid, start, goal, model = _trap_problem()

    result = commitment_aware_astar(
        grid,
        start,
        goal,
        safe_cells={start},
        hazard_model=model,
        mode=CommitmentPlannerMode.HISTORY_AWARE,
        config=CommitmentAwareAStarConfig(recoverability_weight=4.0),
    )

    assert result.success
    assert result.geometric_length == 5
    assert result.activated_closure_count == 0
    assert result.final_return_probability == pytest.approx(1.0)
    assert result.path[-1] == goal


def test_zero_recoverability_weight_collapses_to_direct_geometric_choice() -> None:
    grid, start, goal, model = _trap_problem()

    result = commitment_aware_astar(
        grid,
        start,
        goal,
        safe_cells={start},
        hazard_model=model,
        mode=CommitmentPlannerMode.HISTORY_AWARE,
        config=CommitmentAwareAStarConfig(recoverability_weight=0.0),
    )

    assert result.geometric_length == 3
    assert result.activated_closure_count == 1


def test_explicitly_empty_safe_set_is_not_replaced_with_start() -> None:
    grid, start, goal, model = _trap_problem()

    result = commitment_aware_astar(
        grid,
        start,
        goal,
        safe_cells=set(),
        hazard_model=model,
        mode=CommitmentPlannerMode.SHORTEST,
    )

    assert result.success
    assert result.final_return_probability == pytest.approx(0.0)


def test_low_closure_probability_does_not_force_unnecessary_detour() -> None:
    grid = GridMap.from_obstacles(4, 3, obstacles={(1, 0), (1, 2)})
    start, goal = (0, 1), (3, 1)
    model = CommitmentHazardModel(
        (
            CommitmentClosure(
                trigger=((2, 1), (3, 1)),
                closure_cell=(1, 1),
                closure_probability=0.05,
            ),
        )
    )

    result = commitment_aware_astar(
        grid,
        start,
        goal,
        safe_cells={start},
        hazard_model=model,
        mode=CommitmentPlannerMode.HISTORY_AWARE,
        config=CommitmentAwareAStarConfig(recoverability_weight=4.0),
    )

    assert result.success
    assert result.geometric_length == 3
    assert result.final_return_probability == pytest.approx(0.95)


def test_shortest_latency_excludes_posthoc_return_profile(monkeypatch: pytest.MonkeyPatch) -> None:
    grid, start, goal, model = _trap_problem()
    diagnostic_calls = 0

    def fake_return_probability(*args, **kwargs):
        nonlocal diagnostic_calls
        diagnostic_calls += 1
        return 1.0

    def fake_perf_counter() -> float:
        # Diagnostic calls happen only after the shortest-path search has
        # already reached the goal. If profiling leaked into planning latency,
        # the second timer read would include this synthetic offset.
        return 10.0 + diagnostic_calls

    monkeypatch.setattr(commitment_module, "_return_probability", fake_return_probability)
    monkeypatch.setattr(commitment_module.time, "perf_counter", fake_perf_counter)

    result = commitment_module.commitment_aware_astar(
        grid,
        start,
        goal,
        safe_cells={start},
        hazard_model=model,
        mode=CommitmentPlannerMode.SHORTEST,
    )

    assert diagnostic_calls == len(result.path)
    assert result.planning_time_ms == pytest.approx(0.0)



def test_history_planner_uses_correlated_joint_oracle() -> None:
    grid = GridMap.from_obstacles(3, 3, obstacles={(1, 1)})
    top = (1, 0)
    bottom = (1, 2)
    model = CommitmentHazardModel(
        (
            CommitmentClosure(((2, 0), (1, 0)), top, 0.5),
            CommitmentClosure(((2, 2), (1, 2)), bottom, 0.5),
        ),
        {
            frozenset(): 0.5,
            frozenset({top, bottom}): 0.5,
        },
    )

    result = commitment_aware_astar(
        grid,
        (2, 1),
        (2, 1),
        safe_cells={(0, 1)},
        hazard_model=model,
        initial_activated_closures=frozenset({0, 1}),
    )

    assert result.success
    assert result.final_return_probability == pytest.approx(0.5)


@pytest.mark.parametrize('field', ['step_cost', 'recoverability_weight', 'heuristic_weight'])
@pytest.mark.parametrize('value', [float('nan'), float('inf'), -float('inf')])
def test_nonfinite_config_rejected(field, value):
    with pytest.raises(ValueError, match=field):
        CommitmentAwareAStarConfig(**{field: value}).validate()


@pytest.mark.parametrize('value', [True, 1.5, float('nan'), float('inf')])
def test_noninteger_hazard_limit_rejected(value):
    with pytest.raises(ValueError, match='max_hazard_cells'):
        CommitmentAwareAStarConfig(max_hazard_cells=value).validate()
