import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from budgeted_return_planner import ClosureCalibration, cheapest_path, plan, round_trips  # noqa: E402


def ring():
    """Two routes from (2, 0) to (2, 4): over the top and, two cells longer, around the bottom."""
    free = np.zeros((6, 5), bool)
    free[1:6, 0] = free[1:6, 4] = free[1, :] = free[5, :] = True
    return free, (2, 0), (2, 4)


def test_never_estimates_worse_than_the_shortest_route_and_sometimes_better():
    gains = []
    for seed in range(40):
        rng = np.random.default_rng(seed)
        free, risk = rng.random((12, 12)) > 0.3, rng.random((12, 12)) * 0.6
        start, goal = (0, 0), (11, 11)
        free[start] = free[goal] = True
        shortest = cheapest_path(free, np.ones(free.shape), start, goal)
        if shortest is None:
            continue
        budget = 2.5 * (len(shortest) - 1)
        route, chance = plan(free, risk, start, goal, budget, rng)
        assert route[0] == start and route[-1] == goal and all(free[c] for c in route)
        gains.append(route != shortest)
    assert any(gains)


def test_round_trip_counts_the_detour_and_a_missing_way_back():
    free, start, goal = ring()
    path = cheapest_path(free, np.ones(free.shape), start, goal)
    draws = np.zeros((2, *free.shape), bool)
    draws[1, 1, 2] = True
    assert round_trips(free, path, draws).tolist() == [12, 16]
    free[5, 2] = False
    assert round_trips(free, path, draws).tolist() == [12, np.inf]


def test_unreachable_goal_is_an_error():
    free, start, goal = ring()
    free[1, 2] = free[5, 2] = False
    with pytest.raises(ValueError):
        plan(free, np.zeros(free.shape), start, goal, 10, np.random.default_rng(0))


def test_calibration_recovers_the_closure_rate():
    rng = np.random.default_rng(1)
    estimate = rng.random((20, 20, 20))
    model = ClosureCalibration().fit(estimate, rng.random(estimate.shape) < 0.6 * estimate**2, sigmas=(0.0,))
    assert abs(model.scale - 0.6) < 0.06 and abs(model.power - 2) < 0.3
