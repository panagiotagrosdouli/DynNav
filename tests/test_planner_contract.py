"""One contract for every planner: same inputs, same rules, checked against a search written only for this test."""

import itertools
import math
import random
import re
from pathlib import Path

import pytest

from dynnav.commitment_hazard import CommitmentClosure, CommitmentHazardModel
from dynnav.planners.astar import astar
from dynnav.planners.belief_commitment_astar import BeliefCommitmentAStarConfig, belief_commitment_astar
from dynnav.planners.commitment_aware_astar import (
    CommitmentAwareAStarConfig,
    CommitmentPlannerMode,
    commitment_aware_astar,
)
from dynnav.planners.commitment_cut_astar import commitment_cut_astar
from dynnav.planners.commitment_safe_return_astar import SafeReturnConstraintConfig, commitment_safe_return_astar
from dynnav.planners.compressed_commitment_astar import compressed_commitment_astar
from dynnav.planners.grid_map import GridMap
from dynnav.planners.hazard_reliability_astar import hazard_reliability_astar
from dynnav.planners.online_recoverability import OnlineRecoverabilityPlanner
from dynnav.planners.recoverability_astar import recoverability_astar
from dynnav.planners.recoverability_dstar_lite import RecoverabilityDStarLite
from dynnav.planners.robust_commitment_astar import (
    ProbabilityInterval,
    RobustCommitmentAStarConfig,
    robust_commitment_astar,
)
from dynnav.planners.scenario_commitment_astar import JointDependenceMode, scenario_commitment_astar
from dynnav.planners.self_aware_astar import self_aware_astar

WEIGHT = 4.0  # the default recoverability weight of these planners; the belief planner uses 8

HISTORY = {
    "commitment_aware": commitment_aware_astar,
    "compressed": compressed_commitment_astar,
    "cut": commitment_cut_astar,
    "robust": robust_commitment_astar,
    "scenario": scenario_commitment_astar,
    "safe_return": commitment_safe_return_astar,
}
ALL = {
    **HISTORY,
    "belief": belief_commitment_astar,
    "astar": astar,
    "self_aware": self_aware_astar,
    "recoverability": recoverability_astar,
    "hazard_reliability": hazard_reliability_astar,
    "dstar_lite": lambda grid, start, goal: RecoverabilityDStarLite(grid, start, goal).plan(),
    "online": lambda grid, start, goal: OnlineRecoverabilityPlanner(grid, start, goal).run(),
}


def route(result):
    return tuple(getattr(result, "path", None) or getattr(result, "trajectory", ()))


def random_case(seed, hazards=3, size=4):
    """A small connected grid whose closures never share a trigger or a cell."""
    rng = random.Random(seed)
    while True:
        blocked = {c for c in itertools.product(range(size), repeat=2) if rng.random() < 0.2}
        start, goal = (0, 0), (size - 1, size - 1)
        grid = GridMap.from_obstacles(size, size, blocked - {start, goal})
        if not astar(grid, start, goal).success:
            continue
        free = [c for c in itertools.product(range(size), repeat=2) if grid.passable(c)]
        edges = [(a, b) for a in free for b in grid.neighbors4(a)]
        cells = [c for c in free if c not in (start, goal)]
        if len(cells) < hazards:
            continue
        triggers, shut = rng.sample(edges, hazards), rng.sample(cells, hazards)
        closures = tuple(
            CommitmentClosure(t, c, round(rng.uniform(0.1, 0.9), 2)) for t, c in zip(triggers, shut, strict=True)
        )
        return grid, start, goal, CommitmentHazardModel(closures)


def reachable(grid, cell, safe, shut):
    seen, todo = {cell}, [cell]
    while todo:
        here = todo.pop()
        if here in safe:
            return True
        for near in grid.neighbors4(here):
            if near not in seen and near not in shut:
                seen.add(near)
                todo.append(near)
    return False


