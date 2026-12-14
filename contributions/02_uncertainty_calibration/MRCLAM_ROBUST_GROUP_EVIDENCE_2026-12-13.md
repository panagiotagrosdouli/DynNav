# C02 — Recorded MR.CLAM robust group calibration (2026-12-13)

## Data and execution

Actual fresh execution on ten complete pinned [MR.CLAM Dataset1 mirror files](https://github.com/1988kramer/UTIAS-practice/tree/ed9ec8192b803c90aa0335b6c77850f17e5e8f4c/MRCLAM_Dataset1), 435114 reference-pose rows and 490805 recorded velocity-command rows (925919 total). Official dataset: https://asrl.utias.utoronto.ca/datasets/mrclam/ ; DOI 10.1177/0278364911398404. Source Git blob IDs and full ASCII lengths matched the existing manifest using the connector. Native replay CLI independently hashes the bytes, but was not run here. The original archive equality and mirror reuse terms remain unverified; raw data are not redistributed. The two other requested session paths were unavailable in this mirror. The actual core executed in isolated JavaScript, not a native timing or CI run.

## Protocol

Nonoverlapping nominal 1 and 3 s windows, with an oracle initial reference pose; forecast uses exactly the nominal horizon (no future endpoint timestamp as a predictor input); reference endpoint within 50 ms of that horizon and preceding command within 100 ms of the initial reference. Compared with prior replay, the altered timestamp rule changes window eligibility. Five cyclic folds per horizon: two training robots, two calibration robots, one test robot. 400 gradient steps for log-linear radial scale fitted on training-only velocity features. Both policies use identical forecast errors, model weights, training/calibration/test sets and level. Fixed versus learned, and pooled versus maximum per-calibration-robot order statistic, form a 2x2 ablation. Max-group radii cannot be smaller than pooled radii for the same fitted scale and fold. This is a conservative empirical policy, not a distribution-free guarantee on unseen robots. No test tuning, no fresh independent session, no physical intervention. The dataset was previously exposed to the project, so this is not a new independent test set. Folds and horizons reuse observations.

## Results

| Horizon (s) | Method | Nominal | Pooled coverage | Worst robot | Mean radius (cm) | Robots below target |
|---:|---|---:|---:|---:|---:|---:|
| 1 | fixed_pooled | 90% | 89.45% | 84.00% | 5.956 | 3/5 |
| 1 | fixed_pooled | 95% | 94.92% | 93.32% | 6.744 | 2/5 |
| 1 | fixed_pooled | 99% | 98.98% | 98.65% | 7.209 | 3/5 |
| 1 | fixed_max_group | 90% | 90.61% | 84.00% | 6.221 | 2/5 |
| 1 | fixed_max_group | 95% | 95.80% | 94.49% | 6.809 | 2/5 |
| 1 | fixed_max_group | 99% | 99.13% | 98.71% | 7.233 | 3/5 |
| 1 | learned_pooled | 90% | 89.58% | 86.86% | 3.625 | 4/5 |
| 1 | learned_pooled | 95% | 94.94% | 93.37% | 3.913 | 2/5 |
| 1 | learned_pooled | 99% | 98.97% | 97.63% | 7.596 | 1/5 |
| 1 | learned_max_group | 90% | 90.91% | 87.47% | 3.694 | 2/5 |
| 1 | learned_max_group | 95% | 95.93% | 93.93% | 3.960 | 1/5 |
| 1 | learned_max_group | 99% | 99.31% | 97.98% | 9.316 | 1/5 |
| 3 | fixed_pooled | 90% | 89.74% | 83.85% | 17.976 | 3/5 |
| 3 | fixed_pooled | 95% | 94.89% | 91.10% | 19.909 | 2/5 |
| 3 | fixed_pooled | 99% | 99.05% | 97.93% | 21.548 | 2/5 |
| 3 | fixed_max_group | 90% | 91.02% | 84.27% | 18.432 | 3/5 |
| 3 | fixed_max_group | 95% | 95.43% | 91.93% | 20.085 | 2/5 |
| 3 | fixed_max_group | 99% | 99.30% | 98.34% | 21.600 | 1/5 |
| 3 | learned_pooled | 90% | 89.82% | 84.89% | 11.591 | 3/5 |
| 3 | learned_pooled | 95% | 94.97% | 92.77% | 12.654 | 3/5 |
| 3 | learned_pooled | 99% | 98.89% | 98.30% | 21.287 | 4/5 |
| 3 | learned_max_group | 90% | 91.10% | 85.92% | 11.876 | 2/5 |
| 3 | learned_max_group | 95% | 96.21% | 92.98% | 14.127 | 2/5 |
| 3 | learned_max_group | 99% | 99.46% | 98.30% | 25.177 | 1/5 |

At nominal 95%, learned max-group coverage rises from 94.94% to 95.93% at 1 s and 94.97% to 96.21% at 3 s, compared to learned pooled calibration. Worst robot coverage remains below nominal (93.93% and 92.98%). Learned max-group is sharper than fixed max-group at 95%, but has a lower worst-robot coverage at 1 s and larger average radius at 99% at both horizons. Not uniformly dominant; no statistical independence claimed. 7,349 and 2,427 evaluation windows, 10 fitted folds, 24 aggregate cells and 120 fold/level/method cells.

## Replay

From the repository root, with the exact source files at their manifest paths:

```bash
node contributions/02_uncertainty_calibration/experiments/eval_mrclam_robust_group.mjs /path/to/UTIAS-practice /tmp/c02-robust-results.json
```

The CLI outputs the horizon result array, which corresponds to the `results` field of the retained report. [Complete numerical evidence](results/mrclam_robust_group_2026-12-13.json).

Next: independent session/site evaluation using frozen model and policies; validate delayed feedback and pose covariance; native CLI and CI. This experiment evaluates offline forecast error radii around a known initial pose, not a live estimator or safety guarantee.
