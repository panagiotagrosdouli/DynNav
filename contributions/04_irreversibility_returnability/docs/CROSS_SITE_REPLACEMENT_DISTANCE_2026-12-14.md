# C04 — Cross-site replacement-distance benchmark (2026-12-14)

Harmonized exploratory cross-site replay of three previously used processed real laser-log mirrors, with identical 25 cm grid and prior/later labels. Exact single internal vertex deletion stress model, protected endpoints, no physical closure, independent ground truth or collision probability. Ordered pairs are dependent; no pooled significance test.

## Protocol and baselines

Use the complete pinned Intel, MIT and Örebro source mirror files (see manifest in results). Connector blob metadata and ASCII byte lengths matched; standalone runner checks Git blob hashes. Original source terms, corrected-pose provenance and sensor calibration remain independently unverified; raw logs are not redistributed. Chronological half split, 25 cm grid, 8 m cap, stride 2, at least three scan observations, smoothed occupancy <=.35 free and >=.65 occupied. Retain all previously selected ordered distinct endpoint pairs. Prior graph only for planning. Compare nominal shortest distance with exact worst distance after any one internal vertex deletion, later observed-block-only and later common-free-only graphs. Distances are unit steps, not physical energy or elapsed time. The later graphs are different observation conditions, not samples of the single-deletion model. No claim of predictive accuracy.

By the [replacement-distance theorem](OREBRO_REPLACEMENT_DISTANCE_2026-12-14.md), deletions outside a nominal shortest path cannot increase distance. The new implementation indexes graph vertices once and performs array-based BFS for deletions on that path. No timing superiority claim. Executed 511 synthetic masks, 9216 ordered pairs and 25856 exhaustive deletion oracle checks in connected JS; compared against retained separator/Örebro archives for every query and checked all reverse-pair distances. No native CLI or ROS/Gazebo execution.

| Site | Scans | Nominal connected | Finite under any one internal deletion | Later observed-block connected | Later common-free connected | Mean / max finite detour |
|---|---:|---:|---:|---:|---:|---:|
| Intel Research Lab | 910 | 90/90 | 90 | 90 | 12 | 1.010 / 1.085 |
| MIT CSAIL | 406 | 90/90 | 48 | 90 | 0 | 1.052 / 1.512 |
| Örebro | 237 | 90/90 | 90 | 72 | 12 | 1.580 / 7.971 |

Finite detour statistics exclude disconnections, which are reported separately; do not compare conditional means as unconditional performance.

| Budget factor | Intel Research Lab | MIT CSAIL | Örebro |
|---:|---:|---:|---:|
| 1 | 70/90 | 6/90 | 18/90 |
| 1.25 | 90/90 | 46/90 | 66/90 |
| 1.5 | 90/90 | 46/90 | 68/90 |
| 2 | 90/90 | 48/90 | 72/90 |
| 3 | 90/90 | 48/90 | 84/90 |
| 5 | 90/90 | 48/90 | 86/90 |
| 8 | 90/90 | 48/90 | 90/90 |

Budget factors are illustrative, not tuned or calibrated. All ordered pairs share maps and reverse pairs are duplicates for symmetric distance, so 270 rows do not represent 270 independent real experiments. The benchmark is a new cross-site analysis of previously inspected sources, not a held-out test. The next gates are independently acquired official data and multi-cell/dynamic closures, footprint and C02 clearance validation, and closed-loop Nav2 trials with explicit return outcomes.

Reproduce from repository root with locally acquired pinned mirror files named intel.json, csail.json, orebro.gfs.log:

```bash
node contributions/04_irreversibility_returnability/experiments/eval_cross_site_replacement_distance.mjs /path/to/inputs /tmp/c04-cross-site.json
```

Source revision: `939e0a512f93363c41c2331c0d8254f1daac7eda`.
