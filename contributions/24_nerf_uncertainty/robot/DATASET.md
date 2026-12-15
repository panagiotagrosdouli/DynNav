# C24 Radiance: real dataset and calibration

[Publisher source](https://cvg.cit.tum.de/data/datasets/rgbd-dataset) · [Observed scoped run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155248) · [Exact executed revision](https://github.com/panagiotagrosdouli/DynNav/commit/40c4e988401ec4b7a24b8358c8c125fdd62d2526) · [Retained report](../../../evidence/c23_c24_real_tum_training_2026-12-14.json)

Dataset: TUM RGB-D freiburg1_xyz. Historical run completed successfully; scope: real RGB-D field training, limited scenes. The retained report is not necessarily the exact run archive. No physical DynNav trial or full validation is claimed.

[Dataset contract](dataset.json) · [Calibration requirements](calibration.json)

Prospective holdout: view/scene/calibration split. Metrics: render error; coverage; OOD AUROC. Remaining gate: No calibration guarantee or online NeRF SLAM; independent scenes required.

Reproduce the observed workflow at its recorded revision and review publisher data terms. Raw third-party data are not stored in Git. Simulation design settings are not measured hardware calibration. Required measurement evidence: measured geometry/wheel track; encoder scale and odometry residuals; IMU bias/noise; sensor extrinsics and clock alignment; measured velocity/acceleration/braking bounds; rgb calibration and uncertainty; depth calibration and uncertainty; calibrated RGB-D and held-out render uncertainty.
