# Learned ordering for global certified landmark optimization

## Scope and pre-specified comparison
This is a **synthetic pilot**, not a LiDAR or native-runtime benchmark. We keep the certified branch-and-bound engine unchanged. The learned score determines only the static permutation of candidate landmarks: include/exclude partitions, exact mandatory-expansion bounds, capped A* and tie handling remain unchanged. Models are not allowed to prune or predict exact distances.

For each training grid and cardinality, exhaustively evaluate all subsets. The supervised target for landmark l is (mean J over subsets excluding l - mean J over subsets including l) / mean J over all subsets. Positive target indicates a favorable marginal association, not a causal marginal gain or a guarantee. Ten features are derived from query-specific exact landmark gaps, geometry, certified singleton and leave-one-out bounds, index and cardinality ratio. Standardization is fitted only on training rows (clipped to +/-8). Train a linear regressor and three 10-8-1 tanh MLPs with batch gradient descent, 180 epochs, fixed seeds and L2 weight regularization. Ensemble averages MLP predictions. No hyperparameter search on test results.

Compare index, gap, singleton bound, greedy bound, linear and MLP orders. Greedy bound uses exact precomputed lower bounds, not exact candidate search results. The 24 training maps use eight landmarks; the 14 evaluation maps have disjoint generator seeds and 8, 10 or 16 landmarks. Three queries per map are selected by Manhattan detour from up to 50 deterministic sampled pairs; this deliberately emphasizes difficult queries and does not represent a random robot workload. Exhaustive evaluation is only the audit reference on evaluation maps and never fed into ranking. All six policies must recover the same smallest-mask exact winner; fixed budgets 100/500 expansions test the anytime guarantee. Report all conditions including negative results. Training map seeds and weights are in the result. Shared generator is not independent physical environments.

## Results (isolated JS)
Training rows: 192; held-out generated maps: 14; exact winner audits: 84; budget audits: 168.
Exhaustive work: 1163745 expansions, 49362 A* calls.
| Policy | Total expansions | A* calls | Best/tied maps |
|---|---:|---:|---:|
| index | 133650 | 5929 | 8/14 |
| gap | 332212 | 14563 | 4/14 |
| bound_singleton | 211391 | 9321 | 2/14 |
| bound_greedy | 332212 | 14563 | 4/14 |
| linear | 297634 | 13053 | 2/14 |
| mlp | 319614 | 14012 | 0/14 |

Results concern A* expansions only; preprocessing (BFS and subset-zeta) and inference have additional cost. No new measured RAM, elapsed time, real LiDAR run, GNN/attention or physical trials. Static ordering is not a full learned branch policy. The 16-landmark synthetic cases do fully enumerate all 1,820 and 12,870 candidates respectively for independent calibration audit; they do not establish scalability on actual large maps. Budget regret is conditional on a returned incumbent, so inspect incumbent counts too.

## Reproduction
```sh
node contributions/01_learned_astar/experiments/eval_learned_global_order.mjs
node contributions/01_learned_astar/tests/test_learned_global_order.mjs
```
The report was computed by executing the same study function and pinned planner/selector in an isolated JS runtime. Native Node CLI/CI are still pending. The smoke regression, including deterministic repeated execution and invalid prediction input rejection, also passed in the isolated runtime with equivalent assertion functions. Do not equate these results with green GitHub checks.
