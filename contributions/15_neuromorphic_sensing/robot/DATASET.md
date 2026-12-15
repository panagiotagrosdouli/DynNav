# C15 Pulse: real dataset and calibration

[Publisher source](https://rpg.ifi.uzh.ch/davis_data.html) · [Observed scoped run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155128) · [Exact executed revision](https://github.com/panagiotagrosdouli/DynNav/commit/40c4e988401ec4b7a24b8358c8c125fdd62d2526) · [Retained report](../../../evidence/c15_davis_event_activity_2026-12-10.json)

Dataset: DAVIS native event sample. Historical run completed successfully; scope: native DAVIS event audit. The retained report is not necessarily the exact run archive. No physical DynNav trial or full validation is claimed.

[Dataset contract](dataset.json) · [Calibration requirements](calibration.json)

Prospective holdout: event sequence. Metrics: detection latency; recall; false positives. Remaining gate: Native event-based control and labeled latency/accuracy still needed.

Reproduce the observed workflow at its recorded revision and review publisher data terms. Raw third-party data are not stored in Git. Simulation design settings are not measured hardware calibration. Required measurement evidence: measured geometry/wheel track; encoder scale and odometry residuals; IMU bias/noise; sensor extrinsics and clock alignment; measured velocity/acceleration/braking bounds; rgb calibration and uncertainty; native event sensor and independent detection timing.
