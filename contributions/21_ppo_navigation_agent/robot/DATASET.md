# C21 Pioneer: real dataset and calibration

[Publisher source](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/) · [Observed scoped run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155084) · [Exact executed revision](https://github.com/panagiotagrosdouli/DynNav/commit/40c4e988401ec4b7a24b8358c8c125fdd62d2526) · [Retained report](../../../evidence/c20_c22_real_dingo_training_2026-12-14.json)

Dataset: Dingo offline trajectories; live Gazebo rollout. Historical run completed successfully; scope: offline Dingo imitation, not physical RL. The retained report is not necessarily the exact run archive. No physical DynNav trial or full validation is claimed.

[Dataset contract](dataset.json) · [Calibration requirements](calibration.json)

Prospective holdout: simulated on-policy training separate from offline real evaluation. Metrics: success; collision; return; interventions. Remaining gate: Both prior live policies failed all three evaluation episodes; real offline RL/reward data needed.

Reproduce the observed workflow at its recorded revision and review publisher data terms. Raw third-party data are not stored in Git. Simulation design settings are not measured hardware calibration. Required measurement evidence: measured geometry/wheel track; encoder scale and odometry residuals; IMU bias/noise; sensor extrinsics and clock alignment; measured velocity/acceleration/braking bounds; lidar calibration and uncertainty; measured trajectory and intervention reference.
