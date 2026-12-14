# C02 — MR.CLAM source replay verification (2026-12-10)

The five C02 files from draft PR #325 were isolated on top of current main (C01 changes already merged). No C01 files changed.

All ten pinned preprocessed source files from [1988kramer/UTIAS-practice](https://github.com/1988kramer/UTIAS-practice/tree/ed9ec8192b803c90aa0335b6c77850f17e5e8f4c/MRCLAM_Dataset1) were retrieved again in a separate JavaScript execution. Git-reported blob IDs and full ASCII lengths matched the existing manifest. Each file was parsed, checked for finite columns and nondecreasing timestamps, and used to reconstruct causal constant-twist forecast residuals. The same 400-step log-linear training, disjoint robot fit/calibration/test folds, and order-statistic calibration were re-executed at both horizons. Every numerical value in the retained results (770 comparisons, including weights, losses, NLL, calibration multipliers, coverage and radii) matched exactly (maximum absolute difference 0 in this execution). This is a separate execution of the same algorithm, not an independent laboratory replication or a standalone Node CLI run.

| Robot | Reference rows | Odometry rows | 1 s windows | 3 s windows | Learned calibrated nominal 95%, 1 s | Learned calibrated nominal 95%, 3 s |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 81877 | 97890 | 1471 | 484 | 96.19% | 95.25% |
| 2 | 86988 | 94826 | 1484 | 492 | 93.67% | 90.24% |
| 3 | 89106 | 97351 | 1481 | 491 | 97.30% | 98.57% |
| 4 | 91537 | 100012 | 1433 | 470 | 91.97% | 91.70% |
| 5 | 85606 | 100726 | 1482 | 491 | 96.63% | 96.74% |

Total test windows: 7351 (1 s), 2428 (3 s). Pooled learned calibrated coverage is 95.17% and 94.52% respectively. The individual-robot undercoverage is retained. The source observations are real but forecasts are offline, given a known initial reference pose. Data reuse across folds and horizons and the shared recording session preclude interpreting pooled windows as independent trials or claiming distribution-free coverage. Original PyTorch network, independent recording sessions, source archive equality/terms, live sensor covariance and physical intervention remain unverified. No raw third-party data redistributed.

See [full results](results/mrclam_three_way_uncertainty.json) and [experiment protocol](MRCLAM_THREE_WAY_UNCERTAINTY_EVIDENCE.md).
