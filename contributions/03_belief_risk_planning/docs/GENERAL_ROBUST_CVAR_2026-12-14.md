# C03 — General robust spatial CVaR planner (2026-12-14)

This generalizes the previous fixed lambda=10/alpha=.90 layered walk algorithm to nonnegative lambda and alpha in [0,1). Each traversable cell has a declared interval [lo,hi] within [0,1]. For any fixed simple path P, spatial CVaR is monotone in each visit score; therefore the worst score over the full Cartesian interval box is achieved at the vector of upper endpoints. This is a deterministic robust objective, not a calibrated stochastic collision probability or proof that the intervals contain physical risks. Correlations or coupled uncertainty sets require separate models. Start is excluded from loss and a zero-step path has cost zero.

For a fixed length L, empirical CVaR equals min over eta of eta + sum(max(0,r_i-eta))/((1-alpha)L). An optimum threshold is a visit score. Enumerating possible cell scores and solving each additive shortest walk on the layered DAG gives the minimum over walks, hence a lower bound for simple paths of that length. The four-neighbor grid is bipartite, so only lengths d,d+2,...,N-1 can be relevant, where d is shortest path length and N the traversable cell count. The initial feasible shortest path gives an incumbent. Longer lengths with L+lambda*minRisk >= incumbent cannot improve it. A simple minimizing walk can update the incumbent; a cyclic walk is used only as a lower bound. If a resource cap stops the search, the lower bound of every unprocessed longer length is at least the first unprocessed L+lambda*minRisk. The reported global interval combines all these bounds and the incumbent. Certification is within numerical tolerance 1e-8, not exact rational arithmetic. A nonzero interval is explicitly retained.

## Executed software controls

Synthetic exhaustive small-grid software controls only; no raw LiDAR replay, ROS, native timing or collision evidence. All 512 binary risk assignments on a fully traversable 3x3 grid and all 128 obstacle subsets of the seven nonendpoint cells on a heterogeneous 3x3 grid, each under six parameter pairs. Fixed corner endpoints; deterministic exhaustive simple-path DFS oracle with independent threshold-form CVaR. Every returned incumbent was checked for endpoints, simplicity, adjacency and recomputed cost. A separate fractional-tail case, budget-bound case, zero-length path and three invalid-config cases also ran.

| lambda | alpha | Reachable | Unreachable | Certified | Nonzero gaps | Max interval width |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0.9 | 563 | 77 | 563 | 0 | 0.00000000 |
| 1 | 0 | 563 | 77 | 563 | 0 | 0.00000000 |
| 4 | 0.5 | 563 | 77 | 563 | 0 | 0.00000000 |
| 10 | 0.9 | 563 | 77 | 563 | 0 | 0.00000000 |
| 40 | 0.95 | 563 | 77 | 563 | 0 | 0.00000000 |
| 20 | 0 | 563 | 77 | 433 | 130 | 1.50000000 |

Total 3840 grid/parameter cases and 6 additional checks passed in the connected JavaScript execution environment. Non-simple relaxation traces and nonzero gaps are retained as counterexamples rather than converted to certified solutions. The standalone Node runner and CI are not yet verified.

```bash
node contributions/03_belief_risk_planning/experiments/test_general_robust_cvar.mjs /tmp/c03-general-controls.json
```

Next gates: run the general planner on independently reconstructed LiDAR maps, compare its lambda=10/alpha=.90 result against stored certificates, extend to held-out maps and externally justified intervals, and measure native time/memory before ROS2 integration. No change to historical C03 metrics or physical safety claims.
