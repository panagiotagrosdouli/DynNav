# C19 Hermes: real dataset and calibration

[Publisher source](https://bringmeaspoon.org/) · [Observed scoped run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477154893) · [Exact executed revision](https://github.com/panagiotagrosdouli/DynNav/commit/40c4e988401ec4b7a24b8358c8c125fdd62d2526) · [Retained report](../../../evidence/dataset_program_c19_c26_c27_2026-12-14.json)

Dataset: R2R human route instructions. Historical run completed successfully; scope: Qwen/R2R generation, text only. The retained report is not necessarily the exact run archive. No physical DynNav trial or full validation is claimed.

[Dataset contract](dataset.json) · [Calibration requirements](calibration.json)

Prospective holdout: building/instruction episode. Metrics: task completion; forbidden goals; invalid plan rate. Remaining gate: Text-only known catalog; no image/metric waypoint grounding or deployed LLM.

Reproduce the observed workflow at its recorded revision and review publisher data terms. Raw third-party data are not stored in Git. Simulation design settings are not measured hardware calibration. Required measurement evidence: measured geometry/wheel track; encoder scale and odometry residuals; IMU bias/noise; sensor extrinsics and clock alignment; measured velocity/acceleration/braking bounds; rgb calibration and uncertainty; reviewed mission and metric map labels.

## Independent reanalysis

[Recorded-data replay report](recorded_r2r_independent_replay.json) reproduces the retained numerical reference from complete pinned source files. Connector-reported Git blob IDs and file lengths were checked; raw hashes were not independently recomputed. This is a scoped offline diagnostic, not native ROS actuation, real hardware calibration or full validation.