def return_probability(grid, cell, safe, model, active):
    """Sum over every outcome of the activated closures; the robot's own cell stays usable."""
    events = [model.closures[i] for i in sorted(active) if model.closures[i].closure_cell != cell]
    total = 0.0
    for outcome in itertools.product((False, True), repeat=len(events)):
        chance = math.prod(
            e.closure_probability if shut else 1 - e.closure_probability
            for e, shut in zip(events, outcome, strict=True)
        )
        shut = {e.closure_cell for e, closed in zip(events, outcome, strict=True) if closed}
        total += chance * reachable(grid, cell, safe, shut)
    return total


def cheapest_by_enumeration(grid, start, goal, safe, model, initial=frozenset()):
    """Depth-first search over every walk that repeats no (cell, history) state."""
    memo, best = {}, [math.inf]

    def value(cell, active):
        if (cell, active) not in memo:
            memo[cell, active] = return_probability(grid, cell, safe, model, active)
        return memo[cell, active]

    reached = {}

    def visit(cell, active, cost):
        if cost >= best[0] or cost >= reached.get((cell, active), math.inf):
            return
        reached[cell, active] = cost
        if cell == goal:
            best[0] = cost
            return
        for near in grid.neighbors4(cell):
            later = active | {i for i, c in enumerate(model.closures) if c.trigger == (cell, near)}
            visit(near, later, cost + 1 + WEIGHT * (1 - value(near, later)))

    visit(start, initial, 0.0)
    return best[0]


@pytest.mark.parametrize("name", ALL)
def test_no_hazard_is_a_shortest_path_and_repeats_exactly(name):
    for seed in range(8):
        grid, start, goal, _ = random_case(seed)
        first, second = (ALL[name](grid, start, goal) for _ in range(2))
        path = route(first)
        assert first.success and path == route(second)
        assert path[0] == start and path[-1] == goal
        assert all(b in grid.neighbors4(a) for a, b in itertools.pairwise(path))
        for field in ("cost", "planning_time_ms", "nodes_expanded", "minimum_return_probability"):
            assert math.isfinite(getattr(first, field, 0.0))
        if name not in ("self_aware", "recoverability", "dstar_lite", "online"):  # these also price narrow places
            assert len(path) == len(astar(grid, start, goal).path)


@pytest.mark.parametrize("name", ALL)
def test_unreachable_blocked_and_invalid_endpoints(name):
    walled = GridMap.from_obstacles(4, 3, {(2, 0), (2, 1), (2, 2)})
    result = ALL[name](walled, (0, 0), (3, 1))
    assert not result.success and (3, 1) not in route(result)
    blocked = ALL[name](walled, (0, 0), (2, 1))
    assert not blocked.success
    for start, goal in (((-1, 0), (1, 1)), ((0, 0), (9, 9))):
        with pytest.raises(ValueError):
            ALL[name](walled, start, goal)


@pytest.mark.parametrize("name", ALL)
def test_start_equal_to_goal(name):
    result = ALL[name](GridMap(3, 3), (1, 1), (1, 1))
    assert result.success and route(result) == ((1, 1),)


@pytest.mark.parametrize("name", [n for n in HISTORY if n not in ("cut", "robust", "safe_return")])
def test_cost_equals_the_enumerated_optimum(name):
    """Optimal for c = 1 + 4(1 - R) a step, over (cell, history), with independent closures and exact R."""
    for seed in range(40):
        grid, start, goal, model = random_case(seed)
        result = HISTORY[name](grid, start, goal, safe_cells={start}, hazard_model=model)
        assert result.cost == pytest.approx(cheapest_by_enumeration(grid, start, goal, {start}, model), abs=1e-9), seed


def test_belief_planner_with_certain_arming_is_the_history_planner():
    for seed in range(15):
        grid, start, goal, model = random_case(seed)
        certain = belief_commitment_astar(
            grid,
            start,
            goal,
            safe_cells={start},
            hazard_model=model,
            arming_probabilities=(1.0,) * 3,
            config=BeliefCommitmentAStarConfig(recoverability_weight=WEIGHT),  # its own default is 8
        )
        assert certain.cost == pytest.approx(cheapest_by_enumeration(grid, start, goal, {start}, model), abs=1e-7)


