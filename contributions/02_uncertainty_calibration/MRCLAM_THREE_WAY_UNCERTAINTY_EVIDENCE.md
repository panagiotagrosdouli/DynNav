# C02 — Three-way physical-robot uncertainty calibration

Executed on ten complete pinned MR.CLAM reference pose and odometry files. Five cyclic folds, distinct training (3), calibration (1), test (1) robots. Fixed and learned heteroscedastic isotropic Gaussian radial uncertainty around a constant-twist forecast, evaluated at 1 and 3 s. Full coverage, sharpness, NLL, weights and fold counts retained. Actual reference poses and encoder odometry; predictions are offline and initial reference pose is assumed known. Shared session and repeated folds; no finite-sample coverage guarantee or calibrated sensor covariance. Independent log-linear baseline, not original PyTorch network. License and original archive equality pending; standalone Node CLI and full CI not independently run.

| Horizon | Test windows | Fixed 95% calibrated coverage / mean radius (m) | Learned 95% calibrated coverage / mean radius (m) |
|---|---:|---:|---:|
| 1 s | 7351 | 94.72% / 0.06727 | 95.17% / 0.03890 |
| 3 s | 2428 | 94.15% / 0.19798 | 94.52% / 0.12971 |

Replay: `node contributions/02_uncertainty_calibration/experiments/eval_mrclam_three_way_uncertainty.mjs contributions/02_uncertainty_calibration/results/mrclam_three_way_uncertainty.json /path/to/UTIAS-practice`.
