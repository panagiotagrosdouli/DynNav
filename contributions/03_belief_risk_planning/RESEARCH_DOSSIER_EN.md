# C03 · Aegis — Belief-Space and Risk-Aware Planning

[Ελληνικά](README_GR.md) · [Project README](../../README.md)

**Evidence boundary (2026-12-16):** The December 14 pass applies to that shared-platform simulation run. The December 16 repeat provides a scoped straight-route success with identical native/controller points; turning-route validation remains open. A separate failed dedicated run neither invalidates nor generalizes the earlier pass. [Audit](../../docs/audits/AGENT_04_INITIAL_AUDIT_2026-12-16.md).

## Research at a glance

C03 studies route selection under uncertain occupancy and modeled navigation risk. Its belief-space search and risk-sensitive objectives are evaluated separately from controller execution.

| Evidence | Interpretation |
|---|---|
| Recorded LiDAR replay | Offline risk and occupancy evaluation |
| Known-map Aegis mission | Seven waypoints; terminal error 0.0762 m |
| Shared TurtleBot3 simulation repeat | Straight-route success; terminal map error 0.088516 m |
| Dedicated simulation recording | Failed execution retained |
| Physical hazard calibration | Not established |

[Problem formulation](#problem-formulation) · [Risk metrics](#risk-metrics) · [Reproducibility](#reproducibility) · [Aegis platform](robot/README.md)

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [LILocBench/Dingo LiDAR + occupancy](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/).
- **Evaluation:** Replay observed ranges with native risk/belief planner; route and risk scores.
- **Retained evidence:** [report](../../evidence/c03_two_site_lidar_risk_2026-12-10.json) · [replay workflow](../../.github/workflows/c03-recorded-lidar-risk.yml).
- **Open scientific gate:** Independent dynamic obstacle/hazard labels, safety ground truth absent.
- **Boundary:** Recorded-data replay and generated Gazebo observations are separate; neither is a new physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C03 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18327063837) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->


## Closed-loop simulation — ROS 2 Jazzy / Gazebo / RViz2 / SLAM / Nav2

**Verified repeat PASS (2026-12-16):** [original MP4, GIF, ROS bag and mission JSON](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49753457201/artifacts/16977093749) · [verification receipt](../../evidence/c03_verified_live_repeat_2026-12-16.json). FollowPath status 4/error 0; final map error 0.088516 m (limit 0.15 m), odometry displacement 0.460115 m, native/controller length 0.550000 m. Archive SHA-256, CRC and all three manifest hashes verified. The native and adapted points were identical on this straight route; this repeat does not establish a causal benefit on turning routes. No physical trials. Earlier successful and failed observations remain below.

**New verified PASS (2026-12-14):** [actual Gazebo/RViz2 recording, bag and mission JSON](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49343704651/artifacts/16786556195). Belief-space A*: cost 14.08, 35 expansions, displacement 0.446425 m, terminal map error 0.099279 m; FollowPath status 4, error 0. All strict checks passed. Covariance is a declared additive model, not measured calibration. Shared simulated TurtleBot3, no physical trials. Earlier failure retained below.

[Actual MP4, GIF and ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49329282324/artifacts/16776837270). The original belief-space A* executed on a live map: 30 expansions, cost 12.6, 0.552 m odometry displacement and 0.113 m terminal map error. Nav2 returned status 6 / error 105: **strict gate failed**. This uses the shared TurtleBot3 platform, not the dedicated fleet SDF. [Method](../../scripts/live_nav2/README.md) · [Evidence](../../docs/LIVE_NAV2_VIDEO_EVIDENCE.md).


## Recorded Gazebo motion · C03

![C03 Gazebo](robot/rendered.gif)

### What was implemented and measured — Aegis

| Stage | Evidence |
|---|---|
| Method | Execute native belief-space A* on a known grid using declared additive covariance, wheel/IMU feedback and independent Gazebo scoring. |
| Execution and result | 7 waypoints; terminal error 0.0762 m. Earlier wheel-only run failed the 0.25 m gate. |
| Limitations | Covariance and obstacle risk are modeled; no calibrated real hazard probability. |

