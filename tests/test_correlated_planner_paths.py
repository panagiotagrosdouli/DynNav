from __future__ import annotations

import heapq

import pytest

from dynnav.commitment_hazard import CommitmentClosure, CommitmentHazardModel
from dynnav.planners.commitment_aware_astar import (
    CommitmentAwareAStarConfig,
    CommitmentPlannerMode,
    commitment_aware_astar,
)
from dynnav.planners.commitment_safe_return_astar import (
    SafeReturnConstraintConfig,
    commitment_safe_return_astar,
)
from dynnav.planners.grid_map import GridMap
from dynnav.recoverability_joint import exact_joint_safe_return_probability


def _matched_marginal_scenario():
    grid = GridMap.from_obstacles(5, 3, obstacles={(1, 1), (2, 1), (3, 1)})
    top = (2, 0)
    bottom = (2, 2)
    closures = (
        CommitmentClosure(((1, 0), (2, 0)), top, 0.5),
        CommitmentClosure(((2, 0), (3, 0)), bottom, 0.5),
    )
    positive = CommitmentHazardModel(
        closures,
        {frozenset(): 0.5, frozenset({top, bottom}): 0.5},
    )
    negative = CommitmentHazardModel(
        closures,
        {frozenset({top}): 0.5, frozenset({bottom}): 0.5},
    )
    return grid, (0, 0), (4, 1), {(0, 0)}, positive, negative


def _reference_return_probability(grid, start, safe, model, active):
    """Independent tiny-instance oracle using direct enumeration and BFS."""

    active_cells = frozenset(model.closures[index].closure_cell for index in active)
    outcome_mass = {}
    for realized_cells, mass in model.joint_realization_probability.items():
        active_outcome = frozenset(realized_cells & active_cells)
        if start in active_outcome:
            continue
        outcome_mass[active_outcome] = outcome_mass.get(active_outcome, 0.0) + float(mass)

    normalization = sum(outcome_mass.values())
    if normalization <= 0.0:
        raise ValueError("reference current-cell conditioning event has zero mass")

    probability = 0.0
    for closed_cells, mass in outcome_mass.items():
        blocked = set(grid.obstacles) | set(closed_cells)
        frontier = [start]
        visited = {start}
        reached = False
        while frontier:
            cell = frontier.pop()
            if cell in safe:
                reached = True
                break
            x, y = cell
            for neighbor in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                nx, ny = neighbor
                if (
                    0 <= nx < grid.width
                    and 0 <= ny < grid.height
                    and neighbor not in blocked
                    and neighbor not in visited
                ):
                    visited.add(neighbor)
                    frontier.append(neighbor)
        if reached:
            probability += mass / normalization
    return probability


def _dijkstra_reference(grid, start, goal, safe, model, config):
    initial = (start, frozenset())
    best = {initial: 0.0}
    frontier = [(0.0, initial)]
    while frontier:
        cost, state = heapq.heappop(frontier)
        if cost != best[state]:
            continue
        cell, active = state
        if cell == goal:
            return cost
        for neighbor in grid.neighbors4(cell):
            next_active = active | frozenset(
                index
                for index, closure in enumerate(model.closures)
                if closure.trigger == (cell, neighbor)
            )
            return_probability = _reference_return_probability(
                grid, neighbor, safe, model, next_active
            )
            next_cost = cost + config.step_cost + config.recoverability_weight * (
                1.0 - return_probability
            )
            next_state = (neighbor, next_active)
            if next_cost < best.get(next_state, float("inf")):
                best[next_state] = next_cost
                heapq.heappush(frontier, (next_cost, next_state))
    return float("inf")


