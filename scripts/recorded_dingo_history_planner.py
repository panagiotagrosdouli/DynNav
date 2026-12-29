"""History-conditioned planner integration on causal Dingo map snapshots.

The map is reconstructed from recorded observations. Every future closure
in this experiment is a synthetic intervention, not an observed Dingo hazard.
"""
from __future__ import annotations

import argparse
import heapq
import json
from collections import deque
from pathlib import Path

from dynnav.commitment_hazard import CommitmentClosure, CommitmentHazardModel
from dynnav.planners.astar import astar
from dynnav.planners.commitment_aware_astar import (
    CommitmentAwareAStarConfig,
    commitment_aware_astar,
)
from dynnav.planners.commitment_safe_return_astar import (
    SafeReturnConstraintConfig,
    commitment_safe_return_astar,
)
from dynnav.planners.grid_map import GridCell, GridMap
from dynnav.recorded_dingo_adapter import load_dingo_recorded_dataset
from scripts.recorded_dingo_mapping_planner import (
    conservative_grid,
    read_direct_dynamic_tf,
    run_mapping,
)

PROBABILITY = 0.5
RETURN_FLOOR = 0.9
WEIGHT = 4.0


def reachable(grid: GridMap, safe: GridCell, removed: GridCell | None = None) -> set[GridCell]:
    """Independent four-connected flood fill, with at most one removed vertex."""
    if safe == removed or not grid.in_bounds(safe) or safe in grid.obstacles:
        return set()
    queue = deque([safe])
    seen = {safe}
    while queue:
        x, y = queue.popleft()
        for cell in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
            if (grid.in_bounds(cell) and cell not in grid.obstacles
                    and cell != removed and cell not in seen):
                seen.add(cell)
                queue.append(cell)
    return seen


def reference(grid: GridMap, start: GridCell, goal: GridCell,
              closure: CommitmentClosure, *, hard: bool) -> float | None:
    """Independent Dijkstra on (cell, activated), using two flood fills.

    A single Bernoulli event has exactly two realizations. No production
    recoverability or planner functions are used in this reference.
    """
    opened = reachable(grid, start)
    closed = reachable(grid, start, closure.closure_cell)

    def probability(cell, active):
        if cell not in opened:
            return 0.
        if not active or cell == closure.closure_cell or cell in closed:
            return 1.
        return 1. - closure.closure_probability

    initial = (start, False)
    best = {initial: 0.}
    queue = [(0., initial)]
    while queue:
        cost, state = heapq.heappop(queue)
        if cost != best[state]:
            continue
        cell, active = state
        if cell == goal:
            return cost
        x, y = cell
        for neighbor in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
            if neighbor not in opened:
                continue
            next_active = active or (cell, neighbor) == closure.trigger
            p = probability(neighbor, next_active)
            if hard and p < RETURN_FLOOR:
                continue
            candidate = cost + 1. + (0. if hard else WEIGHT * (1.-p))
            target = (neighbor, next_active)
            if candidate < best.get(target, float("inf")):
                best[target] = candidate
                heapq.heappush(queue, (candidate, target))
    return None


def independent_profile(grid: GridMap, path, safe: GridCell,
                        closure: CommitmentClosure | None) -> list[float]:
    opened = reachable(grid, safe)
    closed = reachable(grid, safe, closure.closure_cell) if closure else opened
    active = False
    result = []
    for index, cell in enumerate(path):
        if cell not in opened:
            raise AssertionError("Path leaves traversable safe component")
        if index:
            previous = path[index-1]
            if abs(previous[0]-cell[0]) + abs(previous[1]-cell[1]) != 1:
                raise AssertionError("Nonadjacent path")
            active = active or (closure is not None and (previous, cell) == closure.trigger)
        p = 1.
        if closure and active and cell != closure.closure_cell and cell not in closed:
            p = 1. - closure.closure_probability
        result.append(p)
    return result


