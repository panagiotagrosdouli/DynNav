# C10 Agora: real dataset and calibration

[Publisher source](https://anr-navware.github.io/navwareset/) · [Observed scoped run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155260) · [Exact executed revision](https://github.com/panagiotagrosdouli/DynNav/commit/40c4e988401ec4b7a24b8358c8c125fdd62d2526) · [Retained report](../../../evidence/c10_ewap_pedestrian_context_2026-12-10.json)

Dataset: EWAP + NavWareSet. Historical run completed successfully; scope: recorded pedestrian context. The retained report is not necessarily the exact run archive. No physical DynNav trial or full validation is claimed.

[Dataset contract](dataset.json) · [Calibration requirements](calibration.json)

Prospective holdout: person/site/session. Metrics: minimum separation; compliance; false yield. Remaining gate: Independent consented human-interaction policy and ethical annotations needed.

Reproduce the observed workflow at its recorded revision and review publisher data terms. Raw third-party data are not stored in Git. Simulation design settings are not measured hardware calibration. Required measurement evidence: measured geometry/wheel track; encoder scale and odometry residuals; IMU bias/noise; sensor extrinsics and clock alignment; measured velocity/acceleration/braking bounds; lidar calibration and uncertainty; rgb calibration and uncertainty; consented human tracks and reviewed policy labels.
