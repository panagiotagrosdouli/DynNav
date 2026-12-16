"""Finite-horizon terminal semantics and numerical input contracts."""

import math
from collections import deque
from random import Random

import pytest

from dynnav.commitment_hazard import CommitmentClosure, CommitmentHazardModel
from dynnav.planners.exact_belief_policy import (
    ExactBeliefPolicyConfig,
    exact_finite_horizon_belief_policy,
)
from dynnav.planners.grid_map import GridMap


def solve(grid, start, goal, config, model=None, arming=(), sensitivity=(), specificity=()):
    return exact_finite_horizon_belief_policy(
        grid, start, goal, safe_cells={start}, hazard_model=model or CommitmentHazardModel(()),
        arming_probabilities=arming, detection_sensitivities=sensitivity,
        detection_specificities=specificity, config=config,
    )


def test_zero_horizon_never_executes_an_action():
    grid = GridMap(2, 1)
    config = ExactBeliefPolicyConfig(horizon=0, terminal_failure_cost=37.)
    model = CommitmentHazardModel((CommitmentClosure(((0, 0), (1, 0)), (0, 0), .8),))
    for goal in ((0, 0), (1, 0)):
        result = solve(grid, (0, 0), goal, config, model, (.3,), (.8,), (.9,))
        assert result.success == (goal == (0, 0))
        assert result.value == (0. if goal == (0, 0) else 37.)
        assert result.first_action is None
        assert result.action_values == ()
        assert result.states_evaluated == 1


@pytest.mark.parametrize("name", ["horizon", "max_hazards", "belief_round_digits"])
@pytest.mark.parametrize("bad", [math.nan, math.inf, -math.inf, 6.5, True])
def test_count_domain(name, bad):
    with pytest.raises(ValueError, match=name):
        ExactBeliefPolicyConfig(**{name: bad}).validate()


@pytest.mark.parametrize("name", ["step_cost", "recoverability_weight", "terminal_failure_cost"])
@pytest.mark.parametrize("bad", [math.nan, math.inf, -math.inf])
def test_costs_must_be_finite(name, bad):
    with pytest.raises(ValueError, match=name):
        ExactBeliefPolicyConfig(**{name: bad}).validate()


@pytest.mark.parametrize("start,goal", [((-1, 0), (1, 0)), ((0, 0), (2, 0)),
                                        ((1, 0), (1, 0)), ((0, 0), (1, 0))])
def test_invalid_endpoint_rejected_before_terminal_case(start, goal):
    grid = GridMap.from_obstacles(2, 1, {(1, 0)})
    with pytest.raises(ValueError, match="start and goal"):
        solve(grid, start, goal, ExactBeliefPolicyConfig(horizon=0))


@pytest.mark.parametrize("sensitivity,specificity", [(1., 1.), (.5, .5), (.7, .9)])
def test_one_step_expected_cost_by_total_probability(sensitivity, specificity):
    grid = GridMap(2, 1)
    model = CommitmentHazardModel((CommitmentClosure(((0, 0), (1, 0)), (0, 0), .8),))
    result = solve(grid, (0, 0), (1, 0), ExactBeliefPolicyConfig(horizon=1, recoverability_weight=4.),
                   model, (.3,), (sensitivity,), (specificity,))
    assert result.success and result.first_action == (1, 0)
    assert result.value == pytest.approx(1 + 4 * .3 * .8)


def shortest_distance(grid, start, goal):
    queue = deque([(start, 0)])
    seen = {start}
    while queue:
        (x, y), steps = queue.popleft()
        if (x, y) == goal:
            return steps
        for cell in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
            if cell not in seen and 0 <= cell[0] < grid.width and 0 <= cell[1] < grid.height and cell not in grid.obstacles:
                seen.add(cell)
                queue.append((cell, steps+1))
    return math.inf


def test_no_hazard_horizons_against_bfs():
    for seed in range(30):
        rng = Random(seed)
        start, goal = (0, 0), (2, 2)
        obstacles = {(x, y) for x in range(3) for y in range(3)
                     if (x, y) not in {start, goal} and rng.random() < .25}
        grid = GridMap.from_obstacles(3, 3, obstacles)
        distance = shortest_distance(grid, start, goal)
        for horizon in range(6):
            result = solve(grid, start, goal, ExactBeliefPolicyConfig(horizon=horizon))
            assert result.success == (distance <= horizon)
            if result.success:
                assert result.value == distance
            elif horizon == 0:
                assert result.first_action is None and not result.action_values
                assert result.value == 1_000_000.
            else:
                assert result.value >= 1_000_000.
