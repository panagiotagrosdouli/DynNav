# C09 Convoy: real dataset and calibration

[Publisher source](https://asrl.utias.utoronto.ca/datasets/mrclam/) · [Observed scoped run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155115) · [Exact executed revision](https://github.com/panagiotagrosdouli/DynNav/commit/40c4e988401ec4b7a24b8358c8c125fdd62d2526) · [Retained report](../../../evidence/c09_mrclam_recorded_ranges_2026-12-10.json)

Dataset: UTIAS MR.CLAM. Historical run completed successfully; scope: recorded MR.CLAM ranges. The retained report is not necessarily the exact run archive. No physical DynNav trial or full validation is claimed.

[Dataset contract](dataset.json) · [Calibration requirements](calibration.json)

Prospective holdout: multi-robot session. Metrics: conflicts; relative pose error; team completion. Remaining gate: No deployed multi-robot coordination or collision ground truth.

Reproduce the observed workflow at its recorded revision and review publisher data terms. Raw third-party data are not stored in Git. Simulation design settings are not measured hardware calibration. Required measurement evidence: measured geometry/wheel track; encoder scale and odometry residuals; IMU bias/noise; sensor extrinsics and clock alignment; measured velocity/acceleration/braking bounds; lidar calibration and uncertainty; inter-robot time offset and relative poses.
