# C01 — Actual SLAM map training and spatial holdout, 2026-12-10

Executed using original bytes of the [IntelX ECSS corridor map](https://github.com/IRVLUTD/IntelX/blob/a4ea8146328702782362e486c7f528e9c25fd8d7/data/maps/real/ecss_corridor.pgm), described by [upstream documentation](https://irvlutd.github.io/IntelX/docs/data/) as a real SLAM run. Dosi, Kadosh and Xiang, IRVL/UT Dallas. Repository MIT license; no raw source map redistributed. Git blob 805a9ccd53cb18b564509ee41b0320d8b87f9b65, 8734652 bytes. The connector provided the blob identity and bytes; the reproducibility CLI independently verifies the Git blob digest.

Conservative 5x5 pooling (only all-254 pixels free; unknown and occupied blocked), left/right spatial split with four coarse-cell guard columns. Fit a new five-coefficient linear residual-distance estimator with 1,536 BFS-generated training labels, 500 full-batch gradient steps. All 36 test queries are in the other spatial region, from 12 separately selected goals. The model is a new lightweight baseline, not the existing trained neural C01 model. Both A* methods use Manhattan as primary admissible priority; the learned residual affects tie-breaking only. The exact BFS oracle checks every reported cost. Generated queries are planning tasks on real geometry, not executed robot trajectories.

## Executed result

- Exact optimal costs: 36/36 for both methods.
- Mean expanded states: Manhattan 2163.861, learned tie-break 2213.833.
- Distance MAE in coarse cells: Manhattan 28.556, learned 25.917.
- See machine-readable report with all trials and coefficients: `results/authentic_intelx_spatial_holdout.json`.

## Reproduction

Download the pinned upstream map (8.73 MB); execute Node.js (no dependencies):

```bash
node contributions/01_learned_astar/experiments/eval_authentic_intelx.mjs ecss_corridor.pgm report.json
```

The computation actually ran in an isolated JavaScript runtime using the retrieved map bytes; the Node CLI wraps the identical experiment function. The CLI itself and full repository CI were not executed here. This is a within-map spatial holdout, not independent site generalization, trained neural-model superiority, safe robot footprint, or physical control. Physical trials: 0. Preserve negative results and all existing C01 evidence.