def test_robust_planner_is_pessimistic():
    """It assumes the worst dependence between closures, so it never costs less than the independent optimum."""
    for seed in range(25):
        grid, start, goal, model = random_case(seed)
        robust = robust_commitment_astar(grid, start, goal, safe_cells={start}, hazard_model=model)
        assert robust.cost >= cheapest_by_enumeration(grid, start, goal, {start}, model) - 1e-9


def test_cut_planner_is_optimistic():
    """Its return estimate is an upper bound, so its cost never exceeds the exact optimum."""
    for seed in range(40):
        grid, start, goal, model = random_case(seed)
        cut = commitment_cut_astar(grid, start, goal, safe_cells={start}, hazard_model=model)
        assert cut.cost <= cheapest_by_enumeration(grid, start, goal, {start}, model) + 1e-9


def test_safe_return_keeps_its_threshold_and_is_shortest_among_such_plans():
    for seed in range(25):
        grid, start, goal, model = random_case(seed)
        for threshold in (0.0, 0.6, 0.95):
            config = SafeReturnConstraintConfig(minimum_return_probability=threshold)
            result = commitment_safe_return_astar(
                grid, start, goal, safe_cells={start}, hazard_model=model, config=config
            )
            # breadth-first search over the states that satisfy the threshold
            layer, seen, steps = {(start, frozenset())}, {(start, frozenset())}, 0
            while layer and not any(cell == goal for cell, _ in layer):
                following = set()
                for cell, active in layer:
                    for near in grid.neighbors4(cell):
                        later = active | {i for i, c in enumerate(model.closures) if c.trigger == (cell, near)}
                        state = (near, later)
                        if (
                            state not in seen
                            and return_probability(grid, near, {start}, model, later) >= threshold - 1e-12
                        ):
                            seen.add(state)
                            following.add(state)
                layer, steps = following, steps + 1
            assert result.success is bool(layer), (seed, threshold)
            if result.success:
                assert result.geometric_length == steps and result.minimum_return_probability >= threshold - 1e-12


@pytest.mark.parametrize("name", HISTORY)
def test_replanning_keeps_hazards_that_are_already_active(name):
    """A corridor home that is already at risk must still count after a new call from the middle."""
    grid = GridMap(5, 1)
    model = CommitmentHazardModel((CommitmentClosure(((0, 0), (1, 0)), (1, 0), 0.7),))
    call = HISTORY[name]
    fields = ("final_return_probability", "final_worst_case_return_probability", "final_return_upper_bound")
    options = {"safe_cells": {(0, 0)}, "hazard_model": model}
    if name == "safe_return":
        options["config"] = SafeReturnConstraintConfig(minimum_return_probability=0.1)
    fresh = call(grid, (2, 0), (4, 0), **options)
    active = call(grid, (2, 0), (4, 0), initial_activated_closures=frozenset({0}), **options)
    read = lambda r: next(getattr(r, f) for f in fields if hasattr(r, f))  # noqa: E731
    assert read(fresh) == 1.0 and read(active) == pytest.approx(0.3)
    with pytest.raises(ValueError, match="safe_cells"):
        call(grid, (2, 0), (4, 0), hazard_model=model, initial_activated_closures=frozenset({0}))
    with pytest.raises(ValueError, match="out of range"):
        call(grid, (2, 0), (4, 0), initial_activated_closures=frozenset({5}), **options)


def test_replanning_along_the_optimal_route_keeps_the_remaining_cost():
    """Bellman's principle on the augmented state: the rest of an optimal plan is optimal from where it starts."""
    for seed in range(20):
        grid, start, goal, model = random_case(seed)
        whole = commitment_aware_astar(grid, start, goal, safe_cells={start}, hazard_model=model)
        active, spent = frozenset(), 0.0
        for before, after in itertools.pairwise(whole.path):
            active |= {i for i, c in enumerate(model.closures) if c.trigger == (before, after)}
            spent += 1 + WEIGHT * (1 - return_probability(grid, after, {start}, model, active))
            rest = commitment_aware_astar(
                grid, after, goal, safe_cells={start}, hazard_model=model, initial_activated_closures=active
            )
            assert spent + rest.cost == pytest.approx(whole.cost, abs=1e-9)


