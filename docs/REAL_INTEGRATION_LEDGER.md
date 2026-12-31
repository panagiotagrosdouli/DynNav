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
- The 20-row training log records optimizer losses, but each 128-step rollout ended before the environment's 200-step episode limit. Consequently the per-update episode reward/length/count fields are zero and are not useful learning-curve statistics. Preserve the raw log; improve rollout accounting before interpreting learning trends.
- This is CI-run synthetic training, not real-map, ROS, Gazebo, or physical-robot evidence.

### C22 curriculum status and failure

- PR #240's actual PPO-backed curriculum unit test executes a small two-episode run, checks policy updates and deterministic repeatability. It is a regression check, not the requested matched-budget curriculum-versus-conventional held-out experiment.
- The C22 evaluator CI run fails because its strategy list invokes `REVERSE`, for which `CurriculumScheduler` explicitly raises `NotImplementedError`. The accompanying evaluator computes skill from a hand-specified logistic probability, so those values are not learned-agent results. Do not use them as training curves.
- No matched environment-step-budget comparison or multiple-seed C22 evaluation has been recovered or executed.

### Real-data adapter and joint returnability reconciliation

- PR #256's Dingo timestamp/provenance work was continued on its branch through head `97a6ec04ab3d75529bab432f3a1eb770644e6a54`: the two Ruff B905 findings were fixed with explicit `strict=False`, and license metadata now records CC-BY-NC-SA while leaving the unspecified version explicit. A local syntax compile and focused smoke check passed for those files; no full dataset replay or test suite ran in this environment.
- Recent PR #256, #257 and #258 workflow jobs returned failure states with no runner name, no executed steps, and no logs. This indicates the failure occurred before any observed test step; its infrastructure cause is not established. It is separate from the content-specific C22 failure above.
- PR #189 already supplies a frozen synthetic G1 V2 benchmark with four topology families, including `fork_serial_vs_parallel`, a short serial-risk route and longer route with hazards on alternate return branches. Its comparison includes shortest, independence-assuming, dependence-robust and true-joint-oracle planners, with matched latent outcomes and a mandatory serial sign-reversal control. Reuse and reconcile this work; do not create a second topology/dependence benchmark.
- The retained #189 run (`36105629428`, workflow conclusion success) produced 1,300 rows across four topologies, four dependence laws where applicable, five weights, five repetitions and 2,000 trials per record. Its artifact `g1-v2-heldout-evidence` is SHA-256 `521997ee22b74a9944e98b257c5280067e94c24ffd31ea7d95eb08b5aeb96500`. In `fork_serial_vs_parallel`, the true-joint oracle selected path length 8 at weight 0 and length 10 at weights 2–12 under independent and partial-mixture laws. Under independent dependence, measured failure was 74.79% for the length-8 route and 24.03% for length 10; predicted return was 0.25 and 0.75. Under partial mixture, failure was 63.63% and 39.36%; predicted return was 0.375 and 0.625. Under common-cause dependence the oracle selected length 10 at weights 8 and 12 but failure remained 49.17%, equal to the length-8 route. These are controlled synthetic mechanism results; the common-cause tie/negative result is retained. The run's separate CI workflow failed, so this artifact establishes benchmark execution, not a green full CI suite.
- PR #257 adds immutable joint distributions and validates the original full distribution before active-hazard projection. Its planner integration test uses start=goal and does not establish a nontrivial route-choice change. Reconcile its oracle with #189's existing route-selection protocol and carry the latter's retained counterexample into any joint-oracle follow-up. The oracle receives the true joint law and remains an upper-information reference, not an implementable unknown-dependence planner.

### Other recovered PR evidence

- PR #215 reports a negative C01 result on a real occupancy map: across eight map-valid A* queries and five paired tasks, the saved learned heuristic expanded more nodes than Manhattan (mean 14,740.8 / 15,082.2 versus 12,648.8); reported planning times were about 976 / 1,010 ms versus 59 ms. Treat it as a real-map evaluation and a negative result, not evidence for learned-heuristic benefit.
- PR #214 contains LILocBench source-data audits for original bag topics, clocks, TF, ground truth and static path/map resources. This is recorded-data provenance work, not live robot execution. Continue to pin source bytes and license terms before adapter expansion.
- PR #240's C01–C26 workflow artifacts report 24 contribution smoke checks passed, C01 skipped for an optional dependency, and C22 failed; the exhaustive C02–C26 suite also failed at C22. These are bounded software checks, not evidence that all 26 directions are experimentally complete.

### Current execution state

