# Hazard interaction

When a robot's steps can shut doors, must the planner remember which doors it triggered? [Paper](../../paper/hazard_interaction/README.md) · [planners](../../dynnav/hazard_interaction.py) · [results](../../results/hazard_interaction/)

| Question | Final result (simulation) |
|---|---|
| Does history beat the better memoryless planner? (H1, 800 buildings) | +0.011 return probability, 95% interval [0.007, 0.016]: real, but below the 0.02 fixed as useful |
| Does pricing triggers beat the shortest path? (H2, same buildings) | +0.041 [0.032, 0.051]: supported |
| Does history help on published maps? (H3, 1,000 tasks) | No difference in any task |
| Are 10 observations per door enough for the memoryless planner to beat the shortest path? (H4) | 1.26 steps better [0.78, 1.80]: supported |

On the 96 scenarios of the earlier paper a memoryless planner is optimal in every one. That part is exploratory: it was seen before the protocol was written.

## Files

- [`protocol.yaml`](protocol.yaml): worlds, seeds, hypotheses, smallest useful effects. Committed in `b478b3bf` before the final run.
- [`protocol_gazebo.yaml`](protocol_gazebo.yaml): the same for the physics episodes.
- [`worlds.py`](worlds.py), [`study.py`](study.py): generators, runs and statistics.
- [`gazebo_run.py`](gazebo_run.py): drives the plans in Gazebo, drops the drawn doors, drives back.
- [`maps/`](maps/): five published maps reduced to coarse grids by [`make_maps.py`](make_maps.py), with [sources and licences](maps/SOURCES.json).

```bash
python research_experiments/interaction/study.py --split final --out /tmp/interaction         # about 11 minutes, 2 cores
python research_experiments/interaction/study.py --split development --scale 0.05 --out /tmp/try
PYTHONPATH=. python research_experiments/interaction/gazebo_run.py --out /tmp/interaction_gz   # Gazebo Harmonic, Python bindings
```

## Limits

Simulation only. Buildings, doorways and hazards come from our generators; only the floor plans of the five maps do not. Closures are independent and happen after the goal is reached. The triggers are known. The Gazebo robot knows its pose.

---

## Navigation

- [DynNav project root](../../README.md)
