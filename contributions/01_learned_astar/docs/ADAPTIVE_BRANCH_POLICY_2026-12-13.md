# Adaptive branch ordering and tie-aware global certificates (2026-12-13)

Synthetic exploratory study. Extends the optional selector API with branchPriority (finite scalar score; smaller explored first) and tiePruning (off by default). The callback sees frozen copies of child state and incumbent; only the visitation order changes. It never supplies pruning bounds or excludes children. Split variable remains fixed index order; sibling priority is dynamic as a function of partial subset, remaining landmarks and budget cardinality. This is supervised learning, not reinforcement learning, GNN or global best-first frontier selection.

For each branch A let m_min be the minimum numeric feasible descendant mask (included mask plus the lowest available need bits). Every descendant has mask >= m_min. If LB(A)>J(best), or LB(A)=J(best) and m_min>mask(best), the branch cannot improve the lexicographic objective (J,mask), so exclusion is safe. Strict tie comparison is conservative. Candidate counts remain disjoint. A partial budget run retains the unresolved frontier and valid bounds.

The 12-feature branch model predicts the minimum descendant objective divided by the query path-floor sum, minus one. Labels come from exhaustive training-only subset evaluations. Features include lower bounds, a feasible greedy completion bound, selected/remaining landmark gap and singleton summaries, cardinality/depth and minimum mask. Three 12-10-1 MLPs trained 100 epochs using train-only standardization, deterministic seeds. No label from evaluation maps used for fitting or policy. Compare original selector, tie-only, minimum mask, lower bound, greedy completion, and learned sibling order; all except original use the same tie pruning. This isolates the classical tie improvement from policy effects. The fixed expansion budgets exclude preprocessing and policy overhead; feature and model call counts are retained, but not elapsed time.

## Evidence
Training: 20 generated maps, 2500 branch labels. Evaluation: 12 seed-disjoint generated maps from the same generator, including all 1,820 and 12,870 subsets in the two 16-landmark cases. 72 exhaustive-winner checks and 144 budget checks passed in isolated JS; smoke replay twice matched exactly and invalid NaN priority rejected. No native CI claim.

| Policy | A* expansions | Calls | Tie-pruned candidates | Best/tied maps |
|---|---:|---:|---:|---:|
| original | 24234 | 925 | 0 | 12/12 |
| tie_only | 24234 | 925 | 15499 | 12/12 |
| min_mask | 24234 | 925 | 15499 | 12/12 |
| lower_bound | 24234 | 925 | 15499 | 12/12 |
| greedy_completion | 24234 | 925 | 15499 | 12/12 |
| learned | 81615 | 3771 | 13762 | 0/12 |

Exhaustive work 1014388 expansions, 48984 calls. No physical or LiDAR evidence; same generator, detour-enriched calibration queries and no independent real sites. Learning is not necessary for the certificate. No wall-time/RSS measurement. Native runner/CI unresolved. Full report includes weights, seeds, per-map budgets, inference counts.

## Reproduce
```sh
node contributions/01_learned_astar/experiments/eval_adaptive_branch_policy.mjs
node contributions/01_learned_astar/tests/test_adaptive_branch_policy.mjs
```
