# C25 Resilient: real dataset and calibration

[Publisher source](https://zenodo.org/records/18210878) · [Observed scoped run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155132) · [Exact executed revision](https://github.com/panagiotagrosdouli/DynNav/commit/40c4e988401ec4b7a24b8358c8c125fdd62d2526) · [Retained report](../../../evidence/c08_c25_real_navbot25_2026-12-14.json)

Dataset: NAVBOT25. Historical run completed successfully; scope: offline defensive labeled flow evaluation. The retained report is not necessarily the exact run archive. No physical DynNav trial or full validation is claimed.

[Dataset contract](dataset.json) · [Calibration requirements](calibration.json)

Prospective holdout: capture/session; passive physical capture only. Metrics: detection; effect size; recovery. Remaining gate: Recall limited, capture split not independently documented, no live mitigation.

Reproduce the observed workflow at its recorded revision and review publisher data terms. Raw third-party data are not stored in Git. Simulation design settings are not measured hardware calibration. Required measurement evidence: measured geometry/wheel track; encoder scale and odometry residuals; IMU bias/noise; sensor extrinsics and clock alignment; measured velocity/acceleration/braking bounds; lidar calibration and uncertainty; clean capture labels, no physical fault injection.