No fresh model training, full repository test run, ROS/Gazebo run, distributed multi-process run, or hardware experiment was executed in this session. No changes were merged to `main`. Retain the historical C21 artifact and its limitations; next feasible work requires an authenticated full checkout or equivalent reproducible runner, then repair C22 evaluator semantics before a matched-budget experiment.

## Current blockers

At this update, the full checkout remains blocked by private-repository authentication in the local runtime. PR #256/#257/#258 workflow failures show no runner or executed steps, so their infrastructure root cause remains unverified; PR #240 has the separate code-level C22 REVERSE strategy failure described above. This ledger records recovered CI evidence but does not substitute for a fresh local full-suite run, matched C22 evaluation, new data acquisition, or hardware efficacy evidence. Physical testing requires available equipment, commissioning and operator approval. No paid compute or external services are authorized by this ledger.

## Local CPU training evidence — 2026-11-29

The [independent C21/C22 evidence report](studies/C21_C22_LOCAL_TRAINING_EVIDENCE_2026-11-29.md) records two actual exploratory training runs outside a repository checkout, including verified local source and artifact hashes. The second run achieved 34/96 fixed PPO and 16/96 curriculum PPO goal successes; no curriculum advantage is established. Original archive bytes, raw CSVs and checkpoints remain pending transfer to the repository. Do not treat the report as CI reproduction or physical validation.

## Recorded Dingo causal availability — 2026-12-09

PRs #256 and #265 were merged. The original LILocBench dynamics_0 bag was hash-verified and parsed on GitHub Actions run 48390627174, job 148613152996. The focused suite passed 30 tests. Of 2,400 front LaserScan observations, 2,398 matched a prior recorded pose under separate 100 ms header and bag-record bounds; one had no prior eligible pose and one exceeded the header bound. The median accepted numeric header gap was 34.5091795 ms. The nearest-header audit remains a distinct noncausal comparison. The aggregate output is retained from the actual job log in [recorded Dingo causal pairing evidence](../evidence/recorded_dingo_causal_pairing_2026-12-09.json). Artifact upload failed due to storage quota. The full CI also identified an undefined SensorObservation type annotation in the adapter; this follow-up corrects it, without changing its runtime behavior. These are prerecorded availability measurements, not calibrated clocks, TF lookup, fused localization, physical robot trials or safety validation.

## Recorded Dingo mapping-to-planner integration — 2026-12-09

PR #267 connects the typed observations, causal pairing, direct recorded dynamic TF, existing occupancy belief grid, and canonical A*. The original 100 ms TF bag/header bounds blocked all 120 selected scans (one rejected pose, 119 rejected TF). Diagnostic logs showed negative header gaps despite earlier bag-record receipt. The separately labeled post-outcome exploration changed only the TF bag bound to 200 ms; TF header and pose bounds remain 100 ms, and no future bag or header samples are selected. Run 48392786282 (job 148620913862) passed 35 focused tests and mapped 119 scans, processed 9,672 sampled beams, observed 4,469 cells, and classified 3,781 cells as traversable. Five nontrivial point-robot A* queries to previously recorded base positions succeeded, all agreeing with independent BFS. Both protocols' exact aggregate JSON from the job log is retained in [mapping/planner evidence](../evidence/recorded_dingo_mapping_planner_2026-12-09.json). Artifact upload failed due to storage quota. The wider window was selected after the strict failure; these results establish exploratory offline software integration only. No synchronized clocks, calibrated TF, independent map truth, clearance validation, action-triggered hazard efficacy, or closed-loop/physical execution is established.

## Recorded-map history-conditioned planning integration — 2026-12-09

PR #268 reuses the recorded mapping protocol from #267 and compares the existing classical, soft history-conditioned and hard safe-return planners at every existing query snapshot. The zero-hazard augmented-state control agrees with classical A*. One synthetic independent Bernoulli closure (p=0.5) is activated by departure from the internal midpoint of each baseline path; the hard floor is 0.9 and soft weight 4. Run 48394879719, job 148628432997, passed 39 focused tests and evaluated all five queries on 119 mapped scans. All planners returned lengths 32, 21, 32, 31 and 2 grid steps respectively; modeled minimum return probability was 1 for every baseline and history-conditioned route. Every soft/hard optimum and prefix probability agreed with the independent two-realization graph reference. The synthetic single-cell closure did not disconnect these paths: this is a null comparative result, not a superiority claim. Exact aggregate JSON from the job log is retained in [history planner evidence](../evidence/recorded_dingo_history_planner_2026-12-09.json). Artifact upload failed due to storage quota. The source map is model-dependent; no observed action-triggered closure, calibrated hazard probability, footprint safety, physical robot trial or closed-loop execution is established.

