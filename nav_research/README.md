# nav_research

Advanced navigation research prototypes for DynNav — RL-based planners, sampling-based methods, vision-language-action (VLA) integration, and active calibration.

## Contents

| File / Dir | Description |
|------------|-------------|
| `advanced_planners.py` | RL (Q-learning) GridWorld planner and sampling-based planners (PRM, RRT) |
| `rl_rrt_planner_node.py` | ROS 2 node wrapper for RL + RRT planner |
| `calib_active/` | Active calibration utilities (adaptive uncertainty recalibration during deployment) |
| `vla/` | Vision-language-action integration experiments (VLA-conditioned navigation goals) |

## Planner overview

### RL GridWorld (`advanced_planners.py`)

- `GridWorldEnv`: 2D grid environment with configurable obstacles, start and goal
- `QLearningPlanner`: Tabular Q-learning with ε-greedy exploration
- Returns a learned policy that maps states to actions

### Sampling-based (`advanced_planners.py`)

- `PRMPlanner`: Probabilistic Roadmap Method with configurable `n_samples` and `radius`
- `RRTPlanner`: Rapidly-exploring Random Tree with `max_iter` budget

## Related

- Core canonical planner: `dynnav/planners/commitment_aware_astar.py`
- C18/C19 contributions: `contributions/18_*/` and `contributions/19_*/`

---

## Navigation

- [DynNav project root](../README.md)
