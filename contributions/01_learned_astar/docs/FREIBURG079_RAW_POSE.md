# Freiburg 079 raw-pose sensitivity pilot

Source: [Robotics 2D-Laser Datasets](https://www.ipb.uni-bonn.de/datasets/) credits Cyrill Stachniss. [Pinned raw CARMEN mirror](https://github.com/xiaofeng419/SLAM-2D-LIDAR-SCAN/blob/d469252f5b33e574bd239ad2625779497ac1d4cc/DataSet/RawData/fr079.clf), Git blob 623a2c6ded99c1fb4c0b1ef7697547bec08cf32d, 10,293,242 bytes. Source log header defines FLASER range and pose fields; front laser resolution 0.5 degrees. We use raw first pose triplets, every fifth scan, the existing shared reconstruction with its nominal 180-degree FOV approximation and every second beam. This is a new recorded site but **uncalibrated raw-pose sensitivity**, not a corrected-map confirmation. Source-data rights and drift not independently audited; raw log not redistributed.

Fixed ALT-16 and frozen development rankers, same query sampling pattern as the Örebro pilot (12 goals, eight distinct reachable starts per goal, BFS distance >=10, deterministic seed 20261215). Two classic controls and four learned variants use the oracle-free planner; five cheap controls and the diagnostic oracle use the historical core with reference assertions. All costs compared to BFS, all paths checked. No model fitting on Freiburg. No timing claims.

Scans 4934, selected 987, grid 253 × 201, largest component 11198 free cells. 96 tasks, 1152 searches, 1152 cost/path checks passed.

| Method | Mean expansions | Savings vs classic (%) |
|---|---:|---:|
| classic | 162.86 | 0.00 |
| euclidean | 146.06 | 10.32 |
| learned_Intel Research Lab | 159.34 | 2.16 |
| learned_Intel Research Lab_lazy | 159.34 | 2.16 |
| learned_MIT CSAIL | 160.08 | 1.71 |
| learned_MIT CSAIL_lazy | 160.08 | 1.71 |
| straight_line | 169.16 | -3.86 |
| low_degree | 173.70 | -6.65 |
| high_degree | 163.86 | -0.61 |
| low_alt_gap | 175.63 | -7.83 |
| high_alt_gap | 159.68 | 1.96 |
| oracle | 130.03 | 20.16 |

Within-site goal-cluster bootstrap (20,000 draws, descriptive and unadjusted):

- euclidean: [4.29, 16.08]%
- learned_Intel Research Lab: [-8.60, 11.53]%
- learned_MIT CSAIL: [-8.81, 10.65]%

## Reproduction

```sh
node experiments/eval_freiburg079_raw_pose.mjs /path/to/fr079.clf results/plateau_pairwise_mlp_2026-12-12.json
```

Source and model Git blob hashes enforced by CLI. Executed in isolated JavaScript using connector-retrieved text; native full-source replay pending. Corrected pose logs and independent calibration still required for prospective validation. Do not equate four recorded sites with four confirmed independent test sites.
