"""Rare observations and optional unrounded binary64 belief memoization."""

import math
from fractions import Fraction as F
from random import Random

import pytest

from dynnav.activation_belief import ActivationBelief
from dynnav.commitment_hazard import CommitmentClosure, CommitmentHazardModel
from dynnav.planners.exact_belief_policy import (
    ExactBeliefPolicyConfig,
    _key,
    _observation_branches,
    exact_finite_horizon_belief_policy,
)
from dynnav.planners.grid_map import GridMap


def test_rare_negative_observation_is_not_erased_by_complement():
    p = math.nextafter(1., 0.)
    belief = ActivationBelief({frozenset({0}): p, frozenset(): 1 - p})
    branches = _observation_branches(belief, 0, sensitivity=1., specificity=.25)
    assert len(branches) == 2
    assert branches[1][0] == (1 - p) / 4
    assert branches[1][1].probability_by_active_set == {frozenset(): 1.}


def test_small_inactive_mass_is_not_erased_by_rounded_marginal():
    # The validation tolerance permits this represented categorical belief.
    belief = ActivationBelief({frozenset({0}): 1., frozenset(): 1e-20})
    branches = _observation_branches(belief, 0, sensitivity=0., specificity=0.)
    assert len(branches) == 2
    assert branches[0][0] == 1e-20
    assert branches[0][1].probability_by_active_set == {frozenset(): 1.}
    assert math.fsum(p for p, _ in branches) == 1.


def test_unrounded_key_distinguishes_represented_belief_masses():
    a = ActivationBelief({frozenset(): .5, frozenset({0}): .5})
    b = ActivationBelief({frozenset(): .5000001, frozenset({0}): .4999999})
    assert _key(a, digits=6) == _key(b, digits=6)
    assert _key(a, digits=None) != _key(b, digits=None)
    assert _key(a, digits=None) == _key(ActivationBelief(dict(reversed(list(a.probability_by_active_set.items())))), digits=None)


def test_rounding_collision_changes_future_cost_in_corridor():
    grid = GridMap(3, 1)
    model = CommitmentHazardModel((CommitmentClosure(((0, 0), (1, 0)), (0, 0), 1.),))

    def run(digits):
        return exact_finite_horizon_belief_policy(
            grid, (0, 0), (2, 0), safe_cells={(0, 0)}, hazard_model=model,
            arming_probabilities=(.5,), detection_sensitivities=(.5000001,),
            detection_specificities=(.5000001,), config=ExactBeliefPolicyConfig(
                horizon=2, recoverability_weight=1000., belief_round_digits=digits),
        )

    rounded, unrounded = run(6), run(None)
    # Each of the two forced steps has expected cost 1 + 1000 * P(armed).
    assert unrounded.value == pytest.approx(1002., rel=0, abs=1e-10)
    assert rounded.value == pytest.approx(1002.0001, rel=0, abs=1e-10)
    assert rounded.states_evaluated < unrounded.states_evaluated
    assert ExactBeliefPolicyConfig().belief_round_digits == 12


def neighbors(cell, free):
    return sorted(v for v in free if abs(v[0] - cell[0]) + abs(v[1] - cell[1]) == 1)


def connected(start, goal, free):
    if start not in free or goal not in free:
        return False
    seen = {start}
    pending = [start]
    while pending:
        for v in neighbors(pending.pop(), free):
            if v not in seen:
                seen.add(v)
                pending.append(v)
    return goal in seen


def rational_tree(free, start, goal, trigger, closed_cell, closure, q, sens, spec, horizon):
    """Independent single-hazard finite policy tree, no memoization."""
    def actions(cell, p, left):
        values = {}
        for v in neighbors(cell, free):
            predicted = p + (1 - p) * q if (cell, v) == trigger else p
            if (cell, v) == trigger:
                likelihoods = [(sens, 1 - spec), (1 - sens, spec)]
            else:
                likelihoods = [(F(1), F(1))]
            cost = F(0)
            for l_armed, l_inactive in likelihoods:
                mass = predicted * l_armed + (1 - predicted) * l_inactive
                if not mass:
                    continue
                posterior = predicted * l_armed / mass
                lost = (closed_cell != v and not connected(v, start, free - {closed_cell}))
                risk = posterior * closure if lost else F(0)
                cost += mass * (1 + 8 * risk + value(v, posterior, left - 1))
            values[v] = cost
        return values

    def value(cell, p, left):
        if cell == goal:
            return F(0)
        if not left:
            return F(1_000_000)
        return min(actions(cell, p, left).values())

    root = actions(start, F(0), horizon) if horizon else {}
    return value(start, F(0), horizon), root


def test_unrounded_policy_against_independent_rational_tree():
    all_cells = {(x, y) for x in range(3) for y in range(2)}
    start, goal = (0, 0), (2, 0)
    choices = (F(0), F(1, 8), F(1, 2), F(7, 8), F(1))
    for seed in range(40):
        rng = Random(seed)
        # Keep the bottom corridor connected; any upper cell attaches to it.
        free = {v for v in all_cells if v[1] == 0 or rng.random() < .5}
        trigger = rng.choice([(u, v) for u in sorted(free) for v in neighbors(u, free)])
        closure_cell = rng.choice(sorted(free))
        q, sens, spec, closure = (rng.choice(choices) for _ in range(4))
        grid = GridMap.from_obstacles(3, 2, all_cells - free)
        model = CommitmentHazardModel((CommitmentClosure(trigger, closure_cell, float(closure)),))
        for horizon in range(5):
            want, want_actions = rational_tree(free, start, goal, trigger, closure_cell,
                                                closure, q, sens, spec, horizon)
            got = exact_finite_horizon_belief_policy(
                grid, start, goal, safe_cells={start}, hazard_model=model,
                arming_probabilities=(float(q),), detection_sensitivities=(float(sens),),
                detection_specificities=(float(spec),), config=ExactBeliefPolicyConfig(
                    horizon=horizon, belief_round_digits=None),
            )
            assert got.value == pytest.approx(float(want), rel=1e-12, abs=1e-10), (seed, horizon)
            assert dict(got.action_values) == pytest.approx({k: float(v) for k, v in want_actions.items()}, rel=1e-12, abs=1e-10)
            if horizon:
                assert want_actions[got.first_action] == min(want_actions.values())