def test_equal_marginals_with_different_dependence_change_optimal_route():
    grid, start, goal, safe, positive, negative = _matched_marginal_scenario()
    config = CommitmentAwareAStarConfig(recoverability_weight=8.0)
    assert positive.joint_belief_for_active_closures(frozenset({0, 1})).marginals() == {
        (2, 0): 0.5,
        (2, 2): 0.5,
    }
    assert negative.joint_belief_for_active_closures(frozenset({0, 1})).marginals() == {
        (2, 0): 0.5,
        (2, 2): 0.5,
    }

    positive_result = commitment_aware_astar(
        grid, start, goal, safe_cells=safe, hazard_model=positive, config=config
    )
    negative_result = commitment_aware_astar(
        grid, start, goal, safe_cells=safe, hazard_model=negative, config=config
    )
    shortest_result = commitment_aware_astar(
        grid,
        start,
        goal,
        safe_cells=safe,
        hazard_model=positive,
        mode=CommitmentPlannerMode.SHORTEST,
    )

    assert positive_result.path[1][1] == 1
    assert negative_result.path[1][1] == 0
    assert shortest_result.path[1][1] == 0
    assert positive_result.cost == pytest.approx(
        _dijkstra_reference(grid, start, goal, safe, positive, config)
    )
    assert negative_result.cost == pytest.approx(
        _dijkstra_reference(grid, start, goal, safe, negative, config)
    )


def test_partial_activation_uses_the_active_joint_marginal():
    grid, _, _, safe, positive, _ = _matched_marginal_scenario()
    projected = positive.joint_belief_for_active_closures(frozenset({0}))
    assert projected.closure_cells == frozenset({(2, 0)})
    assert projected.marginals() == {(2, 0): 0.5}
    assert exact_joint_safe_return_probability(grid, (4, 1), safe, projected) == 1.0


def test_replanning_carries_persistent_correlated_activation_history():
    grid, _, goal, safe, positive, _ = _matched_marginal_scenario()
    current = (3, 0)
    without_history = commitment_aware_astar(
        grid, current, goal, safe_cells=safe, hazard_model=positive
    )
    with_history = commitment_aware_astar(
        grid,
        current,
        goal,
        safe_cells=safe,
        hazard_model=positive,
        initial_activated_closures=frozenset({0, 1}),
    )

    assert without_history.final_return_probability == pytest.approx(1.0)
    assert with_history.activated_closure_count == 2
    assert with_history.final_return_probability == pytest.approx(0.5)


def _hard_bfs_reference(grid, start, goal, safe, model, floor, initial=frozenset()):
    """Unweighted augmented graph BFS independent of production search and oracle."""
    from collections import deque

    if _reference_return_probability(grid, start, safe, model, initial) < floor:
        return None
    queue = deque([(start, initial, 0)])
    seen = {(start, initial)}
    while queue:
        cell, active, depth = queue.popleft()
        if cell == goal:
            return depth
        x, y = cell
        for neighbor in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
            if not (0 <= neighbor[0] < grid.width and 0 <= neighbor[1] < grid.height):
                continue
            if neighbor in grid.obstacles:
                continue
            next_active = active | frozenset(i for i, c in enumerate(model.closures)
                                             if c.trigger == (cell, neighbor))
            state = (neighbor, next_active)
            if state in seen or _reference_return_probability(grid, neighbor, safe, model, next_active) < floor:
                continue
            seen.add(state)
            queue.append((neighbor, next_active, depth+1))
    return None


@pytest.mark.parametrize("dependence", ["independent", "positive", "negative"])
@pytest.mark.parametrize("floor", [0.0, 0.5, 0.75, 0.9, 1.0])
def test_joint_hard_matches_independent_augmented_bfs(dependence, floor):
    grid, start, goal, safe, positive, negative = _matched_marginal_scenario()
    top, bottom = (2, 0), (2, 2)
    product = CommitmentHazardModel(positive.closures, {
        frozenset(): .25, frozenset({top}): .25,
        frozenset({bottom}): .25, frozenset({top, bottom}): .25,
    })
    model = {"independent": product, "positive": positive, "negative": negative}[dependence]
    expected = _hard_bfs_reference(grid, start, goal, safe, model, floor)
    result = commitment_safe_return_astar(grid, start, goal, safe_cells=safe,
        hazard_model=model, config=SafeReturnConstraintConfig(minimum_return_probability=floor))
    assert result.success == (expected is not None)
    if result.success:
        assert result.geometric_length == expected
        assert result.path[0] == start and result.path[-1] == goal
        active = frozenset()
        profile = [_reference_return_probability(grid, start, safe, model, active)]
        for a, b in zip(result.path, result.path[1:], strict=False):
            assert b in grid.neighbors4(a)
            active |= frozenset(i for i, c in enumerate(model.closures) if c.trigger == (a, b))
            profile.append(_reference_return_probability(grid, b, safe, model, active))
        assert min(profile) >= floor
        assert result.minimum_return_probability == pytest.approx(min(profile))
        assert result.final_return_probability == pytest.approx(profile[-1])
        assert result.activated_closure_count == len(active)
    if dependence == "independent":
        legacy = commitment_safe_return_astar(grid, start, goal, safe_cells=safe,
            hazard_model=CommitmentHazardModel(model.closures),
            config=SafeReturnConstraintConfig(minimum_return_probability=floor))
        assert legacy.success == result.success
        assert legacy.geometric_length == result.geometric_length
        assert legacy.minimum_return_probability == pytest.approx(result.minimum_return_probability)