## Correlated hard safe-return constraints — 2026-12-09

PR #269 extends the Python hard safe-return A* to explicit finite joint distributions. Initial executed activation history is retained, evaluated before search and requires an explicit safe anchor. In the fixed synthetic 5×3 parallel-corridor case, all per-cell closure marginals are 0.5 and the return floor is 0.9. The independent and positive-dependence laws require seven steps; the negative-dependence law allows five. All three returned paths have modeled minimum return probability 1. Run 48401886320, job 148653546523, passed 46 focused oracle/planner tests (including 15 combinations of dependence and threshold independently checked by augmented BFS) and 39 recorded-data contracts. The original Dingo replay mapped 119 scans and retained five successful mapping/planning comparisons. See [retained log evidence](../evidence/correlated_hard_safe_return_2026-12-09.json). Artifact upload failed due to storage quota. This is a fixed synthetic known-answer comparison plus an offline recorded-data regression, not a calibrated field probability, completed mission-level correlated benchmark, physical safety guarantee or ROS/C++ correlated-model parity.

## Frozen correlated Monte Carlo v1.1 — 2026-12-09

PR #270 freezes the second corridor geometry and endpoint-return semantics before execution (f104705). Run 48403857043, job 148660640993, executed the two registered maps, three equal-marginal joint laws, five seed batches and 200 paired outcomes per batch: 6,000 latent mission rows, 36,000 method evaluations and 270 measured plans, with 45 focused tests passed. Exact log rows, plan IDs, paths, timing, memory, node counts, summaries, seed-cluster bootstrap intervals, source SHA and protocol copy are retained under [the evidence manifest](../evidence/correlated_monte_carlo_v1_1_2026-12-09/manifest.json). Artifact upload failed due to storage quota; all 30 batches were recovered from logs and checked against the summary counts. Per map, shortest and state-only achieved 753/1000 independent, 501/1000 positive-dependence, 1000/1000 negative-dependence; all history-aware and independent hard methods achieved 1000/1000 in every condition. Correlated and independent history-aware success and endpoint estimation errors tied in every condition. Under negative dependence the correlated model saved two outbound steps (5 vs 7 and 6 vs 8), otherwise tied. The two maps share a topology family and seeds; these are not independent generalization replications. Perfect-information oracle is reported separately. This is hypothetical outbound-grid traversal and sampled endpoint connectivity, not online closure timing, actual return motion, physical execution, calibrated risk or blanket algorithm superiority. G1 V2 #189 remains a separate study.

## C++ explicit-joint history planner parity — 2026-12-09

PR #271 adds explicit finite joint distributions and optional hard safe-return constraints to the C++ history-grid search and Nav2 parameter interface. In run 48406460106, job 148669964070, GCC 13.3 compiled the production search with warnings-as-errors and the cross-language comparison passed all 416 oracle and 576 search cases (534 feasible, 42 infeasible; maximum absolute oracle and successful objective differences 0). All 992 log rows are retained in [the parity manifest](../evidence/correlated_cpp_parity_2026-12-09/manifest.json). Actual Jazzy/Nav2 build and colcon tests passed in run 48406459980, job 148669964988 (18 reported tests, zero failures; 4 grid, 10 history, 1 plugin discovery gtest functions). Artifact upload failed due to storage quota. This is fixed-map, fixed-joint-law software parity, not a live correlated Nav2 planning request, calibrated event model, closed-loop correlated Gazebo experiment or physical safety validation. The Nav2 configuration uses map-index outcomes and rejects changed map geometry at planning; observation of other realized closures and temporal belief updating remain unsupported.

## Live correlated ROS 2 Nav2 action requests — 2026-12-09

PR #272 starts the actual Jazzy planner_server with PositiveSoft, PositiveHard and NegativeHard plugins and a synthetic 5×3 occupancy grid via ROS 2. Run 48407681486 produced all 11 expected action responses but failed after lifecycle cleanup when Git refused checkout ownership. A provenance-only correction verifies the actual checkout before launching ROS. Run 48408655767, job 148677859629, on 92702af80a894eaa613b806ce0409a71d0d65f47 completed the lifecycle/action step successfully with exactly identical 11 action rows: nine successful paths and two expected NO_VALID_PATH (208) aborts. Planned paths and reverse transitions did not activate history; the first forward stimulus caused the nine-step detour; both activated events made the positive hard query infeasible and repeated queries preserved the rejection, while the negative model remained feasible. Explicit history reset restored the two-step path. See [retained action evidence](../evidence/live_correlated_nav2_2026-12-09.json). Artifact upload failed due to storage quota. The TF pose is static, action start poses are supplied by the test and executed-transition String messages are synthetic stimuli. No controller, physical movement, correlated Gazebo trial, real hazard observation or safety guarantee is established.

