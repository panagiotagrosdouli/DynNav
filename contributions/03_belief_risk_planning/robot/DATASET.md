# C03 Aegis: real dataset and calibration

[Publisher source](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/) · [Observed scoped run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477501636) · [Exact executed revision](https://github.com/panagiotagrosdouli/DynNav/commit/f61ba407acac9f2b67c1d42a2f198620941071b1) · [Retained report](../../../evidence/c03_two_site_lidar_risk_2026-12-10.json)

Dataset: LILocBench/Dingo LiDAR + occupancy. Historical run completed successfully; scope: paired route scores against later scan observations. The retained report is not necessarily the exact run archive. No physical DynNav trial or full validation is claimed.

[Dataset contract](dataset.json) · [Calibration requirements](calibration.json)

Prospective holdout: dynamic sequence. Metrics: path length; risk tail; latency. Remaining gate: Independent dynamic obstacle/hazard labels, safety ground truth absent.

Reproduce the observed workflow at its recorded revision and review publisher data terms. Raw third-party data are not stored in Git. Simulation design settings are not measured hardware calibration. Required measurement evidence: measured geometry/wheel track; encoder scale and odometry residuals; IMU bias/noise; sensor extrinsics and clock alignment; measured velocity/acceleration/braking bounds; lidar calibration and uncertainty; independently labelled dynamic obstacles.
