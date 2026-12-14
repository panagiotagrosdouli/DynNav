# Cardinality-aware certified search and strong branching (2026-12-13)

Synthetic exact-algorithm pilot, not a learned model or new LiDAR experiment. For a query q, let F_q(S) be the existing clipped mandatory expansion lower bound max(C_q+1, strict-f count). The strict-f count equals N_q minus weighted rescue-set coverage by S. Consequently the nonnegative improvement F_q(M)-F_q(M union T) is a monotone submodular set function of T disjoint from M: it is residual weighted coverage truncated at the nonnegative headroom F_q(M)-(C_q+1). For a partial branch (M,R,r), define marginal d_iq=F_q(M)-F_q(M union {i}). Submodularity bounds the improvement of any r-element T subset R by the sum of its singleton marginals, and thus by the r largest such marginals. Define U_q=F_q(M union R). Then the sum over queries of max(U_q,F_q(M)-top_r(d_iq)) is a valid bound for every descendant. Also sum_q F_q(M)-top_r(sum_q d_iq) is valid because the same T must be used for all queries. Take the maximum of these two and the old union bound. All arithmetic is integer. The bound is applied only internally; at leaves the original per-query floor is unchanged. The proof assumes the existing grid rescue-count bound, not an arbitrary monotone callback.

Strong branching tries every available split variable, evaluates both children, and maximizes the smaller child bound then the larger, ties in supplied static order. Only selected partition enters the stack; all trial child creation and bound lookups counted. Optional lower-bound-first sibling ordering tested separately. Both options are off by default. Fixed cardinality-aware traversal can reduce visited tree nodes but cannot reduce A* calls/work versus fixed union traversal: any pruned subtree would have had each leaf excluded by its original leaf floors or tie rule before search. This invariant is checked. Strong branching may change incumbent discovery order and search work. No inference overhead or learning. Additional bound lookups and generated nodes must be considered.

12 generated maps, walls/random/rooms, disjoint new seeds, 3 detour-enriched calibration queries. Independent exhaustive candidate evaluation validates objectives and lexicographic masks; random feasible internal states checked against every descendant's summed leaf bound and actual objective. Includes full 16-landmark spaces k=4 and k=8. Budgets 0/100/500 cap A* expansions only; bound computation is not budgeted.

| Policy | A* expansions | Calls | Tree visits | Generated nodes | Bound lookups |
|---|---:|---:|---:|---:|---:|
| union_fixed | 19644 | 1213 | 2952 | 2952 | 8856 |
| cardinality_fixed | 19644 | 1213 | 2952 | 2952 | 42234 |
| union_strong | 19849 | 1223 | 3008 | 16192 | 48576 |
| cardinality_strong | 19849 | 1223 | 2860 | 15396 | 266001 |
| cardinality_strong_low | 19644 | 1213 | 2860 | 15396 | 266001 |

Exhaustive work 892931, calls 48168. 562 independent random internal-branch checks, 1 strict increases; 60 full winner checks and 180 budget checks. No elapsed time, memory, or LiDAR/physical evidence; bound counters are operation proxies, not runtime. Isolated JS deterministic smoke and analytic disjoint-rescue test passed; native CLI and GitHub CI not verified.

## Interpretation

Only 1/562 sampled branches exhibits a strict cardinality-bound improvement. Fixed ordering raises no encountered branch bound and produces the same 19,644 expansions and 2,952 tree visits while increasing bound lookups from 8,856 to 42,234. Strong cardinality branching with low-bound-first sibling order reduces visits to 2,860 (3.12%) but does not reduce expansions; it generates 15,396 trial nodes and performs 266,001 bound lookups (30.04x baseline). Strong branching without low-first ordering increases expansions to 19,849. These results do not demonstrate a total performance improvement. Keep both options experimental/off by default. The cardinalityBound option requires the submodular improvement property proved for the existing rescue-count lower bound; monotonicity alone is insufficient for arbitrary external callbacks. No claim of novel prior-art status or real-map benefit is made.

## Reproduce
```sh
node contributions/01_learned_astar/experiments/eval_cardinality_bound.mjs
node contributions/01_learned_astar/tests/test_cardinality_bound.mjs
```
