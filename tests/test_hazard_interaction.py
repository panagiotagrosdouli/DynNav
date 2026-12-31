import itertools
import math
import random

import pytest

from dynnav.commitment_hazard import CommitmentClosure, CommitmentHazardModel
from dynnav.hazard_interaction import ReturnProblem, certified_plan, history_plan, memoryless_plan, modular_plan
from dynnav.planners.grid_map import GridMap
from dynnav.recoverability_belief import TopologyHazardBelief, exact_safe_return_probability


def world(seed, size=5, hazards=4):
    """Random small grid whose hazard cells close after the robot leaves them."""
    rng = random.Random(seed)
    while True:
        cells = [(r, c) for r in range(size) for c in range(size)]
        start, goal = (0, 0), (size - 1, size - 1)
        walls = {cell for cell in cells if cell not in (start, goal) and rng.random() < 0.25}
        grid = GridMap(size, size, frozenset(walls))
        doors = rng.sample([c for c in cells if c not in walls | {start, goal}], hazards)
        closures = [
            CommitmentClosure((door, other), door, p)
            for door, p in zip(doors, (rng.choice((0.2, 0.5, 0.8)) for _ in doors), strict=True)
            for other in grid.neighbors4(door)
        ]
        problem = ReturnProblem(grid, frozenset({start}), goal, CommitmentHazardModel(tuple(closures)))
        if modular_plan(problem, start, 0.0):
            return problem, start


def simple_paths(grid, path, goal):
    if path[-1] == goal:
        yield tuple(path)
        return
    for other in grid.neighbors4(path[-1]):
        if other not in path:
            yield from simple_paths(grid, [*path, other], goal)


@pytest.mark.parametrize("seed", range(40))
def test_planners_against_enumeration_of_every_simple_path(seed):
    problem, start = world(seed)
    for weight in (1.0, 6.0):
        best = min(problem.objective(p, weight) for p in simple_paths(problem.grid, [start], problem.goal))
        exact, cheap = history_plan(problem, start, weight), modular_plan(problem, start, weight)
        assert exact.objective == pytest.approx(best)
        assert problem.objective(exact.path, weight) == pytest.approx(best)
        assert history_plan(problem, start, weight, informed=False).objective == pytest.approx(best)
        assert cheap.lower_bound <= best + 1e-9
        assert cheap.objective - best <= cheap.certificate_gap + 1e-9
        both = memoryless_plan(problem, start, weight)
        assert best - 1e-9 <= both.objective <= cheap.objective + 1e-9
        assert both.objective - best <= both.certificate_gap + 1e-9
        assert certified_plan(problem, start, weight)[0].objective == pytest.approx(best)


@pytest.mark.parametrize("seed", range(20))
def test_return_probability_matches_the_reference_oracle(seed):
    problem, _ = world(seed)
    for size in range(5):
        for chosen in itertools.combinations(range(len(problem.cells)), size):
            belief = TopologyHazardBelief({problem.cells[i]: problem.probability[i] for i in chosen})
            expected = exact_safe_return_probability(problem.grid, problem.goal, set(problem.safe_cells), belief)
            assert problem.return_probability(frozenset(chosen)) == pytest.approx(expected)


@pytest.mark.parametrize("seed", range(20))
def test_loss_is_never_below_the_sum_of_single_losses(seed):
    problem, _ = world(seed)
    n = len(problem.cells)
    for mask in range(1 << n):
        active = frozenset(i for i in range(n) if mask >> i & 1)
        for extra in range(n):
            if extra not in active:
                joint = problem.log_loss(active | {extra})
                assert joint >= problem.log_loss(active) + problem.single[extra] - 1e-9


def parallel_doors():
    # Two return corridors. Each route can fire one door of each corridor pair.
    grid = GridMap(3, 3, frozenset({(1, 1)}))
    doors = {(0, 1): 0.5, (1, 0): 0.5}
    closures = [CommitmentClosure((d, o), d, p) for d, p in doors.items() for o in grid.neighbors4(d)]
    return ReturnProblem(grid, frozenset({(0, 0)}), (2, 2), CommitmentHazardModel(tuple(closures)))


def test_two_doors_that_are_harmless_alone_interact():
    problem = parallel_doors()
    assert problem.single == (0.0, 0.0)
    assert problem.return_probability(frozenset({0, 1})) == pytest.approx(0.75)
    assert problem.log_loss(frozenset({0, 1})) == pytest.approx(-math.log(0.75))


def test_certain_closure_and_bad_weight_are_rejected():
    grid = GridMap(1, 3, frozenset())
    model = CommitmentHazardModel((CommitmentClosure(((0, 0), (0, 1)), (0, 1), 1.0),))
    with pytest.raises(ValueError, match="below one"):
        ReturnProblem(grid, frozenset({(0, 0)}), (0, 2), model)
    with pytest.raises(ValueError, match="weight"):
        modular_plan(parallel_doors(), (0, 0), math.nan)


def test_wide_grid_uses_the_same_axes_as_the_grid_map():
    grid = GridMap(4, 1, frozenset())
    model = CommitmentHazardModel((CommitmentClosure(((1, 0), (2, 0)), (1, 0), 0.5),))
    problem = ReturnProblem(grid, frozenset({(0, 0)}), (3, 0), model)
    plan = history_plan(problem, (0, 0), 1.0)
    assert plan.length == 3 and plan.return_probability == pytest.approx(0.5)
