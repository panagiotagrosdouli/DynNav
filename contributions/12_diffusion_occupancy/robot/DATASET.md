# C12 Nimbus: real dataset and calibration

[Publisher source](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/) · [Observed scoped run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155054) · [Exact executed revision](https://github.com/panagiotagrosdouli/DynNav/commit/40c4e988401ec4b7a24b8358c8c125fdd62d2526) · [Retained report](../../../evidence/c12_navwareset_conditional_diffusion_2026-12-10.json)

Dataset: LILocBench map + NavWareSet / recorded scans. Historical run completed successfully; scope: diffusion denoising with real-map geometry and synthetic corruption. The retained report is not necessarily the exact run archive. No physical DynNav trial or full validation is claimed.

[Dataset contract](dataset.json) · [Calibration requirements](calibration.json)

Prospective holdout: temporal sequence/site. Metrics: Brier score; NLL; temporal IoU. Remaining gate: Temporal dynamic occupancy targets and independent sessions missing; geometry-only training is limited.

Reproduce the observed workflow at its recorded revision and review publisher data terms. Raw third-party data are not stored in Git. Simulation design settings are not measured hardware calibration. Required measurement evidence: measured geometry/wheel track; encoder scale and odometry residuals; IMU bias/noise; sensor extrinsics and clock alignment; measured velocity/acceleration/braking bounds; lidar calibration and uncertainty; depth calibration and uncertainty; temporal occupancy targets and aligned pose.
