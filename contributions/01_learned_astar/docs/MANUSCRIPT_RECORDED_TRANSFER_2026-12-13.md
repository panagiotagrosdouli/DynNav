# DynNav-C01: When does learned guidance pay off in optimal robotic grid search?

**Research manuscript supplement — executed exploratory evidence, not submission-ready.** This new file avoids overwriting the manuscript revisions in open PR #338. The study is offline planning on recorded-derived occupancy grids, not a physical navigation trial.

## Abstract

Learning-based search guidance may reduce expansions without reducing elapsed time, especially when strong admissible bounds already capture topology. We study exact unit-cost four-neighbor A* with ALT primary ordering and learned tertiary scores restricted to equal integer (f,h) buckets. On an additional recorded MIT CSAIL third-floor log, we reconstruct a 221 x 214 grid from 663 of 1,988 recorded laser scans (120,003 processed beams) and evaluate 96 generated tasks under ten search configurations. All 960 cost/path checks pass; ALT-16 with Euclidean tertiary ordering expands 205.10 nodes on average, versus 215.20 and 217.28 for frozen learned ranks. We then train a new linear ranker and an 8-unit MLP on 768 computed pairwise labels from Intel-derived occupancy data and evaluate on the same exposed MIT tasks. All 384 checks pass; the learned methods expand 222.61 and 218.86 nodes, respectively, versus 205.10 for Euclidean. These findings do not establish learned benefit. The observed headroom, compute overhead and reproducible negative comparisons motivate prospective tests rather than claims of general learned acceleration.

## Research questions

RQ1: Under fixed admissible ALT, does learned ranking outperform cheap tertiary controls? RQ2: Does lazy scoring reduce inference overhead without changing path optimality? RQ3: Does a model trained at a different acquisition site transfer? RQ4: Is the gain retained in setup-amortized wall-clock time, memory and tail latency? RQ5: Does the static point-cell contract transfer to calibrated dynamic maps and physical navigation? Current evidence supports only scoped exactness, descriptive expansion comparisons and recorded-map transfer diagnostics; RQ4 and RQ5 remain open.

## Methods and evidence

The primary key is g+h_ALT. The secondary key is h_ALT+0.25 tanh(score); its bounded perturbation cannot reverse distinct integer h values. Consistency and finite deterministic secondary scores give optimal graph-search cost, not robot clearance. Exact BFS is an offline reference, never a deployment input. The diagnostic oracle is prior-art-equivalent in scope, not an original optimal-expansion theorem. See ORACLE_FREE_PLANNER.md and NEURAL_ASTAR_COMPARATOR.md.

The new MIT recording uses raw laser poses, 0.25 m grid, 8 m cap and conservative unknown blocking. All generated tasks are on the largest connected component; unreachable/blocked contracts have separate synthetic checks. New training uses only Intel-derived features and exact graph labels; target map already exposed, one seed, 30 epochs, 768 sampled pairs with replacement, not independent sensor observations. No data are redistributed.

## Results: newly trained models

| Method | Mean expansions | Saving vs Euclidean % | Within-map 95% goal-cluster interval | Wins/ties/losses |
|---|---:|---:|---|---|
| Euclidean | 205.10 | 0 | reference | — |
| classic | 227.22 | -10.78 | [-18.89, -2.92] | 3/56/37 |
| linear | 222.61 | -8.54 | [-15.33, -1.55] | 11/57/28 |
| mlp8 | 218.86 | -6.71 | [-14.17, -1.25] | 11/55/30 |

20,000 deterministic goal-cluster bootstrap draws; paired aggregate expansion ratios; descriptive intervals, no multiplicity correction, no independent site inference. Test task reuse is explicit. Lower training loss is not evidence of lower search cost or runtime. No native timing for this new study.

## Literature and baselines

Include Hart et al. (1968), ALT (2005), Corrêa et al. (2018), Neural A* (2021), IJCAI 2024 On Using Admissible Bounds for Learning Forward Search Heuristics (DOI 10.24963/ijcai.2024/747), ICLR 2026 Learning Admissible Heuristics for A*: Theory and Practice (https://proceedings.iclr.cc/paper_files/paper/2026/hash/7f3b25e39e0f0330435d1ffc1d6fa193-Abstract-Conference.html), Information Sciences 2026 transformer heuristic learning (DOI 10.1016/j.ins.2026.123149). Recent source inspection is not comparator reproduction. Match graph, objectives, inputs, train/test site splits, path outputs and exact/approximate categories before numerical comparisons. Keep diagnostic oracle separate.

## Release criteria and limitations

Freeze the primary method, classical comparator, source hashes and prospective tasks before looking at independent outcomes. Use at least five previously unexamined sites as a design floor, refine from site-level precision. Primary outcome: setup-amortized wall time with predeclared practical margin, paired site-level analysis and all exact cost/path gates. Record cold/warm, p95, CPU, peak RSS, preprocessing, model calls, all failures. Reproduce recent published models with original artifacts, then a matched comparison. Existing LUCID (2025), LILocBench (2025), ESTS ROS2 and M2DGR-plus are acquisition candidates or exposed sources, not newly executed comparators. Binary archive transfer and native DNS restrictions remain. Own RealSLAM recordings require commissioned hardware, calibration, independent ground truth and actual capture; no new own bags available. Full CI issue #298 unresolved. No merge performed in this work.

## Reproduction

See MIT_THIRD_FLOOR_2026-12-13.md and REAL_PLATEAU_TRANSFER_2026-12-13.md for pinned sources, commands and full per-task data/model weights. Recompute new descriptive statistics:
```sh
node experiments/audit_real_plateau_transfer.mjs results/real_plateau_transfer_2026-12-13.json
```
