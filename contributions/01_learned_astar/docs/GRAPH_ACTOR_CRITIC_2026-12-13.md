# Graph actor-critic for certified branch ordering (2026-12-13)

Synthetic exploratory study on the existing certified selector. The binary action only changes which sibling is visited first, with both feasible siblings retained. No learned pruning, heuristic admissibility changes, or alteration of exact tie rules.

Graph vertices are candidate landmarks. Six node features encode clipped landmark gap and singleton bound improvement, normalized index, selected/remaining/excluded state. The fully connected weighted graph uses a nonnegative redundancy proxy from exact singleton/pair mandatory-expansion bounds: w_ij = 1 + max(0, (B0-Bi)+(B0-Bj)-(B0-Bij))/path-floor sum. The graph encoder concatenates self features, normalized weighted neighbor mean and bias, applies a trainable shared 13-to-6 tanh message layer, pools separately across all/selected/remaining nodes, and appends three scalar branch features (bound, min mask, cardinality). Actor is the difference of shared linear scores plus a trainable inclusion bias; critic is a linear function of mean sibling embeddings plus bias. Both train the shared encoder. This is a shallow message-passing actor-critic, not a deep multilayer GNN. The critic predicts terminal reward from paired branch features (no bootstrapped TD); REINFORCE with learned value baseline and squared-error critic update, detached advantage, episode gradient clipping. Reward is identical to previous RL proxy: negative log of policy cost relative to per-map index reference. Coefficients are not wall time. No-edge ablation zeros neighbor features, keeping same parameter shapes and paired initialization/training seeds.

Training: 12 generated maps, two seeds per arm, ten epochs. Evaluation: 10 disjoint new generated map seeds, same generator, three detour-enriched calibration queries. Compare index, lower bound, greedy completion, frozen previous linear RL, no-edge actor-critic and graph actor-critic. All exact runs audited against independently exhaustive objective and mask. All policies share tie pruning. Frozen linear weights read from the previous retained report; no evaluation tuning. Budget results at 100 and 500 expansions; graph descriptors and model calls are counted separately. No end-to-end time, RAM or energy claim. Graph parameters and history retained.

| Policy | A* expansions | Calls | Tree visits | Best/tied maps |
|---|---:|---:|---:|---:|
| index | 176532 | 5824 | 8736 | 10/10 |
| lower_bound | 176532 | 5824 | 8736 | 10/10 |
| greedy_completion | 176532 | 5824 | 8736 | 10/10 |
| linear_rl | 176532 | 5824 | 8736 | 10/10 |
| noedge_ac | 176532 | 5824 | 8736 | 10/10 |
| graph_ac | 176532 | 5824 | 8736 | 10/10 |

Exhaustive work 1445843, calls 47598. 60 exact checks and 120 budget checks. Smoke study repeated twice in isolated JS; graph/ablation descriptor difference, antisymmetric sibling feature difference and parameter update tested. Native Node CI pending. No new LiDAR/physical evidence; no claim of independent environment generalization or neural superiority without measured evidence.

## Reproduction
```sh
node contributions/01_learned_astar/experiments/eval_graph_actor_critic.mjs
node contributions/01_learned_astar/tests/test_graph_actor_critic.mjs
```