**Files:** [execution code](../../scripts/research_missions/run_missions.py) · [measured report](../../robots/nine_run_49313398996.json) · [run 49313398996](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49313398996) · [SDF](robot/model.sdf) · [assets](assets/) · [code](code/) · [docs](docs/) · [experiments](experiments/) · [results](results/) · [tests](tests/).

**Data and reproduction:** [c03_two_site_lidar_risk_2026-12-10.json](../../evidence/c03_two_site_lidar_risk_2026-12-10.json). [Run the fleet](../../robots/README.md#run-one-or-more-robots) · [verify the recordings](../../scripts/rendered_fleet/extract_verified.py). The GIF contains five original frames from motion commissioning, not a video of the separate algorithm-specific mission. Full validation remains open.


Independent verification of all 5 original frames, SHA-256 digests and MCAP messages: [fleet verification report](../../robots/rendered_verification_49300308130.json). Rendering evidence does not certify a complete research mission or physical robot.

Five observed camera frames. Motion commissioning recorded scan × 28. The shared batch MCAP contains 4015 messages. This simulation checks motion and sensors only.

[Frame](robot/rendered.png) · [Trajectory](robot/rendered.csv) · [Metadata](robot/rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16759591702)

### Executed native research mission in Gazebo — 2026-12-14

![Observed Gazebo mission](robot/native_mission_wheel_imu.svg)

**PASS** — 7/7 waypoints; independent final position error 0.076 m with unchanged 0.250 m gate. Wheel/IMU feedback and revised tracker; prior failure retained.

[Observed evidence](robot/native_mission_wheel_imu.json) · [ROS 2/Gazebo run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299735764)


## Aegis — dedicated C03 research robot

![Aegis robot design and intended function](robot/overview.svg)

**Intended mission:** Plan around uncertain obstacles. Sensors: imu, lidar. Dedicated Gazebo model and ROS 2 topics `/model/c03/...`.

[Robot architecture, operation and limits](robot/README.md) · [SDF](robot/model.sdf) · [ROS 2/Gazebo runs and trajectory artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

The image is a design schematic. Initial commissioning measures simulator motion and messages, not validation of the intended mission or a physical robot.

### Measured ROS 2 / Gazebo execution — 2026-12-14

![Measured Aegis trajectory and speed](robot/measured_commissioning.svg)

**PASS — motion commissioning:** displacement 0.554 m, 101 world pose samples, 101 wheel odometry messages and 108 IMU messages. This is executed simulation, not physical robot data. The motion check does not establish contribution mission efficacy.

[Measured JSON](robot/measured_commissioning.json) · [Raw run artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16753839005)

![Native planned route and observed Gazebo trajectory](robot/native_mission_observed.svg)

**Native mission: FAIL.** Wheel-odometry waypoints 7/7; independent final error 0.283 m (0.250 m acceptance threshold). [Observed evidence](robot/native_mission_observed.json).



## 2026-12-14 — Shared-cell minimax regret and C02-compatible gate

[Exact shared-cell regret](docs/SHARED_CELL_REGRET_2026-12-14.md) derives a finite-library decision theorem for simple grid routes sharing static scores in a full [0,1] box. 900 pair/alpha comparisons (72,900 ternary assignments) and three additional controls executed in connected JS; geometry-only replay on 12 archived query groups and four illustrative parameters tightens the optimal regret bound in 21/48 conditions and improves actual model regret over the independent-box choice in 10/48. No improvement at alpha=.90 or .95 in this stress test. No new raw replay, calibration, physical safety or ROS evidence.

[Fractional CVaR and interval minimax regret](docs/INTERVAL_CVAR_REGRET_2026-12-14.md) is a separate optional Python decision module with a C02-compatible uncertainty packet; 11 local software tests retained. Candidate selection and HOLD are not actuation commands. [Conditional missingness](docs/CONDITIONAL_MISSINGNESS_2026-12-14.md) quantifies sensitivity to unobserved visits. All analyses retain their assumptions and negative outcomes.


## 2026-12-14 — General CVaR raw-source replay

[Replay of complete pinned LiDAR mirror files](docs/GENERAL_CVAR_LIDAR_REPLAY_2026-12-14.md) reconstructs both historical maps and reruns the generalized planner on all 80 attempted baseline queries plus 48 exploratory parameter cases. Same sites and queries, point intervals, no independent safety calibration or ROS execution.

## 2026-12-14 — General robust spatial CVaR

[General planner and proof scope](docs/GENERAL_ROBUST_CVAR_2026-12-14.md): arbitrary nonnegative lambda and alpha in [0,1), cell-score uncertainty boxes, bounded simple-path optimality intervals with cyclic-walk and compute-budget gaps retained. 3840 exhaustive small-grid oracle comparisons and 6 additional software controls passed in connected JS; no new LiDAR/ROS execution or calibrated safety claim.

## 2026-12-14 — Matched CVaR objective audit

[Certificate-relative comparison](docs/MATCHED_CVAR_REGRET_2026-12-14.md) joins the archived candidate-library, bounded DFS and layered certificate on all 75 reachable queries (five blocked retained). The comparison quantifies optimization regret at lambda=10 and spatial CVaR90, not physical collision risk. Four software checks and the secondary analysis ran in connected JavaScript; native Node and independent raw replay remain open.

## 2026-12-14 — Missing-observation sensitivity

[Unrestricted bounds](docs/MISSING_OBSERVATION_BOUNDS_2026-12-14.md) and [differential missingness analysis](docs/DIFFERENTIAL_MISSINGNESS_2026-12-14.md) retain the 40 Intel and 35 MIT matched queries. Without assumptions on unobserved visits, neither site's occupancy contrast has an identified sign. A shared unknown occupancy-rate assumption gives an Intel reduction but a MIT sign change; small differential missingness can eliminate the Intel sign. This is exploratory secondary analysis, not new raw replay or physical safety evidence.

## Latest authentic-data audit — 2026-12-10

Executed on complete pinned mirror JSON files from real Intel Research Lab and MIT CSAIL datasets, using chronological splits. Paired distance and additive occupancy-weighted path planning; later scans used only for evaluation. Includes complete results and standalone hash-checking Node script. Preprocessed mirrors, pose provenance and original license not independently verified. Later scan labels are not independent ground truth or collision probabilities. No original C03 integration, physical trials, or independent CLI/CI validation. [PR #311](https://github.com/panagiotagrosdouli/DynNav/pull/311)

Remaining gate: Acquire independent occupancy and hazard labels, validate frame/time calibration and evaluate safety separately.

Historical synthetic tests remain software controls. Current full CI and physical efficacy are not established. [Repository-wide audit](../../docs/AUTHENTIC_DATA_REPO_AUDIT_2026-12-10.md).


[Ελληνικά](README_GR.md)

## Authentic data — 2026-12-10 update

**Research objective:** Compare distance and occupancy-weighted search on sensor-derived beliefs.

**Evidence status:** Verified offline: 119 mapped scans, 9,672 beams, 2,458 comparable cells, Brier 0.1130 vs 0.25; two of three queries feasible, no planner advantage. Strict 100 ms TF protocol blocked; exploratory 200 ms bag window succeeded. · [CI run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/48429681423)

**Next scientific gate:** Acquire independent occupancy and hazard labels, validate frame/time calibration and evaluate safety separately.

Offline observations do not establish physical robot execution. Synthetic studies remain historical/software controls, not authentic-data acceptance evidence. [Repository-wide plan](../../docs/AUTHENTIC_DATA_TRANSITION.md).


[![Module](https://img.shields.io/badge/DynNav-Contribution%2003-6f42c1)](.)
[![Topic](https://img.shields.io/badge/Topic-Risk--Aware%20Planning-0366d6)](.)
[![Status](https://img.shields.io/badge/Status-Research%20Prototype-2ea44f)](.)

<p align="center">
  <img src="assets/belief_risk_planning_pipeline.svg" alt="Conceptual belief-space and risk-aware planning pipeline" width="100%" />
</p>

<p align="center"><em>Conceptual overview of Contribution 03. The figure is explanatory and does not constitute experimental evidence or a formal safety guarantee.</em></p>

> **Executed real-data/ROS2 C03 evidence:** [REAL_MAP_RISK_EVALUATION.md](REAL_MAP_RISK_EVALUATION.md) records the completed LILocBench real-office-map five-pair baseline vs risk-weighted A* study, verified actual ROS2 Jazzy `GetPlan` requests, and both successful isolated **kinematic simulation** goal completions. The map is real, but obstacle proximity is an analytic risk **proxy**; no physically controlled Dingo trial or calibrated collision-risk probability is claimed.

A geometrically shortest path is not necessarily the safest path. Contribution 03 studies navigation as an explicit **safety–efficiency trade-off**, combining path length with uncertainty-derived risk measures.

The module receives calibrated uncertainty from Contribution 02, constructs or consumes a spatial risk representation, evaluates candidate routes, and selects a route according to a declared risk preference.

---

## Research question

> **How should a robot plan when the shortest route and the lowest-risk route are different?**

The contribution evaluates:

1. expected path risk;
2. maximum path risk;
3. conditional value at risk (CVaR);
4. geometric path length;
5. scalarized risk–length objectives; and
6. Pareto dominance among candidate routes.

---

## Problem formulation

For a candidate path \(\pi\), a basic scalar objective is

\[
J(\pi)=L(\pi)+\lambda R(\pi),
\]

where \(L(\pi)\) is geometric path cost, \(R(\pi)\) is a selected risk functional, and \(\lambda\geq0\) controls risk aversion.

- \(\lambda=0\) yields risk-neutral geometric planning.
- Larger \(\lambda\) allows the planner to accept a longer path in exchange for reduced risk exposure.

A scalar objective is useful but incomplete: different values of \(\lambda\) encode different preferences, and one scalarization may hide dominated solutions. The implementation therefore also reports Pareto relationships.

---

## Risk metrics

| Metric | Interpretation |
|---|---|
| Expected risk | Mean or accumulated risk along the route |
| Maximum risk | Worst individual risk value encountered |
| CVaR | Mean of the worst tail of route-risk values |
| Path-length increase | Additional geometric cost paid for lower risk |
| Pareto dominance | Whether another route is no worse in both length and risk and strictly better in at least one |

CVaR is particularly relevant when a short route contains a small but severe high-risk segment that may be diluted by an average-risk metric.

---

## Repository structure

```text
03_belief_risk_planning/
├── README.md
├── README_GR.md
├── assets/
│   └── belief_risk_planning_pipeline.svg
├── code/
│   └── risk_tradeoff_analyzer.py
├── docs/
│   └── SCIENTIFIC_UPGRADE.md
├── experiments/
│   ├── lambda_sweep_risk_length_demo.py
│   └── eval_risk_tradeoff.py
└── results/
    ├── lambda_sweep_risk_length_results.csv
    └── c03_risk_tradeoff_benchmark.csv
```

---

## Reproducibility

Run from the repository root:

```bash
python contributions/03_belief_risk_planning/experiments/lambda_sweep_risk_length_demo.py
```

```bash
python contributions/03_belief_risk_planning/experiments/eval_risk_tradeoff.py
```

The benchmark writes:

```text
contributions/03_belief_risk_planning/results/c03_risk_tradeoff_benchmark.csv
```

Reportable experiments should preserve the exact commit, risk-map source, uncertainty calibration method, candidate routes, risk metric, \(\lambda\), random seed, and map-generation parameters.

---

## Reported results

The original lambda-sweep experiment reported:

| Metric | Value |
|---|---:|
| Lambda values tested | 6 |
| Success rate | 100% |
| Baseline risk at \(\lambda=0\) | 0.400 |
| Best risk at \(\lambda=0.1\) | 0.229 |
| Relative risk reduction | 42.75% |
| Path-length increase | 0.00% |

Under the evaluated scenario, risk-aware planning reduced the fused path-risk score while preserving geometric path length. This is an empirical result for that benchmark, not evidence that risk reduction is cost-free across arbitrary maps or risk models.

The upgraded benchmark additionally reports expected risk, maximum risk, CVaR, total scalar objective, relative risk reduction, path-length increase, and Pareto dominance.

---

## Interpretation

> Contribution 03 demonstrates how route selection can be audited as a measurable trade-off among geometric efficiency, average risk, tail risk, and worst-case exposure.

The scientific contribution is not merely “adding risk to A*.” It is the explicit separation of multiple risk notions and the evaluation of whether a selected route is genuinely competitive or only preferred because of a chosen scalar weight.

Lower estimated risk does **not** imply formal safety. The result depends on the quality and calibration of the upstream uncertainty and risk model.

---

## Limitations

1. The value of \(\lambda\) is manually selected.
2. A scalar objective cannot represent every safety preference.
3. The planner inherits errors and distribution shift from Contribution 02.
4. Synthetic benchmarks do not establish real-world safety.
5. Risk scores are planning signals, not certified constraints.
6. Formal safety enforcement remains outside this contribution.

---

## Research directions

The strongest next step is adaptive risk aversion. The planner should increase \(\lambda\) when calibrated uncertainty rises, recoverability decreases, safety margins shrink, or safe mode is activated. Other directions include distributionally robust risk, dynamic risk maps, multi-objective search, constrained optimization, and statistical validation across multiple seeds and map families.

---

## Role within DynNav

- **Receives:** calibrated uncertainty from Contribution 02.
- **Complements:** returnability and recoverability reasoning in Contribution 04.
- **Supports:** safe-mode policies in Contribution 05.
- **Can be extended by:** dynamic risk maps and formal safety shields.

Recommended interface:

```text
planner_input = {
    map,
    start,
    goal,
    calibrated_uncertainty,
    risk_metric,
    lambda_value,
    safety_constraints
}
```

---

## Scientific claims

The current evidence supports the claim that the evaluated risk-aware objective reduced the reported route-risk score without increasing path length in the original benchmark. It does not establish that the method is universally safer, that the chosen risk score is perfectly calibrated, or that similar improvements generalize to unseen environments.

---

## Citation

Academic use should report the repository commit, experiment command, risk metric, \(\lambda\), calibration method, data provenance, map parameters, and random seed.

[C03 experimental scope and outstanding checks](../../docs/RESEARCH_PROGRESS_MATRIX.md#c03)

[Mission results and experimental scope](../../docs/PHASE2_RESULTS.md)

### Subsequent successful scoped repeat

[Original successful repeat artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49655654133/artifacts/16933429879) · [earlier failed recording](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16933522956) · [retained comparison](../../evidence/c03_c04_simulation_repeat_2026-12-15.json). Both outcomes retained; simulation only, not a causal or physical validation claim.

## Command/odometry diagnostic of three original Gazebo runs

Independent local MCAP/CDR inspection verified ZIP CRC, original MCAP SHA-256 and recorded topic counts. In the failed original and post-MPPI-adjustment runs, the last five bag receipt seconds contain zero matched above-threshold commands (97 and 96 pairs); the successful repeat contains 86 active pairs of 96. Active-pair linear speed RMSE was 0.000608, 0.001249 and 0.000891 m/s respectively. These are command-versus-simulated-odometry differences, not independent ground truth or physical actuator latency. The evidence supports investigating controller command selection/termination, not declaring the cause. See [retained results](../../evidence/c03_command_odom_review_2026-12-16.json) and [native CDR reproduction workflow](../../.github/workflows/c03-command-odom-review.yml). The latter is pending. No thresholds changed.

### Further closed-loop failure before path adaptation

The [original C03 artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49733326562/artifacts/16970965592) failed FollowPath with status 6, error 105 and final map error 0.2631295038342534 m. The conservative path adaptation merged in #506 is a candidate correction, not yet validated by this earlier run.
