# C17 Cartographer: real dataset and calibration

[Publisher source](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/) · [Observed scoped run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477154822) · [Exact executed revision](https://github.com/panagiotagrosdouli/DynNav/commit/40c4e988401ec4b7a24b8358c8c125fdd62d2526) · [Retained report](../../../contributions/17_topological_semantic_maps/results/matterport_connectivity.json)

Dataset: LILocBench office; Matterport connectivity. Historical run completed successfully; scope: exact static connectivity on real office map. The retained report is not necessarily the exact run archive. No physical DynNav trial or full validation is claimed.

[Dataset contract](dataset.json) · [Calibration requirements](calibration.json)

Prospective holdout: building/view. Metrics: reachability; semantic retrieval; edge correctness. Remaining gate: Calibrated RGB-D and independent semantic labels needed; stub labels not visual grounding.

Reproduce the observed workflow at its recorded revision and review publisher data terms. Raw third-party data are not stored in Git. Simulation design settings are not measured hardware calibration. Required measurement evidence: measured geometry/wheel track; encoder scale and odometry residuals; IMU bias/noise; sensor extrinsics and clock alignment; measured velocity/acceleration/braking bounds; lidar calibration and uncertainty; rgb calibration and uncertainty; depth calibration and uncertainty; RGB-D registration and independent semantics.
