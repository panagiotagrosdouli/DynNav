# Official Neural A* comparator: source audit and replay boundary

Reviewed Yonetani et al., ICML 2021 ([paper](https://proceedings.mlr.press/v139/yonetani21a.html)) and official minimal branch at [473edbbd7d20df3e2440b55989f87e720be2d06e](https://github.com/omron-sinicx/neural-astar/tree/473edbbd7d20df3e2440b55989f87e720be2d06e). Source reviewed, not executed. The authors direct exact paper replication to the icml2021 branch, while minimal is a working example.

| Attribute | C01 | Upstream minimal Neural A* |
|---|---|---|
| Movement graph | 4-neighbor unit-cost | 8-neighbor, diagonals included |
| Learning role | Secondary tie rank only | Predicted cost map affects primary search |
| Heuristic | Manhattan/ALT | Chebyshev + small Euclidean term |
| Output | Ordered path, cost, status | Path and expansion masks |
| Optimality | Fixed graph, consistent primary, finite deterministic tie rank | Evaluate true step-cost optimality independently; not same guarantee |
| Model | Frozen 12-12-1 pairwise MLP | CNN encoder, official maze checkpoint |

Sources: [differentiable planner](https://github.com/omron-sinicx/neural-astar/blob/473edbbd7d20df3e2440b55989f87e720be2d06e/src/neural_astar/planner/differentiable_astar.py), [planner wrapper](https://github.com/omron-sinicx/neural-astar/blob/473edbbd7d20df3e2440b55989f87e720be2d06e/src/neural_astar/planner/astar.py), [priority queue implementation](https://github.com/omron-sinicx/neural-astar/blob/473edbbd7d20df3e2440b55989f87e720be2d06e/src/neural_astar/planner/pq_astar.py), [official notebook](https://github.com/omron-sinicx/neural-astar/blob/473edbbd7d20df3e2440b55989f87e720be2d06e/notebooks/example.ipynb).

## Reproduction gate

First reproduce the upstream notebook with the pinned code, exact original maze dataset and checkpoint. Record SHA-256, versions, device, deterministic seed and dataset splits. The example uses a 32x32 8-neighbor maze dataset with 800/100/100 maps. For a matched C01 comparison either extend C01 to the same eight-neighbor graph and reprove consistency, or explicitly adapt upstream neighborhood, heuristic and training to the four-neighbor graph. In either case use identical start/goal pairs, map semantics, step objective, training budget and independent oracle. Distinguish mask size from an ordered path certificate; count failures, invalid paths and suboptimality separately. Never silently compare raw expansion totals across different movement graphs.

No checkpoint or dataset binary downloaded or executed here. Source inspection is not baseline reproduction. DNS blocks local clone; the connector can inspect text, not transfer the required binary checkpoint into the native runtime. No claimed numerical comparison to official Neural A*.
