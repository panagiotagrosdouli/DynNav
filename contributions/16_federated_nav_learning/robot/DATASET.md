# C16 Federator: real dataset and calibration

[Publisher source](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/) · [Observed scoped run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477154953) · [Exact executed revision](https://github.com/panagiotagrosdouli/DynNav/commit/40c4e988401ec4b7a24b8358c8c125fdd62d2526) · [Retained report](../../../evidence/c16_mrclam_fedavg_robot_holdout_2026-12-10.json)

Dataset: Dingo four sessions + MR.CLAM. Historical run completed successfully; scope: offline cross-session FedAvg. The retained report is not necessarily the exact run archive. No physical DynNav trial or full validation is claimed.

[Dataset contract](dataset.json) · [Calibration requirements](calibration.json)

Prospective holdout: robot client. Metrics: held-out client error; bytes; fairness. Remaining gate: Physical distributed client network/privacy and independent site absent.

Reproduce the observed workflow at its recorded revision and review publisher data terms. Raw third-party data are not stored in Git. Simulation design settings are not measured hardware calibration. Required measurement evidence: measured geometry/wheel track; encoder scale and odometry residuals; IMU bias/noise; sensor extrinsics and clock alignment; measured velocity/acceleration/braking bounds; lidar calibration and uncertainty; client identities and model/clock provenance.

## New real-recorded cross-robot learning experiment

[C16 offline weighted/uniform FedAvg — measured evaluation and fitted parameters](../../../evidence/mrclam_cross_robot_learning_2026-12-15.json). The source is five physical MR.CLAM robot pose streams, with robots 1–3 for training, robot 4 validation and robot 5 final test; fixed algorithm and no validation selection. One site/session; not action-conditioned RSSM, deployed federated networking or physical DynNav validation. [Reproduction script](../../../scripts/dataset_program/mrclam_cross_robot_learning.mjs).
