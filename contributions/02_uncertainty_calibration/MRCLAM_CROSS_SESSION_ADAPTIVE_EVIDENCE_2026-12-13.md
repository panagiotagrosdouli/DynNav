# C02 — Cross-session calibration with delayed feedback (2026-12-13)

## Data provenance and scope

Fresh actual execution on four complete text files from [pinned third-party MR.CLAM mirror](https://github.com/ChengeYang/Probabilistic-Robotics-Algorithms/tree/b597045a9dd86bbb93799607691d7cc3f4e7d8b8), described by its README as Robot 3 from Dataset4 and Dataset9. Official dataset: https://asrl.utias.utoronto.ca/datasets/mrclam/ ; DOI 10.1177/0278364911398404. Dataset4: 87,676 reference and 95,818 odometry rows; Dataset9: 125,925 reference and 11,524 odometry rows; total 320,943 recorded rows. The connector blob IDs and full ASCII lengths matched manifest. No third-party data redistributed. The original archive equality, reuse terms and physical robot identity are not independently verified. Mirror Dataset9 covers about 1387 seconds, versus the official nominal 2100-second session, so this is not the complete official Dataset9. See source diagnostics.

## Frozen protocol

Weights, normalization and initial calibration factors fixed from merged #368 Dataset1 fold with train robots 1/2, calibration robots 4/5, test robot 3. No new fitting or selection on the evaluation sessions. Same nominal 1/3 s constant-twist forecast, oracle initial reference pose, timestamp gates from #368 (preceding command within 100 ms, endpoint tolerance 50 ms). Five policies: fixed max-group, learned pooled, learned max-group, learned rolling-128 normalized-score order statistic with 5 or 30 seconds additional label delay. Adaptive starts from frozen robust and reverts to it until at least 32 past scores and a finite order statistic are available. Each score is usable only at its recorded endpoint time plus delay, at or before prediction time. No labels from future windows are used. Tested 24 future-residual mutation checks (2 sessions x 2 horizons x 3 levels x 2 delays); all prefix radii unchanged. These are exploratory retrospective evaluations, not preregistered or live trials. Recorded reference feedback assumed available after delay, not established on deployed robot.

## Results

| Session | Horizon s | Policy | Nominal | n | Coverage | Mean radius cm | P95 radius cm |
|---:|---:|---|---:|---:|---:|---:|---:|
| 4 | 1 | fixed | 90% | 1376 | 95.20% | 5.64 | 5.64 |
| 4 | 1 | pooled | 90% | 1376 | 92.81% | 2.64 | 6.48 |
| 4 | 1 | robust | 90% | 1376 | 94.40% | 2.75 | 6.74 |
| 4 | 1 | adaptive 5s | 90% | 1376 | 90.19% | 2.43 | 7.03 |
| 4 | 1 | adaptive 30s | 90% | 1376 | 90.63% | 2.41 | 6.92 |
| 4 | 1 | fixed | 95% | 1376 | 97.67% | 6.74 | 6.74 |
| 4 | 1 | pooled | 95% | 1376 | 96.08% | 2.90 | 7.12 |
| 4 | 1 | robust | 95% | 1376 | 97.24% | 2.95 | 7.24 |
| 4 | 1 | adaptive 5s | 95% | 1376 | 95.20% | 2.86 | 8.27 |
| 4 | 1 | adaptive 30s | 95% | 1376 | 94.69% | 2.83 | 7.76 |
| 4 | 1 | fixed | 99% | 1376 | 99.42% | 7.20 | 7.20 |
| 4 | 1 | pooled | 99% | 1376 | 99.49% | 6.95 | 17.06 |
| 4 | 1 | robust | 99% | 1376 | 99.78% | 9.50 | 23.32 |
| 4 | 1 | adaptive 5s | 99% | 1376 | 99.20% | 7.52 | 23.32 |
| 4 | 1 | adaptive 30s | 99% | 1376 | 99.20% | 7.45 | 23.67 |
| 4 | 3 | fixed | 90% | 462 | 94.16% | 17.26 | 17.26 |
| 4 | 3 | pooled | 90% | 462 | 92.64% | 9.14 | 20.26 |
| 4 | 3 | robust | 90% | 462 | 93.72% | 9.50 | 21.04 |
| 4 | 3 | adaptive 5s | 90% | 462 | 91.77% | 8.92 | 21.36 |
| 4 | 3 | adaptive 30s | 90% | 462 | 91.77% | 8.94 | 21.36 |
| 4 | 3 | fixed | 95% | 462 | 96.75% | 19.56 | 19.56 |
| 4 | 3 | pooled | 95% | 462 | 95.67% | 10.57 | 23.41 |
| 4 | 3 | robust | 95% | 462 | 96.75% | 12.88 | 28.53 |
| 4 | 3 | adaptive 5s | 95% | 462 | 96.32% | 11.43 | 28.66 |
| 4 | 3 | adaptive 30s | 95% | 462 | 96.32% | 11.53 | 28.66 |
| 4 | 3 | fixed | 99% | 462 | 99.35% | 21.58 | 21.58 |
| 4 | 3 | pooled | 99% | 462 | 99.35% | 19.67 | 43.58 |
| 4 | 3 | robust | 99% | 462 | 99.35% | 23.12 | 51.22 |
| 4 | 3 | adaptive 5s | 99% | 462 | 99.57% | 29.16 | 84.28 |
| 4 | 3 | adaptive 30s | 99% | 462 | 99.57% | 28.60 | 73.78 |
| 9 | 1 | fixed | 90% | 1138 | 86.56% | 5.64 | 5.64 |
| 9 | 1 | pooled | 90% | 1138 | 7.82% | 1.12 | 6.48 |
| 9 | 1 | robust | 90% | 1138 | 7.82% | 1.17 | 6.74 |
| 9 | 1 | adaptive 5s | 90% | 1138 | 84.45% | 46.30 | 304.03 |
| 9 | 1 | adaptive 30s | 90% | 1138 | 80.05% | 44.61 | 304.03 |
| 9 | 1 | fixed | 95% | 1138 | 89.02% | 6.74 | 6.74 |
| 9 | 1 | pooled | 95% | 1138 | 7.82% | 1.23 | 7.12 |
| 9 | 1 | robust | 95% | 1138 | 7.82% | 1.26 | 7.24 |
| 9 | 1 | adaptive 5s | 95% | 1138 | 91.48% | 50.71 | 317.81 |
| 9 | 1 | adaptive 30s | 95% | 1138 | 87.26% | 48.90 | 317.81 |
| 9 | 1 | fixed | 99% | 1138 | 89.54% | 7.20 | 7.20 |
| 9 | 1 | pooled | 99% | 1138 | 26.63% | 2.96 | 17.06 |
| 9 | 1 | robust | 99% | 1138 | 31.63% | 4.04 | 23.32 |
| 9 | 1 | adaptive 5s | 99% | 1138 | 94.90% | 61.45 | 333.87 |
| 9 | 1 | adaptive 30s | 99% | 1138 | 92.71% | 61.20 | 333.87 |
| 9 | 3 | fixed | 90% | 371 | 63.88% | 17.26 | 17.26 |
| 9 | 3 | pooled | 90% | 371 | 7.01% | 3.89 | 20.26 |
| 9 | 3 | robust | 90% | 371 | 7.01% | 4.04 | 21.04 |
| 9 | 3 | adaptive 5s | 90% | 371 | 84.91% | 179.66 | 939.12 |
| 9 | 3 | adaptive 30s | 90% | 371 | 83.29% | 173.61 | 938.75 |
| 9 | 3 | fixed | 95% | 371 | 66.58% | 19.56 | 19.56 |
| 9 | 3 | pooled | 95% | 371 | 7.28% | 4.50 | 23.41 |
| 9 | 3 | robust | 95% | 371 | 7.55% | 5.48 | 28.53 |
| 9 | 3 | adaptive 5s | 95% | 371 | 90.30% | 207.65 | 978.00 |
| 9 | 3 | adaptive 30s | 95% | 371 | 87.33% | 198.24 | 978.00 |
| 9 | 3 | fixed | 99% | 371 | 68.73% | 21.58 | 21.58 |
| 9 | 3 | pooled | 99% | 371 | 8.63% | 8.37 | 43.58 |
| 9 | 3 | robust | 99% | 371 | 9.97% | 9.84 | 51.22 |
| 9 | 3 | adaptive 5s | 99% | 371 | 76.82% | 233.46 | 1021.96 |
| 9 | 3 | adaptive 30s | 99% | 371 | 75.20% | 225.06 | 1021.96 |

Accepted 1376/1386 and 462/462 windows at Dataset4, 1138/1386 and 371/462 at Dataset9. Total 3347 accepted horizon-window observations (horizons overlap). 60 aggregate conditions, 50,205 method/level/window evaluations, not independent samples. At nominal 95%, Dataset4 static learned robust coverage 97.24% / 96.75% at 1/3 s. Dataset9 7.82% / 7.55%; 5s rolling adaptation restores 91.48% / 90.30% but mean radii grow to 50.71 / 207.65 cm and P95 to 317.81 / 978.00 cm. Thus adaptive recalibration is not a solution to a badly misspecified scale by itself. 30s delay further degrades Dataset9 coverage. Dataset9 odometry median interval is 120 ms vs 10 ms in Dataset4, GT gap up to 7.53 s, and velocity distributions differ. Source completeness, stream matching, command semantics and timestamp gate sensitivity must be checked before interpreting the failure as a pure environmental distribution shift. No tuning on this diagnostic is represented as independent test evidence.

## Replay

`node contributions/02_uncertainty_calibration/experiments/eval_mrclam_cross_session_adaptive.mjs /path/to/Probabilistic-Robotics-Algorithms`

CLI checks SHA-1 Git blob IDs for frozen model and source bytes, emits result array and mutation-check count. Actual execution here was in isolated JS; native CLI and CI not independently run. [Full results](results/mrclam_cross_session_adaptive_2026-12-13.json) and [source diagnostics](results/mrclam_cross_session_source_diagnostics.json). Next: independently verify official archives, distinguish sparse odometry/cadence from shift, develop bounded fail-closed reliability monitor and evaluate on an untouched session with explicit abstention metrics. No distribution-free conditional coverage guarantee, live pose covariance or safety guarantee.
