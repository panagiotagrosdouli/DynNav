# C04 · Odysseus — Irreversibility and Returnability

[Ελληνικά](README_GR.md) · [Research portfolio](../README.md) · [Odysseus platform](robot/README.md)

## Research at a glance

C04 investigates whether navigation decisions preserve feasible return routes under modeled environmental changes. It is a precursor to the narrower [DynNav-R history-conditioned research contribution](../../CORE_CONTRIBUTION.md), not independent proof of that contribution.

| Evidence | Interpretation |
|---|---|
| Recorded scene changes | Offline occupancy-change and returnability analysis |
| Known-map Odysseus mission | Ten waypoints; terminal error 0.0543 m |
| Shared TurtleBot3 simulation | Outbound and return legs passed on observed static map |
| Dedicated simulation recording | Failed execution retained |
| Physical action-triggered closures | Controlled intervention and return trials remain open |

[Core concepts](#core-concepts) · [Operational formulation](#operational-formulation) · [Reproducibility](#reproducibility)


## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [LILocBench scene changes + IntelX](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/).
- **Evaluation:** Actual recorded changes; native returnability paths and minimax comparisons.
- **Retained evidence:** [report](../../evidence/c04_real_recorded_changes_2026-12-10.json) · [replay workflow](../../.github/workflows/c04-recorded-scene-changes.yml).
- **Open scientific gate:** No controlled action-triggered closure labels or actual physical return trials.
- **Boundary:** Recorded-data replay and generated Gazebo observations are separate; neither is a new physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C04 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18327943590) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->


## Closed-loop simulation — ROS 2 Jazzy / Gazebo / RViz2 / SLAM / Nav2

**New verified PASS (2026-12-14):** [actual Gazebo/RViz2 recording, bag and mission JSON](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49343704651/artifacts/16787232764). Both outbound and return legs passed: displacement 0.449423 / 0.468676 m; terminal map error 0.089691 / 0.019024 m; 38 / 11 expansions; status 4 and error 0 for each. The model declares zero additional irreversibility risk on the observed static map; this does not establish safety under topology changes. Shared simulated TurtleBot3, no physical trials. [Earlier failed run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49329282324).

[Earlier C04 live experiment](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49329282324). This is the earlier failed run, retained for provenance. This uses the shared TurtleBot3 platform, not the dedicated fleet SDF. [Method](../../scripts/live_nav2/README.md) · [Evidence](../../docs/LIVE_NAV2_VIDEO_EVIDENCE.md).


## Recorded Gazebo motion · C04

![C04 Gazebo](robot/rendered.gif)

### What was implemented and measured — Odysseus

| Stage | Evidence |
|---|---|
| Method | Execute the original irreversibility/returnability planner with outbound and return legs and independent world-pose scoring. |
| Execution and result | 10 waypoints; terminal error 0.0543 m. Earlier wheel-only return missed the gate (0.6162 m). |
| Limitations | Controlled known-map geometry, not observed physical topology changes. |

**Files:** [execution code](../../scripts/research_missions/run_missions.py) · [measured report](../../robots/nine_run_49313398996.json) · [run 49313398996](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49313398996) · [SDF](robot/model.sdf) · [assets](assets/) · [code](code/) · [docs](docs/) · [experiments](experiments/) · [results](results/) · [tests](tests/).