def compare_snapshot(grid: GridMap, start: GridCell, goal: GridCell) -> dict:
    """Use a fixed midpoint-edge intervention; never search for favorable cuts."""
    baseline = astar(grid, start, goal)
    if not baseline.success or len(baseline.path) < 3:
        return {"status": "ineligible_baseline", "baseline_success": baseline.success,
                "baseline_steps": len(baseline.path)-1 if baseline.success else None}
    # Restrict to the start's connected free component and crop its bounding
    # rectangle. This preserves every possible route, including detours.
    component = reachable(grid, start)
    x0 = min(c[0] for c in component)
    y0 = min(c[1] for c in component)
    width = max(c[0] for c in component)-x0+1
    height = max(c[1] for c in component)-y0+1

    def local(c):
        return c[0]-x0, c[1]-y0

    def world(c):
        return c[0]+x0, c[1]+y0

    cropped = GridMap.from_obstacles(width, height, (
        (x, y) for y in range(height) for x in range(width)
        if (x+x0, y+y0) not in component
    ))
    s, g = local(start), local(goal)
    path = tuple(local(c) for c in baseline.path)
    midpoint = len(path)//2
    closure = CommitmentClosure((path[midpoint], path[midpoint+1]), path[midpoint], PROBABILITY)
    model = CommitmentHazardModel((closure,))
    anchor = {s}
    cfg = CommitmentAwareAStarConfig(recoverability_weight=WEIGHT)
    control = commitment_aware_astar(cropped, s, g, safe_cells=anchor, config=cfg)
    if (not control.success or control.geometric_length != len(path)-1
            or control.minimum_return_probability != 1.):
        raise AssertionError("Zero-hazard control disagrees with A*")
    soft = commitment_aware_astar(cropped, s, g, safe_cells=anchor, hazard_model=model, config=cfg)
    hard = commitment_safe_return_astar(
        cropped, s, g, safe_cells=anchor, hazard_model=model,
        config=SafeReturnConstraintConfig(minimum_return_probability=RETURN_FLOOR))
    baseline_profile = independent_profile(cropped, path, s, closure)
    reference_soft = reference(cropped, s, g, closure, hard=False)
    reference_hard = reference(cropped, s, g, closure, hard=True)
    if soft.success != (reference_soft is not None) or hard.success != (reference_hard is not None):
        raise AssertionError("Reference feasibility mismatch")

    def checked(result, hard_constraint):
        if not result.success:
            return {"success": False, "nodes_expanded": result.nodes_expanded}
        profile = independent_profile(cropped, result.path, s, closure)
        if result.path[0] != s or result.path[-1] != g:
            raise AssertionError("Wrong endpoints")
        if (min(profile) != result.minimum_return_probability
                or profile[-1] != result.final_return_probability):
            raise AssertionError("Independent probability profile mismatch")
        if hard_constraint:
            if min(profile) < RETURN_FLOOR or result.geometric_length != reference_hard:
                raise AssertionError("Hard constraint or shortest feasible path mismatch")
        else:
            cost = len(result.path)-1 + WEIGHT*sum(1.-p for p in profile[1:])
            if abs(cost-result.cost) > 1e-9 or abs(cost-reference_soft) > 1e-9:
                raise AssertionError("Soft optimum mismatch")
        return {"success": True, "steps": result.geometric_length,
                "minimum_modeled_return": min(profile), "final_modeled_return": profile[-1],
                "activated_closures": result.activated_closure_count,
                "nodes_expanded": result.nodes_expanded,
                "path": [world(c) for c in result.path], "profile": profile}

    return {
        "status": "compared", "crop_origin_cell": [x0, y0], "crop_shape": [height, width],
        "connected_free_cells": len(component),
        "safe_anchor_cell": start, "goal_cell": goal,
        "synthetic_trigger": [world(c) for c in closure.trigger],
        "synthetic_closure_cell": world(closure.closure_cell),
        "synthetic_closure_probability": PROBABILITY,
        "baseline_steps": len(path)-1, "baseline_minimum_modeled_return": min(baseline_profile),
        "baseline_profile": baseline_profile,
        "zero_hazard_control_steps": control.geometric_length,
        "soft": checked(soft, False), "hard": checked(hard, True),
        "independent_reference_soft_cost": reference_soft,
        "independent_reference_hard_steps": reference_hard,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bag", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    dataset = load_dingo_recorded_dataset(args.bag)
    comparisons = []

    def observe(belief, row):
        if row["status"] != "planned":
            comparisons.append({"status": "mapping_query_ineligible", "mapping_status": row["status"],
                                "current_scan_index": row["current_scan_index"]})
            return
        comparisons.append({"current_scan_index": row["current_scan_index"],
                            "past_scan_index": row["past_scan_index"],
                            **compare_snapshot(conservative_grid(belief), tuple(row["start"]), tuple(row["goal"]))})

    mapping = run_mapping(dataset, read_direct_dynamic_tf(args.bag),
                          tf_bag_tolerance_ms=200., query_observer=observe)
    if mapping["status"] != "mapping_executed" or not comparisons:
        raise RuntimeError("No map queries; no fabricated result")
    report = {
        "evidence_class": "recorded_map_synthetic_future_closure_mechanism_experiment",
        "source_sha256": dataset.provenance.sha256,
        "mapping_protocol": "previous_post_outcome_200ms_tf_bag_window",
        "mapping_scan_counts": mapping["scan_counts"],
        "physical_robot_trials": 0, "observed_action_triggered_hazards": 0,
        "hazard_probability_calibrated": False, "ground_truth_map_validated": False,
        "point_robot_only": True, "closed_loop_execution": False,
        "selection_rule": "all prior mapping queries; midpoint departure of baseline A* path",
        "safe_anchor_definition": "query start, not a certified physical safe location",
        "hard_return_floor": RETURN_FLOOR, "soft_weight": WEIGHT,
        "queries": comparisons,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
    print(json.dumps(report, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
