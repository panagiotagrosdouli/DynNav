# C01 — Certified finite-pool combinatorial ALT (2026-12-13)

## Guarantee
For a reachable query on the static undirected unit graph, the current consistent A* counts every path vertex including the goal, so E(S,q)>=d(s,t)+1 for every fixed candidate subset S. Evaluate the first candidate fully; its exact returned costs establish these per-query floors without an oracle. Let incumbent total be U, candidate index i, incumbent index j, and threshold T=U-1 if i>j else U (integer objective, lower index wins ties). For partial completed sum P and remaining queries R, P+sum_{q in R}(d_q+1) is a valid lower bound. If it exceeds T, discard the candidate. Otherwise cap the next query at T-P-sum of subsequent floors. If the planner returns expansion_limit, it found no goal within the cap and has another valid expansion, hence the uncapped count is at least cap+1. Discard only if the resulting bound exceeds T. Induction over candidate order preserves the same minimum and deterministic tie as exhaustive evaluation. This is branch-and-bound over a finite supplied candidate pool, not over all subsets, not a new general shortest-path theorem. The cap returns explicit no-path/no-cost status; ordinary uncapped behavior unchanged. Never use a capped outcome as a valid path.

## Protocol
Reconstruct pinned MIT and Orebro raw records as in NGCO #348. Reuse its exact 32 candidates and 24 endpoint-disjoint calibration queries per site/budget. Compare gap, fusion, attention and a random order, each with full-query pruning and within-query capped pruning. Reorder queries by first candidate excess over shortest-path floor. Run every policy independently (no shared search cache); exhaustively rerun the full matrix for audit. BFS and full matrix only validate, not select. Evaluate the common winning subset on the same exposed 96 test queries; reproduce prior finalist counts. All 16 adaptive tables remain resident in this main-based experiment.

| Site | k | Policy | Calls | Expansions | Pruned | Capped | Work saving vs full |
|---|---:|---|---:|---:|---:|---:|---:|
| MIT third floor | 4 | gap_whole | 287 | 238557 | 30 | 0 | 54.97% |
| MIT third floor | 4 | gap_capped | 287 | 205808 | 30 | 30 | 61.15% |
| MIT third floor | 4 | fusion_whole | 287 | 238557 | 30 | 0 | 54.97% |
| MIT third floor | 4 | fusion_capped | 287 | 205808 | 30 | 30 | 61.15% |
| MIT third floor | 4 | attention_whole | 226 | 254084 | 28 | 0 | 52.04% |
| MIT third floor | 4 | attention_capped | 226 | 211955 | 28 | 28 | 59.99% |
| MIT third floor | 4 | random0_whole | 284 | 274863 | 27 | 0 | 48.12% |
| MIT third floor | 4 | random0_capped | 284 | 248027 | 27 | 27 | 53.18% |
| MIT third floor | 8 | gap_whole | 217 | 107258 | 30 | 0 | 57.55% |
| MIT third floor | 8 | gap_capped | 217 | 93958 | 30 | 30 | 62.81% |
| MIT third floor | 8 | fusion_whole | 212 | 95503 | 30 | 0 | 62.20% |
| MIT third floor | 8 | fusion_capped | 212 | 88402 | 30 | 30 | 65.01% |
| MIT third floor | 8 | attention_whole | 226 | 97681 | 29 | 0 | 61.34% |
| MIT third floor | 8 | attention_capped | 226 | 90856 | 29 | 29 | 64.04% |
| MIT third floor | 8 | random0_whole | 280 | 117965 | 29 | 0 | 53.31% |
| MIT third floor | 8 | random0_capped | 280 | 111779 | 29 | 29 | 55.76% |
| Orebro | 4 | gap_whole | 181 | 147816 | 30 | 0 | 61.71% |
| Orebro | 4 | gap_capped | 181 | 123967 | 30 | 30 | 67.89% |
| Orebro | 4 | fusion_whole | 168 | 144991 | 30 | 0 | 62.45% |
| Orebro | 4 | fusion_capped | 168 | 119376 | 30 | 30 | 69.08% |
| Orebro | 4 | attention_whole | 168 | 144991 | 30 | 0 | 62.45% |
| Orebro | 4 | attention_capped | 168 | 119376 | 30 | 30 | 69.08% |
| Orebro | 4 | random0_whole | 261 | 192369 | 27 | 0 | 50.18% |
| Orebro | 4 | random0_capped | 261 | 167380 | 27 | 27 | 56.65% |
| Orebro | 8 | gap_whole | 230 | 91219 | 29 | 0 | 61.15% |
| Orebro | 8 | gap_capped | 230 | 83947 | 30 | 30 | 64.24% |
| Orebro | 8 | fusion_whole | 230 | 91219 | 29 | 0 | 61.15% |
| Orebro | 8 | fusion_capped | 230 | 83947 | 30 | 30 | 64.24% |
| Orebro | 8 | attention_whole | 231 | 91624 | 29 | 0 | 60.97% |
| Orebro | 8 | attention_capped | 231 | 84470 | 29 | 29 | 64.02% |
| Orebro | 8 | random0_whole | 267 | 98846 | 26 | 0 | 57.90% |
| Orebro | 8 | random0_capped | 267 | 92669 | 28 | 28 | 60.53% |

Full audit 3072, completed policy path checks 7043, capped-prefix comparisons 467, test checks 384. Synthetic regression {"endpointCases":41472,"capChecks":61088,"selectorChecks":4000}. All policies recover identical sampled-pool calibration winners. Counts are repeated executions, not independent samples. No claim of global combinatorial optimum, physical safety, independent-site validation, learned superiority, memory reduction or end-to-end speed. No new training. Native CLI and full CI pending. Source connector IDs and lengths checked; native hashes pending.

Replay from C01 with permitted pinned logs and NGCO JSON from commit e91489d3306fd37b7691b2be7cca199022194a92:

```sh
node tests/test_certified_subset_selection.mjs
node experiments/eval_certified_combinatorial_alt.mjs /path/mit.log /path/orebro.log /path/ngco_2026-12-13.json
```
