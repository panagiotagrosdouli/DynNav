# C26 Harmonia: real dataset and calibration

[Publisher source](https://asrl.utias.utoronto.ca/datasets/mrclam/) · [Observed scoped run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477154893) · [Exact executed revision](https://github.com/panagiotagrosdouli/DynNav/commit/40c4e988401ec4b7a24b8358c8c125fdd62d2526) · [Retained report](../../../evidence/dataset_program_c19_c26_c27_2026-12-14.json)

Dataset: MR.CLAM five robot pose streams. Historical run completed successfully; scope: native recorded MR.CLAM pose diagnostic, no consensus actuation. The retained report is not necessarily the exact run archive. No physical DynNav trial or full validation is claimed.

[Dataset contract](dataset.json) · [Calibration requirements](calibration.json)

Prospective holdout: multi-robot session. Metrics: agreement error; convergence; packet overhead. Remaining gate: Natural heterogeneity is not fault labels; network consensus and independently labeled faults absent.

Reproduce the observed workflow at its recorded revision and review publisher data terms. Raw third-party data are not stored in Git. Simulation design settings are not measured hardware calibration. Required measurement evidence: measured geometry/wheel track; encoder scale and odometry residuals; IMU bias/noise; sensor extrinsics and clock alignment; measured velocity/acceleration/braking bounds; lidar calibration and uncertainty; inter-robot clocks and communication/consensus ground truth.

## Independent reanalysis

[Recorded-data replay report](recorded_mrclam_independent_replay.json) reproduces the retained numerical reference from complete pinned source files. Connector-reported Git blob IDs and file lengths were checked; raw hashes were not independently recomputed. This is a scoped offline diagnostic, not native ROS actuation, real hardware calibration or full validation.
