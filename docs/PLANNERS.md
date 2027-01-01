# Planner guide

Every planner takes a grid, a start and a goal, and returns a result object. Cells are `(x, y)`, moves go to the four neighbours, and all planners run without ROS.

```python
from dynnav.commitment_hazard import CommitmentClosure, CommitmentHazardModel
from dynnav.planners.commitment_aware_astar import commitment_aware_astar
from dynnav.planners.grid_map import GridMap

grid = GridMap.from_obstacles(5, 3, {(1, 1), (2, 1), (3, 1)})
start, goal = (0, 1), (4, 1)
# Entering the upper corridor later shuts it, with a chance of 0.8.
hazards = CommitmentHazardModel((CommitmentClosure(((0, 2), (1, 2)), (2, 2), 0.8),))

plan = commitment_aware_astar(grid, start, goal, safe_cells={start}, hazard_model=hazards)
print(plan.success, plan.path, plan.final_return_probability)
```

## The model

- A **hazard** becomes active when the robot takes one particular step, and not before.
- After that, one cell is shut with the given chance. `R` is the chance that the robot can still reach a safe cell, given which hazards are active.
- The history-aware planners add `weight × (1 − R)` to the cost of each step. They search over position **and** active hazards.

`R` is a number from this model. It is not a safety guarantee for a robot.

## Which planner

| Planner | Use it when | What is exact |
|---|---|---|
| [`astar`](../dynnav/planners/astar.py) | There are no hazards | Shortest path |
| [`commitment_aware_astar`](../dynnav/planners/commitment_aware_astar.py) | Hazards are known, and there are at most 16 | Lowest cost over position and history |
| [`compressed_commitment_astar`](../dynnav/planners/compressed_commitment_astar.py) | Several steps trigger the same closure | Same cost as the one above |
| [`commitment_cut_astar`](../dynnav/planners/commitment_cut_astar.py) | You need speed | Approximate: it may overestimate `R`, never underestimate it |
| [`commitment_safe_return_astar`](../dynnav/planners/commitment_safe_return_astar.py) | `R` must stay above a limit | Shortest path that keeps the limit, or no path |
| [`robust_commitment_astar`](../dynnav/planners/robust_commitment_astar.py) | Chances are only known as ranges, or hazards may depend on each other | Lowest cost for the worst case |
| [`scenario_commitment_astar`](../dynnav/planners/scenario_commitment_astar.py) | One cause may shut several places | Lowest cost for the chosen dependence |
| [`belief_commitment_astar`](../dynnav/planners/belief_commitment_astar.py) | You are not sure that a hazard became active | Lowest expected cost of a fixed route; replan after each observation |
| [`exact_finite_horizon_belief_policy`](../dynnav/planners/exact_belief_policy.py) | You want a reference for tiny problems | Best policy within the horizon |
| [`hazard_reliability_astar`](../dynnav/planners/hazard_reliability_astar.py) | Hazards exist from the beginning | Lowest cost over position |
| [`recoverability_astar`](../dynnav/planners/recoverability_astar.py), [`self_aware_astar`](../dynnav/planners/self_aware_astar.py) | The map carries risk or uncertainty | Lowest cost over position |
| [`RecoverabilityDStarLite`](../dynnav/planners/recoverability_dstar_lite.py), [`OnlineRecoverabilityPlanner`](../dynnav/planners/online_recoverability.py) | The map changes while the robot drives | Same route as planning again |
| [`hazard_interaction`](../dynnav/hazard_interaction.py) | You want to know whether history matters at all | Proof, or a bound on the gain |

"Lowest cost" holds for the default `heuristic_weight` of 1. A larger weight is faster and gives up that property. The default weight of `R` is 4, and 8 in the belief planner.

## What every planner does

- An unreachable or blocked goal gives `success=False` and an empty path.
- A start or goal outside the map, a negative weight or a chance outside 0 to 1 raises `ValueError`.
- The same input gives the same route.
- To replan on the way, pass the hazards that are already active as `initial_activated_closures`, and name the `safe_cells`. The belief planner takes `initial_belief`.

[`tests/test_planner_contract.py`](../tests/test_planner_contract.py) checks these rules, and compares the optimal planners with a complete search on small grids.

## Compare them

```bash
python -m dynnav.experiments.planner_comparison --smoke    # a few seconds
python -m dynnav.experiments.planner_comparison            # 60 scenes, about ten minutes
```

[Kept result](../results/planner_comparison/RESULTS.md). In ROS 2, the same idea runs as a Nav2 plugin: see [Doors that shut](DOORS.md).
