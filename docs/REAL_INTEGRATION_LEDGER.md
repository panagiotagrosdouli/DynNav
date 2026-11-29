# DynNav Research-to-Reality integration ledger

Snapshot: 2026-11-29. Baseline main: `abf552e6ab1677f638bae1686ce231171945889f`.

This is a prospective integration ledger, not a new experimental result. The registry and existing contribution evidence reports remain authoritative for current implementation maturity. Pending PRs are candidates, not merged features. Never equate real software execution, recorded observations, simulation, model training, and physical robot execution.

## Dependency and validation matrix

| ID | Next executable validation | Required evidence / gate |
|---|---|---|
| C01 | Reconcile PR #215 and existing learned A*; evaluate on disjoint real map groups | Dijkstra reference, cost gap, expansion counts, training hashes |
| C02 | Reuse typed Dingo inputs where compatible; calibrate on independently labeled sequences | Explicit frame/time alignment, coverage and held-out errors |
| C03 | Replay sensor-derived belief maps and compare risk budgets | Calibrated risk or explicitly labeled proxy, paired paths |
| C04 | Reconcile #222, #187, #189, #195, #257 | Exact dependence oracle, nontrivial planner choice, controlled topology interventions |
| C05 | Connect validated observation and watchdog contracts | ROS supervisor traces, missing/stale data cases, stop latency |
| C06 | Evaluate existing odometry resource proxies; acquire electrical and network measurements | Measured joules and link telemetry separately from proxies |
| C07 | Reconcile both C07 directories; replay real partial maps | Coverage, information gain, recoverability, closed-loop simulation |
| C08 | Evaluate existing defensive detectors on recorded normal data and isolated labeled faults | False alarm rate, detection delay, explicit injected-fault label |
| C09 | Execute namespaced agents in separate ROS processes | Transport logs, collisions, deadlocks, coordination latency |
| C10 | Validate structured commands and human-zone constraints | Consented/licensed human-motion data; approval before participant trials |
| C11 | Run a real VLM on held-out licensed images | Model version, grounding labels, invalid-goal rejection |
| C12 | Train and evaluate genuine diffusion predictor | Actual optimizer steps, checkpoint, held-out occupancy and calibration |
| C13 | Train action-conditioned dynamics if action data exists | Sequence split, baseline rollouts, error vs horizon |
| C14 | Reconcile #233; test explicitly defined causal interventions | Paired interventions; observational proxies not identified causal effects |
| C15 | Decode actual event-camera recordings; review #240 | Sensor provenance, matched timing, measured throughput |
| C16 | Train separate client processes and aggregate weights | Non-IID split, actual updates, communication cost |
| C17 | Construct semantic graphs from calibrated real observations | Labeled connectivity, geometry and semantic evaluation |
| C18 | Review existing CBF and #240 | Mathematical assumptions, feasibility, independent numerical verification |
| C19 | Reconcile #239; run real approved LLM inference | Structured outputs, rejection tests, no direct actuation |
| C20 | Reconcile #240; explain actual logged failures | Artifact-grounded explanations and independent cause labels |
| C21 | Recover actual gradient-training code from #240 | Run CPU training, retain checkpoint, compare frozen held-out policies |
| C22 | Recover curriculum training from #240 | Matched environment-step budgets and multiple training seeds |
| C23 | Prepare calibrated real RGB sequence and train actual 3DGS | Held-out rendering and geometry error, checkpoint |
| C24 | Train actual NeRF and estimate uncertainty | Held-out views, uncertainty/error calibration, geometry limits |
| C25 | Run authorized isolated defensive fault tests | Detection and recovery outcomes; no external systems |
| C26 | Execute consensus across separate processes | Actual transport, fault model, agreement and convergence |

## Pending integration queue

All 25 open PRs at snapshot are listed here to prevent redundant development. Review exact head SHAs, diffs, CI, retained evidence and overlap before cherry-picking or merging. Do not merge by numerical order.

| PR | Review target |
|---|---|
| #252 | Inventory baseline and evidence classification |
| #256 | Dingo timestamps, provenance and license |
| #257 | Joint distribution validation before projection, immutability, downstream consumer compatibility |
| #187, #189, #193, #194, #195, #205 | Overlapping dependence, belief, theory, controls and falsification research |
| #213, #215, #222, #233, #239, #240 | Recover contribution-level improvements and learning code |
| #214 | Real dataset provenance and overlap with newer main |
| #242, #248 | Dashboard and canonical catalog; check page-number conflicts |
| #243, #208, #199 | CI, dependency and documentation changes; verify against current main |
| #172, #176, #177, #180 | Historical evidence and Gazebo changes; check whether superseded |

PR #240 includes a CPU PPO training entry point and gradient tests. Code presence is verified from its diff; successful training and scientific performance are not verified here. PR #187 and #189 include earlier dependence-related work that must be reconciled before adding duplicate correlated-hazard infrastructure.

## Acceptance and execution order

1. Establish clean checkout at pinned SHA; run real pytest, Ruff and build checks.
2. Recover compatible existing changes in small reviewable commits; retain negative results and avoid bulk merges.
3. Run hash-pinned recorded-data validation, checking license, frames, clocks and missing modalities.
4. Run C21 and C22 actual CPU training first; retain training logs, weights and held-out results. Audit seed separation and policy evaluation.
5. Run contribution-specific real-data experiments and actual model inference; scale training within approved resources.
6. Reconcile correlated and belief-conditioned planners; require independent known-answer and nontrivial route-selection tests.
7. Run ROS/Gazebo and distributed integration, then authorized hardware experiments only when commissioned.
8. Publish evidence-backed dashboard and README updates without upgrading unsupported claims.

Every run must record Git SHA, exact command, configuration, source checksums, environment, seeds, exit status, metrics and artifact hashes. Record failures and unavailable resources explicitly. Existing synthetic studies remain valuable and must stay labeled synthetic.

## Current blockers

At the inspected snapshot, PR #252 had successful PR-triggered workflows; #256 and #257 had failed workflows with no returned execution steps in the prior inspection. Root cause remains unverified. This ledger does not resolve CI, execute training, acquire data, or demonstrate hardware efficacy. Physical testing requires available equipment, commissioning and operator approval. No paid compute or external services are authorized by this ledger.