def test_same_marginals_force_different_hard_routes():
    grid, start, goal, safe, positive, negative = _matched_marginal_scenario()
    cfg = SafeReturnConstraintConfig(minimum_return_probability=.9)
    a = commitment_safe_return_astar(grid, start, goal, safe_cells=safe, hazard_model=positive, config=cfg)
    b = commitment_safe_return_astar(grid, start, goal, safe_cells=safe, hazard_model=negative, config=cfg)
    assert a.success and b.success
    assert a.geometric_length == 7
    assert b.geometric_length == 5
    assert a.minimum_return_probability == b.minimum_return_probability == 1.


def test_hard_replan_checks_initial_history_even_at_goal():
    grid, _, goal, safe, positive, negative = _matched_marginal_scenario()
    active = frozenset({0, 1})
    cfg = SafeReturnConstraintConfig(minimum_return_probability=.9)
    rejected = commitment_safe_return_astar(grid, goal, goal, safe_cells=safe,
        hazard_model=positive, initial_activated_closures=active, config=cfg)
    accepted = commitment_safe_return_astar(grid, goal, goal, safe_cells=safe,
        hazard_model=negative, initial_activated_closures=active, config=cfg)
    assert not rejected.success and rejected.activated_closure_count == 2
    assert accepted.success and accepted.geometric_length == 0
    assert accepted.minimum_return_probability == 1.
    assert active == frozenset({0, 1})
    with pytest.raises(ValueError, match="explicit safe_cells"):
        commitment_safe_return_astar(grid, goal, goal, hazard_model=positive,
            initial_activated_closures=active)
    with pytest.raises(ValueError, match="indices"):
        commitment_safe_return_astar(grid, goal, goal, safe_cells=safe, hazard_model=positive,
            initial_activated_closures=frozenset({2}))
    with pytest.raises(ValueError, match="safe_cells cannot be empty"):
        commitment_safe_return_astar(grid, goal, goal, safe_cells=set(), hazard_model=positive)


def test_hard_replan_uses_current_cell_open_joint_conditioning():
    grid, _, goal, safe, positive, negative = _matched_marginal_scenario()
    current = (2, 0)
    active = frozenset({0, 1})
    # Current top cell open makes the common-cause bottom cell open with certainty.
    result = commitment_safe_return_astar(grid, current, current, safe_cells=safe,
        hazard_model=positive, initial_activated_closures=active)
    assert result.success and result.final_return_probability == 1.
    result = commitment_safe_return_astar(grid, current, current, safe_cells=safe,
        hazard_model=negative, initial_activated_closures=active)
    assert result.success and result.final_return_probability == 1.
    certain = CommitmentHazardModel(
        (CommitmentClosure(((1, 0), (2, 0)), current, 1.),),
        {frozenset({current}): 1.},
    )
    with pytest.raises(ValueError, match="zero probability"):
        commitment_safe_return_astar(grid, current, goal, safe_cells=safe,
            hazard_model=certain, initial_activated_closures=frozenset({0}))


@pytest.mark.parametrize("kwargs", [{"step_cost": float("nan")}, {"step_cost": float("inf")},
                                   {"heuristic_weight": float("nan")}, {"heuristic_weight": float("inf")}])
def test_hard_rejects_nonfinite_search_parameters(kwargs):
    with pytest.raises(ValueError):
        SafeReturnConstraintConfig(**kwargs).validate()
