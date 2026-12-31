# C01–C04 shared-data offline integration — executed results (2026-12-11)

## Evidence classification and reproducibility

Two exploratory paired studies ran on the same 1,316 authentic preprocessed LiDAR scans (Intel 910, MIT 406), with pinned mirror Git blob identities and retained opposite-site neural weights. 180 ordered distinct prior pose-anchor pairs, 8 methods, 1,440 routes per study; 2,880 route results total, **not** independent trials or unique recording groups. No new neural training, no native PyTorch or ROS execution. The C02-inspired occupancy calibration is not the native C02 pose-error model. All planning uses only prior geometry and permitted calibration. No source raw data redistributed. Original pose provenance, scan aperture and original-data terms not independently verified. Scripts ran as JavaScript functions in an isolated runtime; standalone Node CLI and full CI not executed.

- [Frozen chronological protocol](C01_C04_INTEGRATED_OFFLINE_PROTOCOL_2026-12-11.md)
- [Cross-site amendment](C01_C04_CROSS_SITE_CALIBRATION_AMENDMENT_2026-12-11.md) (post-hoc, after first study)
- [Chronological summary](../../evidence/c01_c04_offline_summary_2026-12-11.json) · [Intel trials](../../evidence/c01_c04_offline_intel_trials_2026-12-11.json) · [MIT trials](../../evidence/c01_c04_offline_mit_trials_2026-12-11.json)
- [Cross-site summary](../../evidence/c01_c04_transfer_summary_2026-12-11.json) · [Intel trials](../../evidence/c01_c04_transfer_intel_trials_2026-12-11.json) · [MIT trials](../../evidence/c01_c04_transfer_mit_trials_2026-12-11.json)

## 1. Chronological within-site diagnostic

50% map, 25% calibration, 25% evaluation. Intel had zero decisive test cells; MIT had 44 decisive cells, all free. No selected route in either site contained a decisively labeled test cell, and all 180 queries lacked common-free endpoints. Zero observed occupied paths is **missing evaluation coverage, not zero failure**. Brier is undefined for Intel; MIT Brier raw .040898, constant .003201, calibrated .002508 on 44 all-free cells; no evidence of discrimination. Do not repair by tuning away the missing coverage.

## 2. Cross-site transfer diagnostic

Use opposite site's frozen calibration and neural weights; second half target scans for retrospective evaluation. Same queries and candidate generation. Earlier second-half results were already inspected in C04, so this is not independent confirmatory evidence. Both sites: 90/90 prior-connected. Common-free endpoint eligibility 12/90 Intel, 0/90 MIT. Later label partition: Intel 1,921 decisive (88 occupied), 4,745 unknown; MIT 1,644 decisive (95 occupied), 8,142 unknown.

| Site | Raw Brier | Constant Brier | Transferred Brier |
|---|---:|---:|---:|
| Intel | .054129 | .043827 | .044047 |
| MIT | .068969 | .054579 | .054954 |

Transferred calibration improves raw Brier but loses to the constant baseline at both sites. On Intel the transferred spatial CVaR saturates at .059867 for all methods' mean values; binning with only two occupied prior-score bins is too coarse. No probability of collision is inferred.

| Method | Intel mean steps | Intel peak I | Intel occupied paths / any known cells | MIT mean steps | MIT peak I | MIT occupied paths / any known cells |
|---|---:|---:|---:|---:|---:|---:|
| manhattan | 47.644 | 0.219282 | 36/72 | 203.311 | 0.420908 | 56/70 |
| neural_tie | 47.644 | 0.190366 | 32/73 | 203.311 | 0.386895 | 55/71 |
| raw_cvar | 47.644 | 0.170835 | 34/74 | 203.311 | 0.371558 | 62/74 |
| cal_cvar | 47.644 | 0.208937 | 43/72 | 203.311 | 0.372013 | 59/73 |
| minimax | 54.311 | 0.131624 | 36/74 | 205.889 | 0.330816 | 56/70 |
| combined | 54.311 | 0.131624 | 38/74 | 205.889 | 0.330816 | 59/72 |
| combined_no_calibration | 54.311 | 0.131624 | 33/76 | 205.889 | 0.330816 | 58/73 |
| combined_no_neural | 54.311 | 0.131624 | 39/74 | 205.889 | 0.330816 | 56/73 |

Denominators above are counts of paths with at least one decisive cell, not complete route observations. All methods attempted 90/site; no denominator is a physical failure trial. Combined unknown cell fractions: 65.98% Intel, 72.56% MIT (mean per path). Compared with Manhattan, combined peak reduced from .219282 to .131624 and .420908 to .330816; route lengths increased 14.0% and 1.27%. Occupied-path counts worsened 36→38 and 56→59; removing calibration gives 33 and 58. Neural-only counts were 32 and 55. On MIT removing neural tie reduces occupied-path count 59→56. The combined method has substantial candidate-search workload: mean summed search expansions 6,731.86 vs 93.32 Intel, 24,207.34 vs 2,732.57 MIT, excluding minimax BFS and neural inference, with reused candidate computations counted per method. Do not interpret as wall-clock latency or complete computational cost. Differences reflect route choice and tie order, not causal physical effects. Previous C04 shortest BFS used a different tie order; do not compare its path-specific obstruction counts as identical baselines.

## 3. Mathematical scope

Admissible Manhattan primary with nonnegative additive-risk costs retains shortest/additive-optimal search; neural predictions are secondary only. C04 minimax cap is exact in prior graph, checked against BFS and path peak. The C03 CVaR selector is exact only within a finite candidate pool, not globally optimal over all simple paths. Eight methods and all route paths are retained. The C02-inspired calibrated cell scores concern later decisive occupancy labels, not localization error or joint path loss. The offline architecture is therefore partial C01/C03/C04 integration, not full native C01–C04 integration.

## 4. Decision and remaining gates

Do not promote the combined method as superior. The simpler baselines and no-calibration ablation are necessary controls. Freeze a new dataset with overlap-rich independent sessions before further tuning. Use official LILocBench bag/GT/TF sources and static calibration, then evaluate on untouched independent sessions; acquire and verify source bytes, clock synchronization, footprints and synchronized C02 pose residual feedback. Report missing observations explicitly, compare new methods with constant-score and simple baselines, do not claim calibration from unrelated recordings. Actual C02 native integration, full native C01/C03/C04 replay, exact-head CI, Gazebo and supervised physical trials remain open. Verified physical trials: 0.

## Replay

```bash
node experiments/eval_c01_c04_offline.mjs /path/to/inputs contributions/01_learned_astar/results/cross_site_neural.json /tmp/chronological.json
node experiments/eval_c01_c04_transfer.mjs /path/to/inputs contributions/01_learned_astar/results/cross_site_neural.json evidence/c01_c04_offline_summary_2026-12-11.json /tmp/transfer.json
```

The two inputs must be the pinned intel.json and csail.json files (not included). Both CLIs verify source and model Git blob hashes. Transfer also verifies the archived calibration summary hash. Standalone replay remains to be verified.