**Data and reproduction:** [c01_c04_offline_intel_trials_2026-12-11.json](../../evidence/c01_c04_offline_intel_trials_2026-12-11.json) · [c01_c04_offline_mit_trials_2026-12-11.json](../../evidence/c01_c04_offline_mit_trials_2026-12-11.json) · [c01_c04_offline_summary_2026-12-11.json](../../evidence/c01_c04_offline_summary_2026-12-11.json). [Run the fleet](../../robots/README.md#run-one-or-more-robots) · [verify the recordings](../../scripts/rendered_fleet/extract_verified.py). The GIF contains five original frames from motion commissioning, not a video of the separate algorithm-specific mission. Full validation remains open.


Independent verification of all 5 original frames, SHA-256 digests and MCAP messages: [fleet verification report](../../robots/rendered_verification_49300308130.json). Rendering evidence does not certify a complete research mission or physical robot.

Five observed camera frames. Motion commissioning recorded scan × 28. The shared batch MCAP contains 4015 messages. This simulation checks motion and sensors only.

[Frame](robot/rendered.png) · [Trajectory](robot/rendered.csv) · [Metadata](robot/rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16759591702)

### Executed native research mission in Gazebo — 2026-12-14

![Observed Gazebo mission](robot/native_mission_wheel_imu.svg)

**PASS** — 10/10 waypoints; independent final position error 0.053 m with unchanged 0.250 m gate. Wheel/IMU feedback and revised tracker; prior failure retained.

[Observed evidence](robot/native_mission_wheel_imu.json) · [ROS 2/Gazebo run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299735764)


## Odysseus — dedicated C04 research robot

![Odysseus robot design and intended function](robot/overview.svg)

**Intended mission:** Preserve a route back to base. Sensors: imu, lidar. Dedicated Gazebo model and ROS 2 topics `/model/c04/...`.

[Robot architecture, operation and limits](robot/README.md) · [SDF](robot/model.sdf) · [ROS 2/Gazebo runs and trajectory artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

The image is a design schematic. Initial commissioning measures simulator motion and messages, not validation of the intended mission or a physical robot.

### Measured ROS 2 / Gazebo execution — 2026-12-14

![Measured Odysseus trajectory and speed](robot/measured_commissioning.svg)

**PASS — motion commissioning:** displacement 0.596 m, 101 world pose samples, 101 wheel odometry messages and 108 IMU messages. This is executed simulation, not physical robot data. The motion check does not establish contribution mission efficacy.

[Measured JSON](robot/measured_commissioning.json) · [Raw run artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16753839005)

![Native planned route and observed Gazebo trajectory](robot/native_mission_observed.svg)

**Native mission: FAIL.** Wheel-odometry waypoints 10/10; independent final error 0.616 m (0.250 m acceptance threshold). [Observed evidence](robot/native_mission_observed.json).



## 2026-12-14 — Multi-cell returnability and minimum cuts

[Exact internal minimum-cut study](docs/MULTICELL_RETURNABILITY_2026-12-14.md) extends the single-deletion model to arbitrary sets of simultaneous internal vertex deletions using node-split max flow. Three pinned historical real laser logs, 270 ordered queries; robustness to two internal deletions: Intel Research Lab 90/90; MIT CSAIL 18/90; Örebro 42/90. Retrospective restricted cuts among later occupied labels are separately reported. No physical obstacle or causal safety claim.


## 2026-12-14 — Three-site robust return distance

[Cross-site replacement-distance benchmark](docs/CROSS_SITE_REPLACEMENT_DISTANCE_2026-12-14.md) replays the pinned Intel, MIT and Örebro processed laser logs with identical grid settings and retained endpoint pairs (270 ordered queries). Exact single internal cell deletion with protected endpoints: Intel Research Lab 90/90; MIT CSAIL 48/90; Örebro 90/90. Separate nominal, worst-case and later observation graph budgets; all failures retained. [Rooted cut analysis](docs/SINGLE_CELL_RETURNABILITY_2026-12-14.md) and [Örebro study](docs/OREBRO_REPLACEMENT_DISTANCE_2026-12-14.md) describe the model and provenance. No independent new data, physical return, calibrated collision risk or native Gazebo/CI claim.


## Shared C01–C04 exploratory integration — 2026-12-11

[Executed offline integration and cross-site transfer results](../../docs/studies/C01_C04_INTEGRATED_OFFLINE_RESULTS_2026-12-11.md): 180 paired queries × 8 methods per study. Combined proxy reduces geometric peak but does not reduce paths touching later-observed occupied cells. C02-inspired occupancy recalibration is not native pose calibration; final-quarter coverage fails. Full synchronized native integration remains open.

## Planner-contract follow-up — 2026-12-11

Exact score-breakpoint relaxation replaces grid rounding; finite-domain, bounds and cost contracts are tightened. See [mathematical assumptions and remaining validation gates](C04_CONTRACT_AND_EVIDENCE_2026-12-11.md). 21 focused Python tests passed on hash-identical source; actual two-site raw replay matched 60 archived anchor rows. A new 180-pair exploratory analysis lowered the mean peak score but did not reduce later observed occupied-path counts (Intel 38/38, MIT 35/40). See the linked report. No new physical return is claimed.

## Latest authentic-data audit — 2026-12-10

Executed on the same pinned Intel Research Lab and MIT CSAIL mirror LiDAR files as C03. Compares prior reachable space, observed-block-only and common-free-only graphs using earlier robot pose anchors and three occupancy thresholds. Checks graph inclusion and cell partition. Report and standalone hash-checking script included. Offline connectivity diagnostic only: no independently calibrated map truth, no measured physical return outcome, no causal intervention or original module integration. CLI/CI and data terms pending. [PR #312](https://github.com/panagiotagrosdouli/DynNav/pull/312)

Remaining gate: Compare verified recorded changes, independent map truth and controlled physical interventions; measure actual return success.

Historical synthetic tests remain software controls. Current full CI and physical efficacy are not established. [Repository-wide audit](../../docs/AUTHENTIC_DATA_REPO_AUDIT_2026-12-10.md).


[Ελληνικά](README_GR.md)

## Authentic data — 2026-12-10 update

**Research objective:** Assess reachability to a reference base under changing observed topology.

**Evidence status:** Verified offline: 934 scans, 76,025 beams; 245 prior-free cells later labeled occupied, 2,563 unknown/ambiguous. Independent pinned-source rerun reproduced the exact archive SHA-256; PR #287 merged. Not action-triggered causality or physical return. · [CI run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/48431360452) · [Evidence](../../evidence/c04_real_recorded_changes_2026-12-10.json)

**Next scientific gate:** Compare verified recorded changes, independent map truth and controlled physical interventions; measure actual return success.

Offline observations do not establish physical robot execution. Synthetic studies remain historical/software controls, not authentic-data acceptance evidence. [Repository-wide plan](../../docs/AUTHENTIC_DATA_TRANSITION.md).


[![Module](https://img.shields.io/badge/DynNav-Contribution%2004-6f42c1)](.)
[![Topic](https://img.shields.io/badge/Topic-Recoverability--Aware%20Planning-0366d6)](.)
[![Status](https://img.shields.io/badge/Status-Research%20Prototype-2ea44f)](.)

<p align="center">
  <img src="assets/recoverability_pipeline.svg" alt="Conceptual pipeline for returnability, recoverability, irreversibility, and safe-mode decisions" width="100%" />
</p>

<p align="center"><em>Conceptual overview of Contribution 04. The figure is explanatory and does not constitute experimental evidence or a formal safety certificate.</em></p>

> **Verified C04 executable real-office-map experiment and actual ROS 2 Jazzy GetPlan guardrails:** [REAL_MAP_RETURNABILITY_EVIDENCE.md](REAL_MAP_RETURNABILITY_EVIDENCE.md). Includes the four-task strict tau=0.08 failure/recovery comparison, actual source map hashes, test artifacts, and honest limitations of static geometric scores and nonphysical software execution.

A path can be collision-free and immediately feasible while still reducing the robot's ability to escape, return, or recover later. Contribution 04 introduces planning signals that evaluate **future recovery freedom before commitment**.

The module distinguishes binary returnability from continuous recoverability and interprets irreversibility as the progressive loss of future recovery options.

---

## Research question

> **How can a navigation system avoid or manage irreversible decisions while preserving planning feasibility?**

The contribution studies:

1. returnability to a trusted base or safe region;
2. recoverability as retained future decision freedom;
3. irreversibility as loss of that freedom;
4. bottlenecks and cul-de-sac commitments;
5. threshold-based acceptance or rejection; and
6. minimal safe-mode relaxation when strict constraints become infeasible.

---

## Core concepts

| Concept | Interpretation |
|---|---|
| Returnability | Whether a trusted base or safe region remains reachable |
| Recoverability | How much future recovery freedom remains |
| Irreversibility | Proximity to losing recovery freedom |
| Bottleneck score | Degree of local spatial constraint |
| Escape options | Number of locally available safe transitions |
| Threshold \(\tau\) | Maximum permitted irreversibility before rejection or relaxation |

Returnability is binary. Recoverability is continuous and allows two technically returnable states to be ranked according to how fragile they are.

---

## Operational formulation

For a candidate state \(x\), the implementation combines interpretable signals such as:

- shortest return distance to a trusted base;
- local escape-option count;
- local obstacle density or clearance;
- bottleneck structure; and
- route-level minimum recoverability.

A normalized score may be interpreted as

\[
R_{\mathrm{rec}}(x)\in[0,1],
\]

with the corresponding irreversibility score

\[
I(x)=1-R_{\mathrm{rec}}(x).
\]

A threshold policy may reject a state when

\[
I(x)>\tau.
\]

When no feasible route satisfies a strict threshold, safe mode may increase \(\tau\) only as much as necessary to restore feasibility. This is a pragmatic relaxation mechanism, not a formal proof of safety.

---

## Repository structure

```text
04_irreversibility_returnability/
├── README.md
├── README_GR.md
├── assets/
│   └── recoverability_pipeline.svg
├── code/
│   └── recoverability_metrics.py
├── docs/
│   └── SCIENTIFIC_UPGRADE.md
├── experiments/
│   └── eval_recoverability_metrics.py
└── results/
    └── c04_recoverability_metrics.csv
```

---

## Reproducibility

Run from the repository root:

```bash
python contributions/04_irreversibility_returnability/experiments/eval_recoverability_metrics.py
```

The benchmark writes:

```text
contributions/04_irreversibility_returnability/results/c04_recoverability_metrics.csv
```

It evaluates routes through open areas, bottlenecks, cul-de-sac-like commitments, and recovery-preserving alternatives.

Reportable experiments should preserve the commit, map, trusted-base definition, threshold policy, normalization parameters, random seed, and any safe-mode relaxation rule.

---

## Reported results

The original threshold-sweep experiment reported:

| Metric | Value |
|---|---:|
| Hard-threshold success rate | 26.7% |
| Minimum feasible \(\tau\) | 0.85 |
| Safe-mode success rate | 100% |
| Safe-mode relaxed cases | 15 / 26 |
| Mean \(\tau\) relaxation gap | 0.080 |
| Safe-mode path length | 45 |
| Mean irreversibility on path | 0.480 |
| Maximum irreversibility on path | 0.850 |
| Returnability sweep success rate | 100% |

The strict threshold frequently removed all feasible paths. Safe mode restored feasibility by relaxing \(\tau\) only as much as required in the evaluated cases. The reported mean relaxation gap was small, but this does not establish optimality or safety of the relaxation policy in general.

The upgraded benchmark additionally computes binary returnability, return distance, escape options, bottleneck score, local obstacle density, normalized recoverability, irreversibility, path-level minimum recoverability, and path-level maximum irreversibility.

---

## Interpretation

> Contribution 04 evaluates not only whether a move is currently possible, but whether it preserves sufficient future recovery freedom.

This distinction matters because two states may both remain geometrically connected to a base while differing substantially in bottleneck exposure, local escape options, and sensitivity to uncertainty.

The module therefore provides an auditable planning signal for fragile commitments. It does **not** provide a certified safety barrier or a complete kinodynamic notion of recoverability.

---

## Limitations

1. The current score is interpretable but heuristic.
2. The environment is represented as a grid.
3. Returnability is primarily geometric and omits full robot dynamics.
4. Escape-option counts omit orientation, velocity, and actuator constraints.
5. A geometrically returnable state may be unsafe under localization drift or dynamic obstacles.
6. Safe-mode threshold relaxation can restore feasibility but may increase exposure.
7. Formal safety enforcement remains outside this contribution.

---

## Research directions

The strongest extension is dynamic recoverability:

\[
R(x_t),\qquad \frac{dR}{dt}.
\]

The planner should react not only when recoverability is low, but also when it is decreasing rapidly. Further directions include kinodynamic returnability, uncertainty-conditioned reachability, learned recovery models, temporal bottleneck prediction, and constrained optimization with hard viability sets.

---

## Role within DynNav

- **Receives:** calibrated uncertainty from Contribution 02.
- **Complements:** risk-aware planning in Contribution 03.
- **Supports:** safe-mode logic in Contribution 05.
- **Can inform:** returnability-aware exploration and world-model rollouts.
- **Requires separate enforcement for:** formal safety constraints.

Recommended interface:

```text
planner_input = {
    map,
    candidate_state,
    trusted_base,
    calibrated_uncertainty,
    recoverability_threshold,
    irreversibility_threshold
}
```

---

## Scientific claims

The current evidence supports the claim that recoverability-related metrics can distinguish route types and that threshold relaxation restored feasibility in the reported benchmark. It does not establish formal safety, universal threshold validity, kinodynamic returnability, or generalization to arbitrary environments.

---

## Citation

Academic use should report the repository commit, experiment command, trusted-base definition, recoverability formula, threshold policy, relaxation rule, map parameters, and random seed.

[C04 experimental scope and outstanding checks](../../docs/RESEARCH_PROGRESS_MATRIX.md#c04)

[Mission results and experimental scope](../../docs/PHASE2_RESULTS.md)

### Subsequent successful scoped repeat

[Original successful repeat artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49655654133/artifacts/16933479980) · [earlier failed recording](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16932713677) · [retained comparison](../../evidence/c03_c04_simulation_repeat_2026-12-15.json). Both outcomes retained; simulation only, not a causal or physical validation claim.

## Physical return outcome gate

[Paired physical trial intake](../../docs/INDEPENDENT_REAL_WORLD_GAP_PROGRAMME.md) distinguishes observed success/failure from censored trials and requires matched setup and independent reviewer declarations. No new physical return trial; failed controller is not proof of topological irreversibility.
