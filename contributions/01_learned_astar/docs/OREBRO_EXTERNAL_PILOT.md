# C01 Örebro external-site pilot

Exploratory external-site test, not a registered confirmatory experiment. The existing two development-site models are frozen; no retraining on Örebro. ALT-16, alpha 0.25, the six existing cheap tertiary scores, classic ALT and diagnostic oracle are held fixed. Deterministic LCG seed 20261212; 12 distinct goal cells of degree >=2 from the largest connected component, eight distinct starts per goal with BFS distance >=10; all queries retained. Primary pilot metric is expansions, not timing. Goal clusters are not independent sites.

## Data and replay

Source mirror: [corrected CARMEN log](https://github.com/Swepz/occupancy-grid-lidar/blob/aa660985d01f4ec3ebb9405a328950db4f3ad533/data/input/orebro.gfs.log), blob 377161a5cec7cdb59786646d859eb4b49c02c2fa. The mirror README credits Henrik Andreasson, Per Larsson and Tom Duckett and the Freiburg Robotics 2D-Laser Datasets. Source-data license and pose convention are not independently confirmed; raw log not redistributed. FLASER 181, first pose triplet assumed laser pose, sequence index used as timestamp. The same 0.25 m grid reconstruction, 8 m cap and free-space rules as existing C01 core are used. This is a grid-search experiment, not evidence of physical safety.

Run from the C01 directory, with Node and the exact mirror log saved locally:

```sh
node experiments/eval_orebro_external_pilot.mjs /path/to/orebro.gfs.log results/plateau_pairwise_mlp_2026-12-12.json
```

The CLI validates the raw and model Git blob hashes. This pilot was executed in isolated JavaScript using connector-retrieved blobs with reported identities; standalone Node CLI and full CI not executed in this session.

## Observed results

96 queries, 1152 searches; every search returned BFS-optimal cost and passed the core path validator. Eager/lazy expansion counts and offers agree, and lazy calls do not exceed offers. Diagnostic oracle lower bound checked against each method.

| Method | Mean expansions | Saving vs classic (%) |
|---|---:|---:|
| classic | 177.67 | 0.00 |
| oracle | 144.55 | 18.64 |
| euclidean | 159.81 | 10.05 |
| straight_line | 185.93 | -4.65 |
| low_degree | 180.77 | -1.75 |
| high_degree | 174.86 | 1.58 |
| low_alt_gap | 180.44 | -1.56 |
| high_alt_gap | 186.02 | -4.70 |
| learned_Intel Research Lab | 165.22 | 7.01 |
| learned_Intel Research Lab_lazy | 165.22 | 7.01 |
| learned_MIT CSAIL | 162.18 | 8.72 |
| learned_MIT CSAIL_lazy | 162.18 | 8.72 |

No claim of generalization or runtime improvement; one additional accessible site is insufficient for confirmatory inference. Prior literature establishes optimal tie-breaking strategies (Corrêa et al., IJCAI 2018, DOI 10.24963/ijcai.2018/655); Neural A* (Yonetani et al., ICML 2021) is a distinct differentiable search planner and remains an unexecuted comparator.

## Goal-cluster audit

The paired [audit](../results/orebro_goal_cluster_audit_2026-12-12.json) resamples the 12 goal clusters 20,000 times, preserving all eight starts per goal. Exploratory, unadjusted 95% percentile intervals for expansion savings vs classic ALT: Intel 0.61–13.45%, MIT −0.53–17.35%, Euclidean 2.83–17.91%. Relative to Euclidean: Intel −7.03 to −0.86%, MIT −7.38 to 1.56%. Aggregate oracle headroom recovered: Intel 37.59%, MIT 46.78%, Euclidean 53.92%. No site-population inference.

```sh
node experiments/audit_orebro_goal_clusters.mjs results/orebro_external_pilot_2026-12-12.json
```
