# C01 — cross-site neural heuristic on recorded LiDAR

Actually executed the independent two-hidden-layer neural baseline on complete pinned preprocessed Intel Research Lab and MIT CSAIL scans. 96 held-out planning queries, 2560 training examples across reverse folds. All learned tie-break searches retained exact BFS costs. Neural primary results (including suboptimal paths) are retained. The source observations are real, but generated routes and exact BFS targets are computed, not measured physical trajectories. This implements the same feature definitions and network family as C01 in JavaScript with smaller hidden layers, not a run of the existing PyTorch module. Raw data not redistributed, license and independent calibration pending; Node CLI and full CI not independently run.

| Train → test | Manhattan mean expansions | Neural primary mean expansions / suboptimal | Neural tie mean expansions / suboptimal |
|---|---:|---:|---:|
| Intel Research Lab → MIT CSAIL | 4352.42 | 4709.25 / 6 | 4337.29 / 0 |
| MIT CSAIL → Intel Research Lab | 410.06 | 560.50 / 26 | 328.52 / 0 |

Replay: `node contributions/01_learned_astar/experiments/eval_cross_site_neural.mjs contributions/01_learned_astar/results/cross_site_neural.json /path/to/SLAM-Scan-Matching`.
