# C02 — Robot-stratified calibration audit (2026-12-13)

Retrospective audit of the existing MR.CLAM Dataset1 three-way fold summaries, source blob `6f86c0156688b657f0917fd693f5a0c397e2018b`. Five cyclic 3/1/1 robot partitions, one shared recording session, two horizons. No new raw-data run. Audit function executed on archived JSON in an isolated JS runtime; partition-leakage and invalid-count mutations rejected. Standalone Node CLI and full CI not independently executed.

| Horizon | Method | Nominal | Pooled | Worst robot | Mean radius (m) | Robots below nominal |
|---|---|---|---|---|---|---|
| 1 s | Fixed | 95% | 94.72% | 92.60% | 0.06727 | 3/5 |
| 1 s | Learned | 95% | 95.17% | 91.97% | 0.03890 | 2/5 |
| 3 s | Fixed | 95% | 94.15% | 90.08% | 0.19798 | 3/5 |
| 3 s | Learned | 95% | 94.52% | 90.24% | 0.12971 | 2/5 |

Learned mean radius is smaller at 95%, but not uniformly at 99%: 1 s 0.07820 vs fixed 0.07215 m; 3 s 0.22175 vs fixed 0.21560 m. Pooled calibration does not imply per-robot calibration. All comparisons are descriptive and share dependent observations; no statistical independence, guarantee, or new deployment claim. Full 90/95/99% pooled, macro, worst-robot and per-robot counts in `results/mrclam_robot_coverage_audit.json`.

Replay from repository root: `node contributions/02_uncertainty_calibration/experiments/audit_mrclam_robot_coverage.mjs`.

## Next validation gate (proposed, not executed)

Freeze the predictor and scale models before evaluation. Use distinct recording sessions for training, calibration and final test; pin original data provenance and validate time alignment and extrinsics. Compare fixed, learned, and causal adaptive calibration on identical forecasts and delayed labels; record abstention and label availability, coverage at 90/95/99%, worst-session and worst-robot coverage, mean and upper-tail radius, and latency. Treat session-level dependence explicitly; do not infer split-conformal guarantees without the relevant exchangeability assumptions. Distinguish forecast error radii from deployed pose covariance. No test-set tuning.
