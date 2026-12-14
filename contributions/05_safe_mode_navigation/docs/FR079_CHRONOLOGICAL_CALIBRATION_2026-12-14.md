# C05 — FR079 chronological emergency-exit sensitivity (2026-12-14)

Diagnostic same-site follow-up to #395. Full pinned real-recorded CARMEN mirror retrieved and its Git blob SHA-1 verified in connected JavaScript using an implementation checked against the abc test vector. Evaluation repeated in connected JavaScript; standalone Node CLI uses native crypto but has not been run here. This does not establish equivalence to the MIT original archive.

## Protocol

Chronological first 2960 scans for selection, remaining 1974 scans for evaluation. State carries through boundary. Prior full-site aggregate was already inspected, so this is not a pristine blind holdout. All-min risk dominates q10 and sector risk on these valid ranges; coverage fault retained. Immediate critical threshold .95, NORMAL activation .70 for two updates, SAFE_MODE exit .45 for three updates and cooldown two unchanged. Only emergency-to-safe-mode exit threshold (.45,.55,.65,.75,.85,.90) and consecutive recovery count (2,3,5) vary. No watchdog in this ablation. Select lexicographically by training critical misses, noncritical stop scans, stop entries, lower exit threshold, then longer recovery count. This prioritizes availability against a shared proxy, not physical risk. Baseline total 4090 STOP and 1519 critical scans reproduced.

## Executed results

| Partition | Policy | STOP scans | STOP share | Critical misses | Noncritical STOP | STOP entries | State transitions |
|---|---|---:|---:|---:|---:|---:|---:|
| train | baseline | 2409 | 81.39% | 0 | 1598 | 8 | 21 |
| train | selected | 934 | 31.55% | 0 | 123 | 54 | 123 |
| holdout | baseline | 1681 | 85.16% | 0 | 973 | 4 | 12 |
| holdout | selected | 822 | 41.64% | 0 | 114 | 51 | 110 |

Selected parameters: {"emergency_exit_risk":0.9,"emergency_exit_count":2}. Zero missed critical scans is structural because the reference is an input to the policy, not independent validation. Noncritical STOP is not a verified false positive. Increased stop entries and transitions indicate a trade-off with possible chattering. No independent collision labels, braking, robot footprint validation, or native ROS 2/Gazebo execution. Do not deploy the selected parameters to a physical robot on this evidence.

## Reproduce

```bash
node contributions/05_safe_mode_navigation/experiments/eval_fr079_chronological_calibration.mjs /path/to/fr079.clf /tmp/c05-calibration.json
```

Source: https://raw.githubusercontent.com/xiaofeng419/SLAM-2D-LIDAR-SCAN/d469252f5b33e574bd239ad2625779497ac1d4cc/DataSet/RawData/fr079.clf

Original archive: https://hdl.handle.net/1721.1/62290