def test_hazard_becomes_active_with_the_triggering_step_not_before():
    grid = GridMap(4, 1)
    model = CommitmentHazardModel((CommitmentClosure(((1, 0), (2, 0)), (1, 0), 1.0),))
    config = CommitmentAwareAStarConfig(recoverability_weight=1.0)
    result = commitment_aware_astar(grid, (0, 0), (3, 0), safe_cells={(0, 0)}, hazard_model=model, config=config)
    assert result.cost == pytest.approx(1 + 2 + 2)  # only the two steps after the trigger are charged
    assert result.activated_closure_count == 1


def test_same_cell_with_another_history_has_another_value():
    grid = GridMap(3, 2)
    model = CommitmentHazardModel((CommitmentClosure(((0, 0), (1, 0)), (0, 0), 0.5),))
    values = {
        active: commitment_aware_astar(
            grid, (2, 0), (2, 1), safe_cells={(0, 0)}, hazard_model=model, initial_activated_closures=active
        ).final_return_probability
        for active in (frozenset(), frozenset({0}))
    }
    assert values[frozenset()] == 1.0 and values[frozenset({0})] == pytest.approx(0.5)


def test_wider_intervals_and_larger_weights_never_make_a_plan_cheaper():
    for seed in range(15):
        grid, start, goal, model = random_case(seed)
        options = {"safe_cells": {start}, "hazard_model": model}
        narrow = robust_commitment_astar(grid, start, goal, **options)
        bounds = {
            c.closure_cell: ProbabilityInterval(c.closure_probability * 0.5, min(1.0, c.closure_probability * 1.5))
            for c in model.closures
        }
        wide = robust_commitment_astar(
            grid, start, goal, config=RobustCommitmentAStarConfig(marginal_intervals=bounds), **options
        )
        assert wide.cost >= narrow.cost - 1e-9
        costs = [
            commitment_aware_astar(
                grid, start, goal, config=CommitmentAwareAStarConfig(recoverability_weight=w), **options
            ).cost
            for w in (0.0, 1.0, 4.0, 16.0)
        ]
        assert costs == sorted(costs)


def test_shared_cause_keeps_the_marginals_but_changes_the_way_home():
    """Two parallel ways home with closure chance 0.5: 0.75 if independent, 0.5 if one cause shuts both."""
    grid = GridMap.from_obstacles(3, 3, {(1, 1)})
    start, goal = (0, 1), (2, 1)
    model = CommitmentHazardModel(
        (CommitmentClosure(((1, 0), (2, 0)), (1, 0), 0.5), CommitmentClosure(((2, 0), (2, 1)), (1, 2), 0.5))
    )
    found = {}
    for mode in (JointDependenceMode.INDEPENDENT, JointDependenceMode.COMMON_CAUSE):
        found[mode] = scenario_commitment_astar(
            grid,
            goal,
            goal,
            safe_cells={start},
            hazard_model=model,
            dependence=mode,
            initial_activated_closures=frozenset({0, 1}),
        ).final_return_probability
    assert list(found.values()) == pytest.approx([0.75, 0.5])


@pytest.mark.parametrize("weight", [math.nan, math.inf, -1.0])
def test_invalid_weights_are_refused(weight):
    with pytest.raises(ValueError):
        commitment_aware_astar(
            GridMap(2, 2), (0, 0), (1, 1), config=CommitmentAwareAStarConfig(recoverability_weight=weight)
        )


def test_memoryless_mode_ignores_history_cost():
    grid, start, goal, model = random_case(3)
    plain = commitment_aware_astar(
        grid, start, goal, safe_cells={start}, hazard_model=model, mode=CommitmentPlannerMode.SHORTEST
    )
    assert plain.cost == astar(grid, start, goal).cost


def test_example_in_the_planner_guide_runs():
    guide = (Path(__file__).resolve().parents[1] / "docs/PLANNERS.md").read_text(encoding="utf-8")
    example = re.search(r"```python\n(.*?)```", guide, re.S)[1]
    names: dict = {}
    exec(compile(example, "PLANNERS.md", "exec"), names)
    assert names["plan"].success and names["plan"].final_return_probability == 1.0
