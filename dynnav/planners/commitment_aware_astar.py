"""Augmented-state A* for history-conditioned future closure hazards."""

from __future__ import annotations

import heapq
import math
import time
from dataclasses import dataclass
from enum import Enum

from dynnav.commitment_hazard import CommitmentHazardModel
from dynnav.planners.grid_map import GridCell, GridMap, manhattan
from dynnav.recoverability_belief import TopologyHazardBelief, exact_safe_return_probability
from dynnav.recoverability_joint import JointTopologyHazardBelief, exact_joint_safe_return_probability

AugmentedState = tuple[GridCell, frozenset[int]]


class CommitmentPlannerMode(str, Enum):
    SHORTEST = "shortest"
    HISTORY_AWARE = "history_aware"


@dataclass(frozen=True)
class CommitmentAwareAStarConfig:
    step_cost: float = 1.0
    recoverability_weight: float = 4.0
    heuristic_weight: float = 1.0
    max_hazard_cells: int = 16

    def validate(self) -> None:
        """Raise ``ValueError`` when a value is invalid."""
        if not math.isfinite(self.step_cost) or self.step_cost <= 0.0:
            raise ValueError("step_cost must be positive")
        if not math.isfinite(self.recoverability_weight) or self.recoverability_weight < 0.0:
            raise ValueError("recoverability_weight must be non-negative")
        if not math.isfinite(self.heuristic_weight) or self.heuristic_weight < 0.0:
            raise ValueError("heuristic_weight must be non-negative")
        if type(self.max_hazard_cells) is not int or self.max_hazard_cells < 0:
            raise ValueError("max_hazard_cells must be a non-negative integer")


@dataclass(frozen=True)
class CommitmentAwareAStarResult:
    path: tuple[GridCell, ...]
    success: bool
    cost: float
    geometric_length: int
    nodes_expanded: int
    planning_time_ms: float
    final_return_probability: float
    minimum_return_probability: float
    cumulative_return_fragility: float
    activated_closure_count: int
    mode: CommitmentPlannerMode


def _activated_after_transition(
    model: CommitmentHazardModel,
    current: GridCell,
    neighbor: GridCell,
    active: frozenset[int],
) -> frozenset[int]:
    additions = {
        index
        for index, closure in enumerate(model.closures)
        if closure.trigger == (current, neighbor)
    }
    return active | frozenset(additions)


def _hazard_from_active(
    model: CommitmentHazardModel,
    active: frozenset[int],
    current: GridCell,
) -> TopologyHazardBelief | JointTopologyHazardBelief:
    if model.joint_realization_probability is not None:
        return model.joint_belief_for_active_closures(active)

    probabilities: dict[GridCell, float] = {}
    for index in active:
        closure = model.closures[index]
        if closure.closure_cell == current:
            continue
        existing = probabilities.get(closure.closure_cell)
        if existing is not None and existing != closure.closure_probability:
            raise ValueError(
                "active commitment hazards assign conflicting probabilities "
                f"to {closure.closure_cell}"
            )
        probabilities[closure.closure_cell] = closure.closure_probability
    return TopologyHazardBelief(probabilities)


def _return_probability(
    grid: GridMap,
    cell: GridCell,
    safe_cells: set[GridCell],
    model: CommitmentHazardModel,
    active: frozenset[int],
    max_hazard_cells: int,
) -> float:
    hazard = _hazard_from_active(model, active, cell)
    if isinstance(hazard, JointTopologyHazardBelief):
        return exact_joint_safe_return_probability(
            grid,
            cell,
            safe_cells,
            hazard,
            max_hazard_cells=max_hazard_cells,
        )
    return exact_safe_return_probability(
        grid,
        cell,
        safe_cells,
        hazard,
        max_hazard_cells=max_hazard_cells,
    )


def _reconstruct_states(
    parents: dict[AugmentedState, AugmentedState],
    state: AugmentedState,
) -> tuple[AugmentedState, ...]:
    states = [state]
    while state in parents:
        state = parents[state]
        states.append(state)
    states.reverse()
    return tuple(states)


def _validate_initial_active(
    model: CommitmentHazardModel,
    active: frozenset[int],
) -> None:
    invalid = [index for index in active if type(index) is not int or not 0 <= index < len(model.closures)]
    if invalid:
        raise ValueError(f"initial activated hazard indices are out of range: {invalid}")


