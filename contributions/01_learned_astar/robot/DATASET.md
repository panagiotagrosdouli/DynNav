# C01 Atlas: real dataset and calibration

[Publisher source](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/) · [Observed scoped run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49397310407) · [Exact executed revision](https://github.com/panagiotagrosdouli/DynNav/commit/2dd5015d2f5512b4e5dfd32c4c2c8a2c505ebafd) · [Retained report](../../../experiments/recorded_pilots/transfer.json)

Dataset: LILocBench + IntelX. Historical run completed successfully; scope: frozen production C++ A* on third published derived map. The retained report is not necessarily the exact run archive. No physical DynNav trial or full validation is claimed.

[Dataset contract](dataset.json) · [Calibration requirements](calibration.json)

Prospective holdout: site. Metrics: path optimality; expansions; latency. Remaining gate: C01 cross-site training rerun in new dataset-program workflow; two known sites, no external-site confirmation.

Reproduce the observed workflow at its recorded revision and review publisher data terms. Raw third-party data are not stored in Git. Simulation design settings are not measured hardware calibration. Required measurement evidence: measured geometry/wheel track; encoder scale and odometry residuals; IMU bias/noise; sensor extrinsics and clock alignment; measured velocity/acceleration/braking bounds; lidar calibration and uncertainty; map scale and planner timing reference.
