# Shared typed-payload budget and integrated certified planner (2026-12-13)

Optional shared budget across all rescue tables. The grid builder first collects exact histograms; the allocator computes each minimum payload min(dense,sparse), or zero for a constant query. If the sum exceeds the cap, fail explicitly. Otherwise allocate equal cache slots from residual space to queries that start sparse. Each subsequent promotion checks the current aggregate live typed payload plus the prospective dense allocation against the cap. The old sparse arrays are counted during transition, then released. A denied promotion remains sparse and may be reconsidered. No demotion or eviction across queries. Since all operations are synchronous and the guard uses current live payload, the invariant holds inductively. This is a logical typed-array payload cap, not a process RAM cap; temporary Maps, BFS, planner landmark distances, JS objects and GC-retained buffers excluded. Histograms are collected before the allocation check; peak preprocessing memory is not bounded. Cache allocation is a simple equal-share heuristic, not learned.

The new createBudgetedCertifiedPlanner wrapper constructs the lossless adaptive landmark planner, shared bounds and certified global selector, then returns a plan method using the selected indices if certified, otherwise all available landmarks (explicit fallback). Exact path optimality and optimality of the calibration subset are distinct. A finite expansion budget limits selection A* expansions only; fallback planning is not capped. The certified subset minimizes the calibration expansion objective for the fixed candidate pool/cardinality, not runtime or held-out expansions. No neural model is used. Original defaults unchanged.

12 generated grids and three caps per map (minimum, minimum+512, roomy). Exact exhaustive calibration comparison, all masks compared against dense32, budgets 0/100/500, and up to five endpoint-disjoint computed routes per budget/cap checked using independent BFS, including unreachable handling. Three controlled shared-allocation streams verify zero, one and three promotions. 1246248 bound comparisons including controlled streams, 36 full winner checks, 108 budget checks, 540 route checks. All run in isolated JS; native CLI/CI, actual RSS/time, LiDAR and physical trials not verified.

| Cap | Sum final typed bytes (separate grids) | Sum peak logical bytes | A* expansions | Calls |
|---|---:|---:|---:|---:|
| minimum | 657 | 657 | 498353 | 25586 |
| moderate | 5985 | 5985 | 498353 | 25586 |
| roomy | 13647 | 14737 | 498353 | 25586 |

| Controlled cap | Peak logical bytes | Final bytes | Promotions |
|---:|---:|---:|---:|
| 27 | 27 | 27 | 0 |
| 283 | 283 | 274 | 1 |
| 795 | 777 | 768 | 3 |

## Interpretation

Across separate grid cases, minimum-cap mode retains 657 logical typed bytes; moderate 5,985; roomy 13,647 (sum of per-case peaks 14,737). All three produce identical 498,353 A* expansions and 25,586 calls. These cases are considerably more expensive than the previous synthetic cohort; cross-cohort work is not a controlled comparison. The cap saves bound payload, not A* work or measured time. Controlled three-query case: 27-byte cap admits no promotion, 283 admits one and reaches exactly 283 peak, 795 admits all three (777 peak). With 283 cap, 1,316 promotion requests are denied; this count is retry events, not distinct tables. The API returns independent copies of selected indices for planning, so caller mutation of the result metadata cannot alter subsequent route selection; regression tested. No end-to-end native runtime/RSS, hardware-trained policy, independent LiDAR or physical evidence.

## Reproduction
```sh
node contributions/01_learned_astar/experiments/eval_budgeted_certified_planner.mjs
node contributions/01_learned_astar/tests/test_budgeted_certified_planner.mjs
```
