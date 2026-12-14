# Anytime certified navigation (2026-12-13)

In-memory resumable A* retains heap, distance and parent arrays, closed set, and the next pending entry across cumulative expansion limits. Existing plan delegates to startPlan().advance(). Anytime selector retains the DFS frontier, active candidate, completed query sum, current A* session and incumbent. Warm mask is re-evaluated, with all work charged; it is not trusted from a prior objective. Its exact objective is reused when the tree reaches its leaf. Tree accounting classifies every candidate once. At interruption the active leaf lower bound is completed expansions plus the maximum of the original query floor and current expansion count plus one, plus remaining query floors. The global bound is the minimum over live frontier, active leaf (except the extra warm evaluation, which remains represented by the root) and incumbent. No persisted checkpoint or restoration across process restarts. Fixed order, exact tie rule, no learned pruning. Budget counts A* expansions only; preprocessing and retained session memory excluded. No physical safety claim.

Synthetic regression: 1730 sliced A* comparisons, 360 staged selector checks. Cold and warm staged results match one-shot work/calls and exact reference winner. Recorded replay uses the previously exposed MIT and Örebro pinned logs and calibration tasks; 16 candidates, k=4/8, cumulative budgets 150k/300k/600k, cold vs revalidated prior finite-pool winner. Both use shared cap 32,768 bytes; no held-out route performance claim in this stage. No native timing/RSS, persistent checkpoint, or green CI claim.

| Site | k | Policy | Budget | Incumbent | Lower bound | Unresolved | Certified |
|---|---:|---|---:|---:|---:|---:|---|
| MIT third floor | 4 | cold | 150000 | 7605 | 3741 | 1761 | false |
| MIT third floor | 4 | cold | 300000 | 7284 | 3741 | 1544 | false |
| MIT third floor | 4 | cold | 600000 | 6764 | 3741 | 1206 | false |
| MIT third floor | 4 | warm | 150000 | 7605 | 3741 | 1756 | false |
| MIT third floor | 4 | warm | 300000 | 7284 | 3741 | 1543 | false |
| MIT third floor | 4 | warm | 600000 | 6764 | 3741 | 1205 | false |
| MIT third floor | 8 | cold | 150000 | 5171 | 3741 | 12767 | false |
| MIT third floor | 8 | cold | 300000 | 5171 | 3741 | 12382 | false |
| MIT third floor | 8 | cold | 600000 | 4852 | 3741 | 11913 | false |
| MIT third floor | 8 | warm | 150000 | 5171 | 3741 | 12759 | false |
| MIT third floor | 8 | warm | 300000 | 5171 | 3741 | 12374 | false |
| MIT third floor | 8 | warm | 600000 | 4852 | 3741 | 11904 | false |
| Orebro | 4 | cold | 150000 | 6645 | 3927 | 1677 | false |
| Orebro | 4 | cold | 300000 | 6107 | 3927 | 1221 | false |
| Orebro | 4 | cold | 600000 | 6107 | 4087 | 850 | false |
| Orebro | 4 | warm | 150000 | 6550 | 3927 | 1583 | false |
| Orebro | 4 | warm | 300000 | 6107 | 3927 | 1001 | false |
| Orebro | 4 | warm | 600000 | 6107 | 4087 | 831 | false |
| Orebro | 8 | cold | 150000 | 4861 | 3927 | 12789 | false |
| Orebro | 8 | cold | 300000 | 4861 | 3927 | 12614 | false |
| Orebro | 8 | cold | 600000 | 4861 | 3927 | 12297 | false |
| Orebro | 8 | warm | 150000 | 4861 | 3927 | 12826 | false |
| Orebro | 8 | warm | 300000 | 4861 | 3927 | 12617 | false |
| Orebro | 8 | warm | 600000 | 4861 | 3927 | 12299 | false |

Reproduce with Node: `node contributions/01_learned_astar/tests/test_anytime_certified_selector.mjs` and `node contributions/01_learned_astar/experiments/eval_recorded_anytime.mjs MIT.log orebro.log ngco.json`. Executed isolated JS with connector-retrieved pinned logs; native hash-verifying CLI supplied but not executed.

## Interpretation and compatibility

At 600,000 cumulative expansions per condition, cold and warm runs have the same incumbent objectives (6,764; 4,852; 6,107; 4,861), and identical lower bounds within each condition. All remain uncertified. Warm start improves the 150k Örebro k=4 incumbent (6,550 vs 6,645) and reduces final total unresolved candidates from 26266 to 26239; total A* sessions 4577 cold vs 4541 warm. All warm re-evaluations are charged. No general warm-start advantage demonstrated. Staged search retains state within the same process, not durable checkpoints. Existing global, optimal planner, progressive ALT and adaptive storage regression tests passed in isolated JS; 2400 additional direct comparisons of the prior and revised one-shot planner (four modes, varied caps, invalid and identical endpoints) passed. This does not substitute for native CI or physical validation.
