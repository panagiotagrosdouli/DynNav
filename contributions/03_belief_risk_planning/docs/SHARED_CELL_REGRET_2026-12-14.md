# C03 — Exact shared-cell minimax regret for a full score box (2026-12-14)

This extension addresses the independent-candidate relaxation in [interval CVaR regret](INTERVAL_CVAR_REGRET_2026-12-14.md). It is an exact deterministic finite-library result under the declared common full score box, not arbitrary score intervals, dynamic geometry, stochastic collision CVaR or safety. Each nonempty simple path visits each cell at most once; start excluded; all cell scores are shared across candidates and independently range over [0,1]. Length is the number of grid steps. Lambda is nonnegative, beta=1-alpha>0.

## Derivation

For a path A with n_A scored cells and scores x in [0,1], spatial upper-tail CVaR has the layer-cake representation integral from 0 to 1 of min(1, count_A(x>t)/(beta*n_A)) dt. This follows by integrating the survival function of the worst beta fraction of uniform visit mass, including a fractional boundary atom.

For A and B, let c be the number of shared cells. At any t, adding A-only cells to the above-threshold set cannot decrease the difference of the two capped masses; removing B-only cells cannot decrease it. Therefore the maximum difference over subsets equals max over integer k=0,...,c of min(1,(n_A-c+k)/(beta*n_A)) - min(1,k/(beta*n_B)). The layer-cake difference is at most that maximum, and a binary assignment (A-only and k shared cells set to one, all others zero) attains it at every interior threshold. Consequently the pairwise worst-case objective gap is exactly n_A-n_B + lambda times that maximum. The worst regret of choosing A is max(0, maximum of the pairwise gaps against distinct candidates), since the maximum over a finite set and supremum over the common box commute. Compare this with the independent objective-box bound n_A-n_B+lambda. Identical scored-cell sets have zero risk-gap, even if traversed in different order. No claim is made for repeated visits or per-cell nonuniform intervals.

## Executed controls and geometry-only replay

900 ordered subset/alpha oracle comparisons, each enumerating all 81 ternary score assignments of four cells (72900 assignments in total), plus 3 additional checks, executed in connected JS. Maximum absolute oracle difference 0. Binary assignments are included in the oracle; the proof, rather than finite enumeration, extends to continuous scores.

The archive contains 6 matched sweep queries per site; for each query use the existing baseline and four parameter-sweep paths. Duplicate scored-cell sets are collapsed because their objective is identical in this model. Four illustrative lambda/alpha pairs, not tuned using later scan labels. Results compare *worst-case model regret*, not observed physical outcomes. Native Node/CI remain unverified.

| Site | lambda | alpha | Queries with >1 candidate | Strict bound tightening | Strict improvement in actual model regret | Mean independent / shared optimum |
|---|---:|---:|---:|---:|---:|---:|
| Intel Research Lab | 10 | 0 | 6/6 | 6/6 | 1/6 | 9.6667 / 3.7255 |
| Intel Research Lab | 10 | 0.5 | 6/6 | 4/6 | 1/6 | 9.6667 / 6.9067 |
| Intel Research Lab | 10 | 0.9 | 6/6 | 0/6 | 0/6 | 9.6667 / 9.6667 |
| Intel Research Lab | 40 | 0.95 | 6/6 | 0/6 | 0/6 | 39.6667 / 39.6667 |
| MIT CSAIL | 10 | 0 | 6/6 | 6/6 | 4/6 | 10.0000 / 4.0011 |
| MIT CSAIL | 10 | 0.5 | 6/6 | 5/6 | 4/6 | 10.0000 / 7.5856 |
| MIT CSAIL | 10 | 0.9 | 6/6 | 0/6 | 0/6 | 10.0000 / 10.0000 |
| MIT CSAIL | 40 | 0.95 | 6/6 | 0/6 | 0/6 | 40.0000 / 40.0000 |

Source blob: `ac1fa7bbf22df20799d87d8d59b47ced5f7aaad1`; source revision: `2f3901eb3720b834dca4bad94d695b687b7cac54`. No new raw-data replay; routes originate in the previously retained LiDAR mirror reconstruction. Full [0,1] uncertainty is a stress-test assumption and is not calibrated. Report all ties, negative outcomes and single-candidate cases. Next: independently justify narrower cell-specific intervals, evaluate coupled models against nominal and independent policies, integrate typed C02 clearance gate separately, and test closed-loop simulation.

Reproduce from repository root:

```bash
node contributions/03_belief_risk_planning/experiments/eval_shared_cell_regret.mjs contributions/03_belief_risk_planning/results/general_cvar_lidar_replay_2026-12-14.json /tmp/c03-shared-regret.json
```
