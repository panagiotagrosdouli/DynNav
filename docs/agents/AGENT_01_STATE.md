# Agent 01 execution state — 2026-12-16

## Isolation

- Starting main commit: d30311f9627a68a01fcbfdcab26ecbe8fc26f185.
- Branch: ultimate/agent-01-scientific-core. No main merge, force push, changes to other agents' state files, shared CI/ROS infrastructure, or C08–C27 implementations.
- Local workspace: isolated selected-file mirror. Direct git ls-remote failed DNS resolution; full checkout unavailable. GitHub connector read/write succeeded. All six locally tested source/test blobs match the remote branch byte-for-byte; the experiment script blob also matches.
- Scope: first implementation tranche, not exhaustive audit or completion of all C00–C07.

## Actual changes and evidence

- C00: dynnav/recovery_policy_reference.py, exact fixed-path/adaptive/clairvoyant values for static correlated finite hidden worlds and directed integer budgets; tests/test_recovery_policy_reference.py. This is additive, not a replacement of history-conditioned closure oracles.
- Protocol committed before execution (33bd6b32a96881408f0a7368f400a8c5232d5ed0): dynnav/experiments/budgeted_recovery_protocol.py. Executed 1200 paired cases, 240 seeds, three graph families, five budgets. Raw CSV retained in session; deterministic script reproduces SHA-256 062265956cbc1fed5db500d098d7d6f68a6b54347602e0dd047ff435506d8cea. Repeat produced byte-identical CSV. Summary: paper/dynnav_r/agent01_evidence/budgeted_recovery_summary.json. Bottleneck effect is small and interval includes zero; no exclusion. Timing is descriptive and no physical trials.
- C03: spatial_belief_planner.py and test_spatial_belief_planner.py under C03; retain original constant-noise baseline. Pareto labels, spatial additive covariance trace. 300 exhaustive reference comparisons.
- C01: ergo_optimal.py cache invalidation on callable identity or explicit predictor_version; two regression tests under C01. Existing native benchmarks report no demonstrated speedup; do not overwrite negative findings.
- Paper: AGENT01_REFERENCE_EXTENSIONS.md with assumptions, induction proof, dominance proof, counterexamples and complexity. main.tex clarifies connectivity vs policy; historical numerical claims and bibliography unchanged. Existing paper build and numerical preflight requested through PR; no successful compile claimed yet.

## Executed commands and results (selected-file mirror, Python 3.13.5, NumPy 2.3.5)

- python -m unittest discover -s tests -p test_recovery_policy_reference.py -v : 5 PASS (400 policy-tree comparisons, 80 seeds x 5 budgets).
- python -m unittest discover -s contributions/03_belief_risk_planning/tests -p test_spatial_belief_planner.py -v : 4 PASS (100 seeds x 3 weights).
- python -m unittest discover -s contributions/01_learned_astar/tests -p test_predictor_cache_identity.py -v : 2 PASS.
- python -m pytest -q tests/test_recovery_policy_reference.py contributions/03_belief_risk_planning/tests/test_spatial_belief_planner.py contributions/01_learned_astar/tests/test_predictor_cache_identity.py : 11 passed in 0.15 s.
- python -m compileall -q dynnav tests contributions : exit 0.
- python -m dynnav.experiments.budgeted_recovery_protocol --out <directory> : exit 0 twice; cmp of both CSV files exit 0. No simulated rollout or hardware measurements claimed.
- Full repository suite, manuscript PDF build, and external data replay not executed locally due checkout blocker.

## Audit findings / next executable tasks

