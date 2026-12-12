# C01 · Learned Heuristics for Optimal A* Search

[Ελληνικά](README_GR.md) · [Publication guide](docs/PUBLICATION_GUIDE.md) · [Full study](PAPER_HEADROOM_STUDY_2026-12-12.md) · [File inventory](docs/file_inventory_2026-12-12.json)

**Status:** exploratory research prototype. Offline results on real recorded LiDAR-derived maps; no verified physical C01 trials, new-method runtime advantage or clean current CI. Not a submission-ready release.

## Latest: anchored and lazy plateau ranking

[Executed plateau ranking study](PLATEAU_RANKING_STUDY_2026-12-12.md): six trained pairwise MLPs, bounded classical-anchored ranking, lazy scoring, six cheap tertiary baselines and randomized warm wall-clock comparison. 16,416 repeated real-map searches on the same 144 exposed queries, plus 72,768 separate exhaustive synthetic controls. Every tested reachable path passed in-memory cost and adjacency checks. Lazy evaluation reduces model calls by 41–57% but remains slower than classical ALT in the isolated timing environment. Cheap deterministic tertiary preferences outperform learned anchored ranking in all six site-budget comparisons. No production timing, physical trials or confirmed learned advantage in that study.

## New external-site pilot: Örebro

[Örebro pilot and replay](docs/OREBRO_EXTERNAL_PILOT.md): 96 queries across 12 goals, 1,152 searches with frozen Intel/MIT rankers. All costs match BFS and paths pass validation. At ALT-16 the models reduce expansions by 7.01% and 8.72% versus classic ALT, but the Euclidean tertiary rule reduces them by 10.05%. One accessible external site is not confirmatory; timing, full source replay and independent site-level inference remain pending.

## Oracle-free planner and selective learning

[Static planner](docs/ORACLE_FREE_PLANNER.md) returns path certificates and explicit unreachable/invalid endpoint statuses without a reference optimum. Its 331,776 small-grid cases passed in isolated JS and an independent Node 22.16.0 replay (byte-identical report); 576 real-map replays matched retained results in isolated JS. [Query gate](docs/OREBRO_QUERY_GATE.md) trained on 144 development queries abstains on every exposed Örebro query; no learned benefit over Euclidean is established. See the [prospective protocol](docs/CONFIRMATORY_PROTOCOL_DRAFT.md), [official comparator audit](docs/NEURAL_ASTAR_COMPARATOR.md), and [manuscript draft](docs/MANUSCRIPT_DRAFT.md).

## Freiburg and native timing follow-up

[Recorded Freiburg 079 raw-pose pilot](docs/FREIBURG079_RAW_POSE.md): 96 tasks, 1,152 searches; all costs and paths checked. Euclidean reduces expansions 10.32% versus classic ALT-16; learned models 2.16% and 1.71%. Uncalibrated raw-pose reconstruction, not confirmation. [Native Örebro benchmark](docs/NATIVE_OREBRO_BENCHMARK.md): two real Node runs with exact planner, derived grid and frozen weights, both classical methods faster than eager/lazy learned methods. [Four-site synthesis](docs/FOUR_SITE_SYNTHESIS.md) and [prior-art audit](docs/PRIOR_ART_AUDIT.md). No validated release.

## Research question

When does learned tie-breaking provide enough additional benefit over strong classical A* heuristics to justify its computation, without sacrificing optimality on a fixed grid?

C01 separates the consistent primary priority `g + h` from the learned secondary rank. The diagnostic oracle measures maximum attainable expansion reduction for the same primary heuristic. ALT, learned heuristics and plateau tie-breaking are established prior art; the specific diagnostic/transfer study is a candidate contribution, not a proven novelty claim.

## Results at a glance

Two preprocessed recorded LiDAR sites (Intel Research Lab: 910 scans; MIT CSAIL: 406 scans), 144 generated queries (72/site), four landmark budgets and four tie rules. All 2,304 search costs match BFS; all 576 oracle expansion floors match the scoped analytical expression. These are repeated exposed queries, not physically executed paths or an independent confirmation dataset.

| ALT-8, mean node expansions | MIT CSAIL | Intel Lab |
|---|---:|---:|
| Classical tie | 295.33 | 116.29 |
| Existing neural tie | 373.00 | 134.86 |
| Residual ridge (earlier study) | 300.96 | 108.94 |
| Diagnostic oracle | 227.97 | 88.71 |

Maximum aggregate tie-break headroom: 22.81% (MIT) and 23.72% (Intel). The old neural rank and learned selection do not establish transferable advantage over ALT. The oracle uses exact BFS information unavailable to deployable inference. Expansion reduction is not runtime acceleration. [Study and limitations](PAPER_HEADROOM_STUDY_2026-12-12.md).

## Reproduce

From this directory, with Node.js available:

```bash
node experiments/verify_paper_evidence.mjs results --self-test
```

This checks retained report arithmetic, matched records and cross-report agreement without downloading data. The verifier function was run in isolated JavaScript (2,304 search records, 576 policy records, five corrupted reports rejected); standalone CLI execution remains pending. [Integrity report](results/paper_evidence_integrity_2026-12-12.json).

For full source replay, acquire the exact pinned mirror data subject to rights and calibration checks, retaining the DataSet/ paths. See [source provenance](SOURCE_REPLAY_VERIFICATION_2026-12-10.md) and [full commands](PAPER_HEADROOM_STUDY_2026-12-12.md#reproduction-and-ci). Native PyTorch is a separate implementation and historical baseline: [native experiment](NATIVE_PYTORCH_CROSS_SITE_2026-12-10.md).

## Repository map

| Path | Purpose |
|---|---|
| [docs/](docs/) | Publication scope, complete inventory, historical scientific notes |
| [code/](code/) | Model and historical search/training implementations |
| [experiments/](experiments/) | Reproduction, evaluation, verification and ROS experiments |
| [results/](results/) | Per-query reports, weights, statistics and historical controls |
| [models/](models/) | Retained checkpoints and training artifacts |
| [tests/](tests/) | Regression and software-contract tests |
| [assets/](assets/) | Conceptual diagrams |

## Evidence and release

- [Research dossier: 14 research questions](RESEARCH_DOSSIER_2026-12-12.md)
- [Supporting LILocBench real-map experiment](REAL_DATA_PROTOCOL.md) and [IntelX pilot](AUTHENTIC_INTELX_SPATIAL_HOLDOUT.md)
- [ROS recorded replay](REAL_ROS2_EXECUTION_REPORT.md), [kinematic closed loop](ROS2_CLOSED_LOOP_EVIDENCE.md) and [physical protocol](PHYSICAL_ROBOT_PROTOCOL.md)
- [Prior full English README](https://github.com/panagiotagrosdouli/DynNav/blob/28ccb12b79b71cf1bf22dbbcd31eb9f6aed4aa72/contributions/01_learned_astar/README.md) (immutable historical snapshot)

Publication gates: external sites, prior-art comparison, prospective locked protocol, plateau ranking and matched strong baselines, measured amortized runtime and independent replay, manuscript audit and clean CI ([issue #298](https://github.com/panagiotagrosdouli/DynNav/issues/298)). No files deleted. See the [publication guide](docs/PUBLICATION_GUIDE.md) for what is necessary versus optional.