def commitment_aware_astar(
    grid: GridMap,
    start: GridCell,
    goal: GridCell,
    *,
    safe_cells: set[GridCell] | None = None,
    hazard_model: CommitmentHazardModel | None = None,
    mode: CommitmentPlannerMode = CommitmentPlannerMode.HISTORY_AWARE,
    config: CommitmentAwareAStarConfig | None = None,
    initial_activated_closures: frozenset[int] | None = None,
) -> CommitmentAwareAStarResult:
    """Plan over position plus activated closure history.

    ``initial_activated_closures`` carries action-triggered hazards that were
    activated before this planning invocation. This is required for online
    replanning: resetting the augmented state to an empty hazard set would erase
    recoverability-relevant execution history.

    ``planning_time_ms`` measures search latency through popping the goal state.
    Diagnostic return-probability profiling used only to populate result metrics
    is intentionally excluded. For history-aware search, all online exact-oracle
    calls that affect route selection remain included in planning latency.
    """

    grid.validate()
    cfg = config or CommitmentAwareAStarConfig()
    cfg.validate()
    mode = CommitmentPlannerMode(mode)
    if initial_activated_closures and safe_cells is None:
        raise ValueError("Replanning with activated history requires explicit safe_cells")
    safe = set(safe_cells) if safe_cells is not None else {start}
    # An explicit empty safe set is meaningful only with a hazard model: it
    # represents a planner with no trusted recovery origin. Preserve that
    # state instead of silently substituting the start cell.
    if not safe and hazard_model is None:
        raise ValueError("safe_cells cannot be empty without a hazard model")
    model = hazard_model or CommitmentHazardModel(())
    model.validate(grid)
    initial_active = frozenset(initial_activated_closures or ())
    _validate_initial_active(model, initial_active)
    if not grid.in_bounds(start) or not grid.in_bounds(goal):
        raise ValueError("start and goal must be inside the grid")
    if not grid.passable(start) or not grid.passable(goal):
        return CommitmentAwareAStarResult(
            (), False, float("inf"), 0, 0, 0.0, 0.0, 0.0, float("inf"), 0, mode
        )

    t0 = time.perf_counter()
    initial: AugmentedState = (start, initial_active)
    frontier: list[tuple[float, int, float, AugmentedState]] = [(0.0, 0, 0.0, initial)]
    costs: dict[AugmentedState, float] = {initial: 0.0}
    parents: dict[AugmentedState, AugmentedState] = {}
    return_cache: dict[AugmentedState, float] = {}

    def return_probability(cell: GridCell, active: frozenset[int]) -> float:
        state = (cell, active)
        if state not in return_cache:
            return_cache[state] = _return_probability(
                grid,
                cell,
                safe,
                model,
                active,
                cfg.max_hazard_cells,
            )
        return return_cache[state]

    counter = 0
    nodes_expanded = 0

    while frontier:
        _, _, queued_cost, state = heapq.heappop(frontier)
        if queued_cost != costs[state]:
            continue
        cell, active = state
        nodes_expanded += 1
        if cell == goal:
            planning_time_ms = (time.perf_counter() - t0) * 1000.0
            states = _reconstruct_states(parents, state)
            path = tuple(item[0] for item in states)
            return_probabilities = [
                return_probability(item_cell, item_active)
                for item_cell, item_active in states
            ]
            return CommitmentAwareAStarResult(
                path=path,
                success=True,
                cost=costs[state],
                geometric_length=max(0, len(path) - 1),
                nodes_expanded=nodes_expanded,
                planning_time_ms=planning_time_ms,
                final_return_probability=return_probabilities[-1],
                minimum_return_probability=min(return_probabilities),
                cumulative_return_fragility=sum(
                    1.0 - probability for probability in return_probabilities[1:]
                ),
                activated_closure_count=len(states[-1][1]),
                mode=mode,
            )

        for neighbor in grid.neighbors4(cell):
            next_active = _activated_after_transition(model, cell, neighbor, active)
            next_state: AugmentedState = (neighbor, next_active)
            transition = cfg.step_cost
            if mode is CommitmentPlannerMode.HISTORY_AWARE:
                probability = return_probability(neighbor, next_active)
                transition += cfg.recoverability_weight * (1.0 - probability)
            new_cost = costs[state] + transition
            if not math.isfinite(new_cost):
                raise ValueError("nonfinite path cost")
            if new_cost < costs.get(next_state, float("inf")):
                costs[next_state] = new_cost
                parents[next_state] = state
                counter += 1
                priority = new_cost + cfg.heuristic_weight * cfg.step_cost * manhattan(
                    neighbor, goal
                )
                if not math.isfinite(priority):
                    raise ValueError("nonfinite search priority")
                heapq.heappush(frontier, (priority, counter, new_cost, next_state))

    return CommitmentAwareAStarResult(
        (),
        False,
        float("inf"),
        0,
        nodes_expanded,
        (time.perf_counter() - t0) * 1000.0,
        0.0,
        0.0,
        float("inf"),
        len(initial_active),
        mode,
    )
