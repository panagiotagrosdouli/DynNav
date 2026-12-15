# C02 — cross-session error radius calibration

Predeclared after prior same-session undercoverage, before this experiment.
Use actual pinned LILocBench dynamics_0 for model scale fitting and quantile
calibration, lt_changes_0 for test. Reuse verified acquisition and common
body-frame displacement residual window function. Source numeric timestamps
within 100 ms are a pairing convention, not a clock calibration. One-second
future relative odometry vs published ground-truth displacement gives the
error target; features use only the preceding one-second odometry.
Two-second stride, chronological fit/calibration with a 1 s purge each side
of boundary; no test outcomes in fit or radius selection. Same site and
different session, not a new independent site. GT and odom reference points,
extrinsics and timestamp alignment not certified.

Compare constant calibration quantile against raw motion-scale proxy
(0.005 m + 0.05 times translational speed magnitude + 0.01 times absolute
angular speed, with dimensional coefficients), native global and four-bin
median scaling, then finite-sample quantile of normalized calibration
residuals. Nominal levels 50/90/95%, retain empirical coverage and radius
mean, magnitude ECE, every test prediction and all source counts. Unit
fixtures assert held-out labels cannot change radii. Temporally dependent
observations and distribution shift rule out conformal coverage guarantees.
Execution success is not a calibration improvement or safety certificate.
No physical DynNav trial, covariance validation or new model training claim.

[Workflow](../../.github/workflows/c02-cross-session-calibration.yml).
