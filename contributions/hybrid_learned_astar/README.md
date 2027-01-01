# Hybrid Learned A* with Uncertainty-Aware Fallback

## Relationship to the registered research portfolio

This hybrid A*work is related to [C01 — Atlas](../01_learned_astar/README.md), where the actual Gazebo commissioning clip, measured neural A* mission, source and limitations are documented. This directory has no separately verified robot recording.

[Back to the repository README](../../README.md)

## Research question

This module evaluates a hybrid A* rule that uses a learned cost-to-go estimate when predictive uncertainty is below a threshold and falls back to a classical geometric heuristic otherwise.

## Maturity

**Research Prototype / Synthetic Validation.** The repository contains Python experiment code and tests for this planner family. This module is not a formal safety mechanism and has not been validated on ROS2, Gazebo, or hardware through this document.

## Decision rule

For a node `n`, the planner receives a predicted mean heuristic `h_mean(n)` and uncertainty `h_std(n)`:

- use `h_mean(n)` when `h_std(n) <= tau`;
- otherwise use the configured fallback heuristic.

The threshold `tau` controls how often the learned estimate is trusted. A threshold on predicted uncertainty does not guarantee heuristic admissibility. A* optimality requires appropriate mathematical assumptions on the heuristic, edge costs and search implementation; finite tests can detect violations but cannot prove the general guarantee.

## Reproduce the experiment

From the repository root:

```bash
PYTHONPATH=. python -m contributions.hybrid_learned_astar.experiments.run_hybrid_experiment \
  --eval-grids 100 \
  --seed 42 \
  --taus 0.5 1.0 1.5 2.0 3.0
```

## Evaluation metrics

- path-found rate;
- expanded nodes;
- path length or cost;
- fallback rate;
- predictive uncertainty;
- execution time.

## Limitations

- Learned-heuristic quality depends on training data and uncertainty calibration.
- Lower node expansion does not establish safety or generalization.
- Synthetic grid results do not establish real-time robot performance.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
