# C14 Socrates: real dataset and calibration

[Publisher source](https://huggingface.co/datasets/robonar/robonar) · [Observed scoped run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155231) · [Exact executed revision](https://github.com/panagiotagrosdouli/DynNav/commit/40c4e988401ec4b7a24b8358c8c125fdd62d2526) · [Retained report](../../../evidence/c14_robonar_annotation_audit_2026-12-10.json)

Dataset: Dingo odometry + RoboNar candidate. Historical run completed successfully; scope: real odometry context with hypothetical SCM. The retained report is not necessarily the exact run archive. No physical DynNav trial or full validation is claimed.

[Dataset contract](dataset.json) · [Calibration requirements](calibration.json)

Prospective holdout: paired intervention episode. Metrics: cause rank; counterfactual error. Remaining gate: Real interventions and independent causal labels absent.

Reproduce the observed workflow at its recorded revision and review publisher data terms. Raw third-party data are not stored in Git. Simulation design settings are not measured hardware calibration. Required measurement evidence: measured geometry/wheel track; encoder scale and odometry residuals; IMU bias/noise; sensor extrinsics and clock alignment; measured velocity/acceleration/braking bounds; lidar calibration and uncertainty; rgb calibration and uncertainty; paired interventions and independent failure labels.
