# C06 Relay: real dataset and calibration

[Publisher source](https://github.com/GiovanniPettorru/multimodal-RSSI-localization-dataset) · [Observed scoped run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155195) · [Exact executed revision](https://github.com/panagiotagrosdouli/DynNav/commit/40c4e988401ec4b7a24b8358c8c125fdd62d2526) · [Retained report](../../../evidence/c06_mir100_rssi_holdout_2026-12-10.json)

Dataset: MiR100 multimodal RSSI + Dingo motion. Historical run completed successfully; scope: cross-day recorded RSSI prediction. The retained report is not necessarily the exact run archive. No physical DynNav trial or full validation is claimed.

[Dataset contract](dataset.json) · [Calibration requirements](calibration.json)

Prospective holdout: day/area. Metrics: measured Wh; RSSI; prediction error; reserve violations. Remaining gate: Energy and radio are not jointly measured; synchronized current/voltage needed.

Reproduce the observed workflow at its recorded revision and review publisher data terms. Raw third-party data are not stored in Git. Simulation design settings are not measured hardware calibration. Required measurement evidence: measured geometry/wheel track; encoder scale and odometry residuals; IMU bias/noise; sensor extrinsics and clock alignment; measured velocity/acceleration/braking bounds; lidar calibration and uncertainty; synchronized calibrated voltage, current and radio.