## Multi-hazard execution contracts — 2026-12-09

PR #273 adds a ROS-independent multi-blocker event runtime and a matched Nav2 parameter generator. A single paired latent outcome is sampled per trial; repeated triggers share one closure identity. Only strictly ordered adjacent cell observations activate triggers; gaps invalidate the event audit without reconstructing missing transitions. Each realized activated blocker requires measured clearance, a command acknowledgement and a separate costmap-observation acknowledgement. `valid_trial` in the runtime is an event-contract result only, not a navigation success or safety label. The first focused run passed 29 tests; full CI found E501 in the new test file. The corrected run 48410207819, job 148683398391, passed whole-package Ruff and all 29 runtime/existing benchmark contract tests (0.24 s). See [actual test evidence](../evidence/multi_hazard_runtime_contract_2026-12-09.json). The original frozen single-blocker runner remains unchanged. No Gazebo service, robot motion, sensed blocker evidence or physical trial was performed by this new runtime; the adapter and frozen multi-blocker geometry are separate work.

## Multi-hazard pilot first actual run — negative outcome, 2026-12-09

Run 48411242090 (job 148687602665, checkout 55bd9460d320b6f388502e90713318e3354e70f6) launched real Gazebo/Nav2 and attempted three paired simulated navigation trials. All three failed the sampling-gap validity contract. Two gaps immediately followed reset; the correlated planner accepted 898 position samples before a diagonal quantization gap. No hazard trigger was accepted, no blocker was applied, and no navigation succeeded. All three exact printed trial rows are retained in [first pilot evidence](../evidence/correlated_gazebo_first_invalid_pilot_2026-12-09.json). No comparative inference is valid. PR #274 remains an experimental integration branch, not an accepted closed-loop result. A post-outcome engineering reset-settling correction is being evaluated separately, with the original scenario and gap rules unchanged.

The earlier independent single-hazard rerun (24 valid trials, zero goal arrivals) is independently documented in [aggregate evidence](../evidence/single_hazard_gazebo_rerun_2026-12-09.json). Its [diagnostic message counts](../evidence/single_hazard_gazebo_diagnostic_log_counts_2026-12-09.json) show controller progress failures, planner action aborts, rate warnings and AMCL initial-pose transform warnings. Message counts are not trial counts and cannot identify causal failure mechanisms. A no-hazard commissioning baseline is required before interpreting comparative navigation efficacy. Artifact upload quota prevented retention of full raw files; the available log rows and aggregate are preserved without reconstruction.

## Second correlated Gazebo pilot — partial mechanism evidence, 2026-12-09

Run 48412598831, job 148692356486, tested checkout f8076b94dba20b4fff341eb9931844c18e95c81d. All three trials invalid due to diagonal sampling gaps; shortest and independent each activated, applied and costmap-confirmed both blockers (four applications total); correlated activated none before invalidation. Retain all [actual trial rows](../evidence/correlated_gazebo_second_invalid_pilot_2026-12-09.json). No comparative inference or physical safety claim. The first reset correction is not sufficient for strict in-motion transition observation. A separate no-hazard commissioning protocol is required before comparative conclusions.

## No-hazard Gazebo commissioning — 2026-12-09

