from __future__ import annotations

import heapq

import pytest

from dynnav.commitment_hazard import CommitmentClosure, CommitmentHazardModel
from dynnav.planners.commitment_aware_astar import (
    CommitmentAwareAStarConfig,
    CommitmentPlannerMode,
    commitment_aware_astar,
)
from dynnav.planners.grid_map import GridCell, GridMap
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
            probability = exact_joint_safe_return_probability(
                grid,
                neighbor,
                safe,
                model.joint_belief_for_active_closures(next_active),
                max_hazard_cells=config.max_hazard_cells,
            )
            next_cost = cost + config.step_cost + config.recoverability_weight * (
                1.0 - probability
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
