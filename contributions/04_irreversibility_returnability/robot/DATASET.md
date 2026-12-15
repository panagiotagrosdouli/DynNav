# C04 Odysseus: real dataset and calibration

[Publisher source](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/) · [Observed scoped run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155302) · [Exact executed revision](https://github.com/panagiotagrosdouli/DynNav/commit/40c4e988401ec4b7a24b8358c8c125fdd62d2526) · [Retained report](../../../evidence/c04_real_recorded_changes_2026-12-10.json)

Dataset: LILocBench scene changes + IntelX. Historical run completed successfully; scope: recorded scene topology comparison. The retained report is not necessarily the exact run archive. No physical DynNav trial or full validation is claimed.

[Dataset contract](dataset.json) · [Calibration requirements](calibration.json)

Prospective holdout: paired intervention and sequence. Metrics: return reachability; threshold gap; return success. Remaining gate: No controlled action-triggered closure labels or actual physical return trials.

Reproduce the observed workflow at its recorded revision and review publisher data terms. Raw third-party data are not stored in Git. Simulation design settings are not measured hardware calibration. Required measurement evidence: measured geometry/wheel track; encoder scale and odometry residuals; IMU bias/noise; sensor extrinsics and clock alignment; measured velocity/acceleration/braking bounds; lidar calibration and uncertainty; controlled closure and physical return outcomes.