First run 48414156774 (job 148697518545): four valid actual NavigateToPose trials, three recorded successes; last trial reported false while bt_navigator logged Goal succeeded. Original [rows and traces](../evidence/no_hazard_commissioning_first_run_2026-12-09.json) retained unchanged. After authoritative action-future status correction (#279), run 48417194594 (job 148708430478, checkout 1b1dfdba03a232ae8a9418412f3baa3f6ad57496): eight focused tests passed; all four actual navigation actions succeeded with terminal status 4, error code 0, fresh TF goal error <=0.25 m. Original-goal errors 0.009443 m (NavFn) and 0.037047 m (DynNavShortest). DynNavShortest original-goal preflight still returned no path, but actual navigation succeeded. All available [actual rows and trace chunks](../evidence/no_hazard_commissioning_second_run_2026-12-09.json) retained. Artifact upload failed due to quota. No-hazard baseline is a commissioning result for two queries and two planners; not a statistical comparative or hardware result. Correlated trial validity still blocked by in-motion observation gaps. #277 integrates a bounded complete log fallback for its output directory; genuine failures remain mandatory.

## Repeated no-hazard Gazebo commissioning and evidence fallback

PR #277 merged at 0e1c6588b66719b4519977889aa606497fcd4e54 after all seven CI jobs, documentation and dedicated commissioning workflow passed. Third run 48418595575, job 148713360317, repeated 4/4 successful real simulated navigation actions, with eight focused tests passed and complete verified four-file log ZIP (20,231 bytes). Retained [actual rows and trace chunks](../evidence/no_hazard_commissioning_third_run_2026-12-09.json). The original-goal DynNavShortest preflight still returned no path, while actual navigation reached the goal. This remains a limited commissioning check, not a comparative efficacy result. The artifact mirror quota remains exhausted; log retention is finite. Large raw simulation output and correlated motion validity still require separate work.

## Historical continuation note — 2026-11-29 (PR #262)

The following records the status at that earlier revision; later dated ledger entries and current CI supersede its pending-work statements. It is not a report of current execution.

- The historical 20-row training log records optimizer losses, but each 128-step rollout ended before the environment's 200-step episode limit. Its episode reward/length/count fields are zero and are not useful learning-curve statistics. On PR #240, C21 was subsequently changed to write null completed-episode means and separate partial-rollout reward/length fields; a regression test and one-step local smoke check were added. Full pytest and a regenerated training artifact remain pending.

- PR #240 now contains a real C21 PPO runner for adaptive curriculum versus fixed hardest-stage training, matched at 4,096 environment steps per condition and seed, with three training seeds and eight held-out seeds per model. The workflow retains checkpoints, training/evaluation rows and hashes. The updated code has not executed in this runtime: PyTorch is absent locally and no workflow runs were returned for the latest PR #240 head. Reverse curriculum remains unimplemented; the synthetic proxy no longer invokes it.

- A separate independent exploratory report is now on main from merged PR #258. It records 5,120 steps per run, three training seeds per strategy, and 32 common evaluation seeds: fixed PPO reached 34/96 goals, curriculum PPO 16/96, while the collision-zone step proxy was 158 versus 31. The source used a separate probe with different reward and optimizer settings, not the PR #240 training code. This result is descriptive and supports no curriculum superiority or safety claim.

- PR #256's Dingo work is now at head `d7abfc6b0372366b2aa813e97c8d5202d9d4331b`. The typed model preserves bag-record time separately from sensor-header time and retains LaserScan ranges, intensities, and per-scan angle/range/timing fields. License metadata records CC-BY-NC-SA 4.0. Local syntax compilation and a synthetic-reader adapter smoke check passed; the extension has not been replayed against the official bag. The earlier 2,328 odometry / 2,400 scan counts and 21 passing tests predate this payload extension. Current Dingo workflow run `46285910268` failed before any visible job steps, with no runner or logs.

No fresh model training, full repository test run, ROS/Gazebo run, distributed multi-process run, or hardware experiment was executed in this runtime. PR #258 was merged upstream and carries the independent exploratory training report; code changes described here remain on PR #240 and #256 branches. Next steps are to recover a complete authenticated checkout or functioning runner, execute the PR #240 C22 experiment, and replay the Dingo payload extension against verified source bytes.

At this update, a full local checkout remains blocked by private-repository authentication; pytest, Ruff, PyTorch, ROS 2, Gazebo, colcon and GPU tooling are also absent. PR #256 workflow run `46285910268` failed without an assigned runner, steps or available logs. No Actions runs were returned for PR #240 head `f9db19b266a7b6efaa1ef4e379f24e577b0a148d`; its only combined status was a Vercel build-rate-limit failure. Root causes are not established. The independent exploratory CPU report and local smoke checks do not replace full repository validation, exact-code C22 training, data replay or hardware efficacy evidence. Physical testing requires available equipment, commissioning and operator approval. No paid compute or external services are authorized by this ledger.

The [independent C21/C22 evidence report](studies/C21_C22_LOCAL_TRAINING_EVIDENCE_2026-11-29.md) records two exploratory CPU training probes outside a repository checkout. In the second probe, fixed PPO achieved 34/96 held-out goal successes and curriculum PPO 16/96; the curriculum had fewer collision-zone proxy steps (31 versus 158) but lower mission success. These runs used a separate probe implementation and changed both reward and optimizer from the first probe. Original archives, raw CSVs and checkpoints remain pending transfer to the repository. Do not treat this report as PR #240 reproduction, CI validation, physical collision measurement, or evidence of superiority.
