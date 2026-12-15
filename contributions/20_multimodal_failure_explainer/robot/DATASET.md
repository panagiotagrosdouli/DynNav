# C20 Clarity: real dataset and calibration

[Publisher source](https://doi.org/10.24432/C5M89N) · [Observed scoped run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155084) · [Exact executed revision](https://github.com/panagiotagrosdouli/DynNav/commit/40c4e988401ec4b7a24b8358c8c125fdd62d2526) · [Retained report](../../../evidence/c20_c22_real_dingo_training_2026-12-14.json)

Dataset: Dingo + UCI execution failures; RoboNar candidate. Historical run completed successfully; scope: offline Dingo recorded failure proxy. The retained report is not necessarily the exact run archive. No physical DynNav trial or full validation is claimed.

[Dataset contract](dataset.json) · [Calibration requirements](calibration.json)

Prospective holdout: failure episode/site. Metrics: cause accuracy; evidence faithfulness; operator relevance. Remaining gate: No independently reviewed multimodal navigation causal labels; manipulation domain differs.

Reproduce the observed workflow at its recorded revision and review publisher data terms. Raw third-party data are not stored in Git. Simulation design settings are not measured hardware calibration. Required measurement evidence: measured geometry/wheel track; encoder scale and odometry residuals; IMU bias/noise; sensor extrinsics and clock alignment; measured velocity/acceleration/braking bounds; lidar calibration and uncertainty; rgb calibration and uncertainty; synchronized multimodal failures and independent cause labels.