- C00: existing exact_finite_horizon_belief_policy root expands a first action even at horizon zero; finite-config validation and rounded belief keys warrant a separate regression pass. Static topology reference currently does not model within-return changes, delayed/noisy observations, or hazard arming during recovery. Connect actual history-to-posterior model and add dynamic transition oracle before claiming broader POMDP results.
- C01: retained paired native benchmark median learned latency +4.5185/+9.1795 us and zero median expansion improvement. Profile inference, queue, preprocessing and cold/warm costs separately. Independent holdout and power assessment pending.
- C02: reviewed scalar calibration code: median abs(error)/sigma and absolute-error ECE are not Gaussian NLL or multivariate covariance calibration. Add independent-ground-truth aligned ATE/RPE, NEES/NLL with SPD validation and split-fit/test protocol. No claim of independent data acquisition.
- C03: homogeneous trace objective is strictly increasing with path length, regardless of spatial hazard; new spatial reference fixes the expressiveness issue under declared assumptions. Calibrated noise maps, dynamic obstacle labels, sensor update and physical validation absent.
- C04: reviewed returnability map: normalized score is not a probability (farthest reachable and unreachable may both score zero); explicit directed/budgeted recoverability and 8-connectivity corner semantics require follow-up. Matched outbound-return logs needed.
- C05: reviewed finite-state controller. Invalid risk already fails closed; step-count semantics and safe-stop physical braking remain separate gates. Do not equate state transitions with braking distance or safety certification.
- C06: resource classifier treats via_recharge/via_relay flags as feasibility overrides; physical segment feasibility and co-recorded battery/RSSI are unverified. Issue #291 remains an acquisition blocker.
- C07: soft multiplicative NBV bonuses do not impose minimum returnability; a high information score may still select zero returnability. Add explicitly gated baseline, test independent view sensing/entropy and compare without reusing observed results as a holdout.
- Canonical manuscript numerical and bibliographic audits reviewed; full citation full-text verification, page limit, new preflight, and power analysis remain open. No universal superiority or first-of-kind claim.

## Agent 03 coordination contract

- No changes required to shared ROS or CI in this tranche. C00 recovery API returns rational policy values and an indexed first attempt, not a velocity command or safety-certified path. Adapter must supply a history-conditioned world distribution and budget, and replan after observations. No direct robot actuation.
- C03 spatial trace planner is opt-in. Adapter must provide grid-aligned nonnegative trace noise with provenance and units; do not substitute occupancy or simulator truth for measured covariance. Existing Nav2 integration remains unchanged.
- C01 callers that mutate a predictor in place must pass a new predictor_version after each update. Static checkpoint identity can be used as version. Do not share a mutable cache across concurrent calls.
- Agent 03 should independently run the three test paths above and paper build on this PR head, retain CI receipts, and coordinate before integration. No automatic merge.

## Subsequent C02 implementation in the same session

- Added contributions/02_uncertainty_calibration/code/planar_gaussian_metrics.py and its matching test file. Locally executed files exactly match Git blobs 0d9b6c0e34755c491324cc1627c5048c5d181f93 and fb5d723864d58809e543c025567beab171f00069.
- Cholesky-based Gaussian scores, positive-definite validation, likelihood-optimal scalar covariance calibration, translation ATE and translation-increment RMSE. The latter is not full SE(2) RPE; alignment and real independent ground truth must be supplied externally.
- python -m pytest -q contributions/02_uncertainty_calibration/tests/test_planar_gaussian_metrics.py : 4 passed in 0.05 s.
- Combined targeted pytest across C00/C01/C02/C03: 15 passed in 0.15 s; compileall exit 0.
- Generated disjoint calibration/test checks: 2000 samples each, RNG 42/43. Alpha 3.9993799992082057; test mean NEES 7.940028744132315 -> 1.9853149102371557; NLL 5.807891438475503 -> 4.216673870436093; 95% nominal coverage 0.529 -> 0.9565. Translation ATE unchanged, 2.8178056611718834. Derivation and boundaries in AGENT01_REFERENCE_EXTENSIONS.md. Not a real data result or physical localization improvement.
- PR #515 remains draft; earlier head c6548fdd87d4eaeeb554dde5f9590523db7a41ff triggered Paper build run 49758019144 and CI run 49758019000; both were queued when inspected. New head requires checks of its own.
- No changes to shared infrastructure or C08–C27. Remaining C02 tasks: real aligned independent ground truth, session-aware inference and EKF/UKF, full SE(2) RPE. Agent 03: new metrics are offline only; use actual matched positions and covariance, never simulator truth as an online policy input.
