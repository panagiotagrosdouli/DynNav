# C13 Orion: real dataset and calibration

[Publisher source](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/) · [Observed scoped run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477154812) · [Exact executed revision](https://github.com/panagiotagrosdouli/DynNav/commit/40c4e988401ec4b7a24b8358c8c125fdd62d2526) · [Retained report](../../../evidence/c13_mrclam_cross_robot_rollout_2026-12-10.json)

Dataset: Dingo dynamics + MR.CLAM. Historical run completed successfully; scope: recorded action-conditioned dynamics training. The retained report is not necessarily the exact run archive. No physical DynNav trial or full validation is claimed.

[Dataset contract](dataset.json) · [Calibration requirements](calibration.json)

Prospective holdout: chronological block with history gap and external robot. Metrics: rollout error; horizon error; OOD failure. Remaining gate: Independent longer-horizon stochastic world-model validation missing.

Reproduce the observed workflow at its recorded revision and review publisher data terms. Raw third-party data are not stored in Git. Simulation design settings are not measured hardware calibration. Required measurement evidence: measured geometry/wheel track; encoder scale and odometry residuals; IMU bias/noise; sensor extrinsics and clock alignment; measured velocity/acceleration/braking bounds; lidar calibration and uncertainty; synchronized command/odometry and motion reference.

## New real-recorded cross-robot learning experiment

[C13 motion-history linear baseline — measured evaluation and fitted parameters](../../../evidence/mrclam_cross_robot_learning_2026-12-15.json). The source is five physical MR.CLAM robot pose streams, with robots 1–3 for training, robot 4 validation and robot 5 final test; fixed algorithm and no validation selection. One site/session; not action-conditioned RSSM, deployed federated networking or physical DynNav validation. [Reproduction script](../../../scripts/dataset_program/mrclam_cross_robot_learning.mjs).
