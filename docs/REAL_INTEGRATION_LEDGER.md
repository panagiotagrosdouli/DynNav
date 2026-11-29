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

PR #240's CPU PPO entry point has an actual retained 20-update CI run and held-out artifact; its synthetic policy did not reach the goal in 0/16 held-out trials. PR #187 and #189 contain earlier dependence-related work, including a four-topology route-selection benchmark, and must be reused before extending PR #257's joint-law oracle.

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

## Verified continuation progress (2026-11-29)

This section records evidence inspected after the initial ledger snapshot. It updates implementation status without changing the maturity of unvalidated contributions.

### Environment and checkout

- A complete local checkout was attempted with `git clone --filter=blob:none --depth=1`. It failed because this runtime could not authenticate to the private GitHub repository (`could not read Username for 'https://github.com'`). GitHub API access remains available for source and artifact review.
- Available locally: Python 3.12.14, NumPy, SciPy, Pydantic, g++. Missing: pytest, Ruff, PyTorch, torchvision, Gymnasium, CMake, colcon, ROS 2, Gazebo/GZ, and NVIDIA tooling. No full local pytest, Ruff, ROS, Gazebo, or GPU validation was possible. CPU capacity is 9 reported CPUs; memory is about 9.7 GiB with 7.3 GiB free disk at inspection.
- This is an observed tool/runtime inventory, not a claim that project dependencies were installed or tests passed. The local environment did not permit a full dependency installation and checkout in this session.

### C21 PPO evidence recovered from PR #240

- The GitHub Actions CPU-learning job for run `43419353058` executed `experiments/train_ppo_cpu.py --updates 20 --eval-seeds 16` on CPU with PyTorch `2.15.0+cpu`; it uploaded artifact `14033043558` (`c21-actual-gradient-training`, SHA-256 `8811270b366e7ab668e3fde46532a84a9d796dee4dd47c323462be307dfdeca6`).
- The artifact manifest identifies source revision `15beeb1706919978fbb23697b9248941097950a1`, training seed 42, held-out evaluation seeds 1000–1015, 20 optimizer updates, checkpoint SHA-256 `b36918df0d37fa548157360416739ef9037726e889fbb38c12804dbe4f94ba04`, and PPO source SHA-256 `5036ca5761737d55fec0e40b43ac84c91cb45d6824f5b878ef819d65b5619abe`.
- In the synthetic 2D toy environment, initial and trained policies each reached the goal in 0/16 held-out episodes. Mean return changed from 0.3700 to 0.4998. The separately reported greedy baseline reached the goal in 16/16 episodes but accumulated 46 collision steps and mean return -8.8074. These results show executed gradient updates and a retained evaluation, but no demonstrated PPO navigation efficacy; the reward/goal/collision outcomes need investigation.
- The historical 20-row training log records optimizer losses, but each 128-step rollout ended before the environment's 200-step episode limit. Its episode reward/length/count fields are zero and are not useful learning-curve statistics. On PR #240, C21 was subsequently changed to write null completed-episode means and separate partial-rollout reward/length fields; a regression test and one-step local smoke check were added. Full pytest and a regenerated training artifact remain pending.
- This is CI-run synthetic training, not real-map, ROS, Gazebo, or physical-robot evidence.

### C22 curriculum status and failure

- PR #240's actual PPO-backed curriculum unit test executes a small two-episode run, checks policy updates and deterministic repeatability. It is a regression check, not the requested matched-budget curriculum-versus-conventional held-out experiment.
- The C22 evaluator CI run fails because its strategy list invokes `REVERSE`, for which `CurriculumScheduler` explicitly raises `NotImplementedError`. The accompanying evaluator computes skill from a hand-specified logistic probability, so those values are not learned-agent results. Do not use them as training curves.
- PR #240 now contains a real C21 PPO runner for adaptive curriculum versus fixed hardest-stage training, matched at 4,096 environment steps per condition and seed, with three training seeds and eight held-out seeds per model. The workflow retains checkpoints, training/evaluation rows and hashes. The updated code has not executed in this runtime: PyTorch is absent locally and no workflow runs were returned for the latest PR #240 head. Reverse curriculum remains unimplemented; the synthetic proxy no longer invokes it.
- A separate independent exploratory report is now on main from merged PR #258. It records 5,120 steps per run, three training seeds per strategy, and 32 common evaluation seeds: fixed PPO reached 34/96 goals, curriculum PPO 16/96, while the collision-zone step proxy was 158 versus 31. The source used a separate probe with different reward and optimizer settings, not the PR #240 training code. This result is descriptive and supports no curriculum superiority or safety claim.

### Real-data adapter and joint returnability reconciliation

