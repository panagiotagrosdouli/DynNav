# Executed MR.CLAM multi-robot offline evaluation (2026-12-10)

Official source: [UTIAS MR.CLAM](https://asrl.utias.utoronto.ca/datasets/mrclam/), Leung et al., five physical iRobot Create platforms, independent groundtruth poses and recorded velocities. Read ten complete ASCII files from pinned [public mirror](https://github.com/1988kramer/UTIAS-practice/tree/ed9ec8192b803c90aa0335b6c77850f17e5e8f4c/MRCLAM_Dataset1). No raw data redistributed; explicit data license not verified. Connector returns Git blob identities and complete contents; CLI independently verifies each blob digest. Source is a third-party mirror, not byte-compared with original FTP archive.

Actual execution: isolated JavaScript runtime; all ten files parsed. The identical computation is exported as a Node CLI; CLI itself and full CI not independently run. Use `node experiments/authentic_data/eval_mrclam.mjs /path/to/MRCLAM_Dataset1 report.json`. Results: `evidence/authentic_mrclam_2026-12-10/report.json`.

## C02 — calibration

Empirical 95% residual radius on robot 4, evaluated on robot 5; no IID or distribution-free coverage guarantee across robots. Groundtruth translation error for constant-twist and linear residual predictors. Not calibration of the original C02 covariance module.

## C09 — physical multi-robot trajectories

Five simultaneously recorded robots; nearest groundtruth on common 1 s grid with max 50 ms per robot. Ten pairs, minimum center separation and counts below illustrative 0.5 m, not collisions (no footprints or continuous-time minima) or achieved coordination.

## C13 and C16 — cross-robot learning

A new linear residual motion predictor uses only initial recorded velocities and interval duration, with constant-twist baseline. Three real robots train; robot 4 calibration only; robot 5 test only. Pooled training-only feature statistics; 60 rounds, three local full-batch gradient steps, weighted and uniform FedAvg compared with centralized matched iteration count. This is offline numerical FedAvg (new implementation), not the existing GRU or C16 server integration, private learning, network transport or physical controller. No claim of causal interventions or formal safety.

## Actual results

- Robot 1: 81877 groundtruth, 97890 velocity rows, 1470 aligned windows.
- Robot 2: 86988 groundtruth, 94826 velocity rows, 1484 aligned windows.
- Robot 3: 89106 groundtruth, 97351 velocity rows, 1481 aligned windows.
- Robot 4: 91537 groundtruth, 100012 velocity rows, 1430 aligned windows.
- Robot 5: 85606 groundtruth, 100726 velocity rows, 1482 aligned windows.
- constant_twist: translation RMSE 0.022477 m; heading RMSE 0.128792 rad.
- centralized: translation RMSE 0.021170 m; heading RMSE 0.093433 rad.
- weighted_fedavg: translation RMSE 0.021179 m; heading RMSE 0.093450 rad.
- uniform_fedavg: translation RMSE 0.021187 m; heading RMSE 0.093455 rad.
- Constant-twist test coverage at nominal 95%: 97.03%.
- Synchronized timestamps: 1496; minimum sampled center separation 0.3327 m.

Preserve all negative results and distinguish actual input provenance from method maturity. No newly controlled robot trials. One shared site/session, no independent site transfer. The fixed nominal 1-second horizon uses measured interval duration for evaluation; not a deployable forecast without known target timing. Groundtruth poses supply initial orientation for local-frame targets, not a sensor-free estimator.

---

## Navigation

- [DynNav project root](../../README.md)