- PR #256's Dingo work is now at head `d7abfc6b0372366b2aa813e97c8d5202d9d4331b`. The typed model preserves bag-record time separately from sensor-header time and retains LaserScan ranges, intensities, and per-scan angle/range/timing fields. License metadata records CC-BY-NC-SA 4.0. Local syntax compilation and a synthetic-reader adapter smoke check passed; the extension has not been replayed against the official bag. The earlier 2,328 odometry / 2,400 scan counts and 21 passing tests predate this payload extension. Current Dingo workflow run `46285910268` failed before any visible job steps, with no runner or logs.
- Recent PR #256, #257 and #258 workflow jobs returned failure states with no runner name, no executed steps, and no logs. This indicates the failure occurred before any observed test step; its infrastructure cause is not established. It is separate from the content-specific C22 failure above.
- PR #189 already supplies a frozen synthetic G1 V2 benchmark with four topology families, including `fork_serial_vs_parallel`, a short serial-risk route and longer route with hazards on alternate return branches. Its comparison includes shortest, independence-assuming, dependence-robust and true-joint-oracle planners, with matched latent outcomes and a mandatory serial sign-reversal control. Reuse and reconcile this work; do not create a second topology/dependence benchmark.
- The retained #189 run (`36105629428`, workflow conclusion success) produced 1,300 rows across four topologies, four dependence laws where applicable, five weights, five repetitions and 2,000 trials per record. Its artifact `g1-v2-heldout-evidence` is SHA-256 `521997ee22b74a9944e98b257c5280067e94c24ffd31ea7d95eb08b5aeb96500`. In `fork_serial_vs_parallel`, the true-joint oracle selected path length 8 at weight 0 and length 10 at weights 2–12 under independent and partial-mixture laws. Under independent dependence, measured failure was 74.79% for the length-8 route and 24.03% for length 10; predicted return was 0.25 and 0.75. Under partial mixture, failure was 63.63% and 39.36%; predicted return was 0.375 and 0.625. Under common-cause dependence the oracle selected length 10 at weights 8 and 12 but failure remained 49.17%, equal to the length-8 route. These are controlled synthetic mechanism results; the common-cause tie/negative result is retained. The run's separate CI workflow failed, so this artifact establishes benchmark execution, not a green full CI suite.
- PR #257 adds immutable joint distributions and validates the original full distribution before active-hazard projection. Its planner integration test uses start=goal and does not establish a nontrivial route-choice change. Reconcile its oracle with #189's existing route-selection protocol and carry the latter's retained counterexample into any joint-oracle follow-up. The oracle receives the true joint law and remains an upper-information reference, not an implementable unknown-dependence planner.

### Other recovered PR evidence

- PR #215 reports a negative C01 result on a real occupancy map: across eight map-valid A* queries and five paired tasks, the saved learned heuristic expanded more nodes than Manhattan (mean 14,740.8 / 15,082.2 versus 12,648.8); reported planning times were about 976 / 1,010 ms versus 59 ms. Treat it as a real-map evaluation and a negative result, not evidence for learned-heuristic benefit.
- PR #214 contains LILocBench source-data audits for original bag topics, clocks, TF, ground truth and static path/map resources. This is recorded-data provenance work, not live robot execution. Continue to pin source bytes and license terms before adapter expansion.
- PR #240's C01–C26 workflow artifacts report 24 contribution smoke checks passed, C01 skipped for an optional dependency, and C22 failed; the exhaustive C02–C26 suite also failed at C22. These are bounded software checks, not evidence that all 26 directions are experimentally complete.

### Current execution state

No fresh model training, full repository test run, ROS/Gazebo run, distributed multi-process run, or hardware experiment was executed in this runtime. PR #258 was merged upstream and carries the independent exploratory training report; code changes described here remain on PR #240 and #256 branches. Next steps are to recover a complete authenticated checkout or functioning runner, execute the PR #240 C22 experiment, and replay the Dingo payload extension against verified source bytes.

## Current blockers

At this update, a full local checkout remains blocked by private-repository authentication; pytest, Ruff, PyTorch, ROS 2, Gazebo, colcon and GPU tooling are also absent. PR #256 workflow run `46285910268` failed without an assigned runner, steps or available logs. No Actions runs were returned for PR #240 head `f9db19b266a7b6efaa1ef4e379f24e577b0a148d`; its only combined status was a Vercel build-rate-limit failure. Root causes are not established. The independent exploratory CPU report and local smoke checks do not replace full repository validation, exact-code C22 training, data replay or hardware efficacy evidence. Physical testing requires available equipment, commissioning and operator approval. No paid compute or external services are authorized by this ledger.

## Local CPU training evidence — 2026-11-29

The [independent C21/C22 evidence report](C21_C22_LOCAL_TRAINING_EVIDENCE_2026-11-29.md) records two exploratory CPU training probes outside a repository checkout. In the second probe, fixed PPO achieved 34/96 held-out goal successes and curriculum PPO 16/96; the curriculum had fewer collision-zone proxy steps (31 versus 158) but lower mission success. These runs used a separate probe implementation and changed both reward and optimizer from the first probe. Original archives, raw CSVs and checkpoints remain pending transfer to the repository. Do not treat this report as PR #240 reproduction, CI validation, physical collision measurement, or evidence of superiority.
