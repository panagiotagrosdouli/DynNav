# C07 · Scout — Returnability-Aware Next-Best-View Exploration

[Ελληνικά](README_GR.md) · [Research portfolio](../README.md) · [Scout platform](robot/README.md)

## Research at a glance

C07 investigates viewpoint selection that balances expected information gain with modeled return feasibility.

| Evidence | Interpretation |
|---|---|
| Recorded LiDAR novelty | Offline comparison of partial and later observations |
| Known-map Gazebo mission | Two waypoints; terminal error 0.0609 m |
| Shared TurtleBot3 live experiment | Outcome not verified in the retained record |
| Unknown-map exploration and return | Closed-loop validation remains open |

Known-map visibility is a proxy for information gain, not evidence of autonomous exploration in an unknown environment.

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [LILocBench + IntelX LiDAR novelty](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/).
- **Evaluation:** Replay partial and later recorded observations, score novelty.
- **Retained evidence:** [report](../../evidence/c07_two_site_recorded_novelty_2026-12-10.json) · [replay workflow](../../.github/workflows/c07-recorded-scan-novelty.yml).
- **Open scientific gate:** Executed NBV on live unknown map with return not established.
- **Boundary:** Recorded-data replay and generated Gazebo observations are separate; neither is a new physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C07 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16933978007) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->


## Closed-loop simulation — ROS 2 Jazzy / Gazebo / RViz2 / SLAM / Nav2

[New C07 live experiment](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49329282324). Its outcome and actual recording have not yet been verified. This uses the shared TurtleBot3 platform, not the dedicated fleet SDF. [Method](../../scripts/live_nav2/README.md) · [Evidence](../../docs/LIVE_NAV2_VIDEO_EVIDENCE.md).


## Recorded Gazebo motion · C07

![C07 Gazebo](robot/rendered.gif)

### What was implemented and measured — Scout

| Stage | Evidence |
|---|---|
| Method | Score candidate views under safe-view constraints and execute the chosen known-map route; compare recorded scan novelty separately. |
| Execution and result | 2 waypoints; terminal error 0.0609 m. |
| Limitations | Visibility uses a known-map proxy, not a closed-loop unknown-map exploration result. |

**Files:** [execution code](../../scripts/research_missions/run_missions.py) · [measured report](../../robots/nine_run_49313398996.json) · [run 49313398996](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49313398996) · [SDF](robot/model.sdf) · [assets](assets/) · [code](code/) · [docs](docs/) · [experiments](experiments/) · [tests](tests/).

**Data and reproduction:** [c07_intel_recorded_novelty_2026-12-10.json](../../evidence/c07_intel_recorded_novelty_2026-12-10.json) · [c07_two_site_recorded_novelty_2026-12-10.json](../../evidence/c07_two_site_recorded_novelty_2026-12-10.json). [Run the fleet](../../robots/README.md#run-one-or-more-robots) · [verify the recordings](../../scripts/rendered_fleet/extract_verified.py). The GIF contains five original frames from motion commissioning, not a video of the separate algorithm-specific mission. Full validation remains open.


Independent verification of all 5 original frames, SHA-256 digests and MCAP messages: [fleet verification report](../../robots/rendered_verification_49300308130.json). Rendering evidence does not certify a complete research mission or physical robot.

Five observed camera frames. Motion commissioning recorded scan × 27, rgb × 16. The shared batch MCAP contains 4096 messages. This simulation checks motion and sensors only.

[Frame](robot/rendered.png) · [Trajectory](robot/rendered.csv) · [Metadata](robot/rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16757482660)

### Executed native research mission in Gazebo — 2026-12-14

![Observed Gazebo mission](robot/native_mission_wheel_imu.svg)

**PASS** — 2/2 waypoints; independent final position error 0.061 m with unchanged 0.250 m gate. Wheel/IMU feedback and revised tracker; prior failure retained.

[Observed evidence](robot/native_mission_wheel_imu.json) · [ROS 2/Gazebo run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299735764)


## Scout — dedicated C07 research robot

![Scout robot design and intended function](robot/overview.svg)

**Intended mission:** Explore informative viewpoints. Sensors: imu, lidar, rgb. Dedicated Gazebo model and ROS 2 topics `/model/c07/...`.

[Robot architecture, operation and limits](robot/README.md) · [SDF](robot/model.sdf) · [ROS 2/Gazebo runs and trajectory artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

The image is a design schematic. Initial commissioning measures simulator motion and messages, not validation of the intended mission or a physical robot.

### Measured ROS 2 / Gazebo execution — 2026-12-14

![Measured Scout trajectory and speed](robot/measured_commissioning.svg)

**PASS — motion commissioning:** displacement 0.470 m, 101 world pose samples, 101 wheel odometry messages and 107 IMU messages. This is executed simulation, not physical robot data. The motion check does not establish contribution mission efficacy.

[Measured JSON](robot/measured_commissioning.json) · [Raw run artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16753839005)

![Native planned route and observed Gazebo trajectory](robot/native_mission_observed.svg)

**Native mission: FAIL.** Wheel-odometry waypoints 2/2; independent final error 0.281 m (0.250 m acceptance threshold). [Observed evidence](robot/native_mission_observed.json).



## Latest authentic-data audit — 2026-12-10

Executed 1,316 authentic preprocessed scans across Intel Research Lab and MIT CSAIL. Initial 50% per site fits nonnegative-slope linear calibration; later 50% sequential replay compares optimistic ray score, preceding novelty, prefix mean, rolling 10-scan median, within-site and cross-site calibration. Same 60 sampled beams per scan; prior map only for novelty predictor. Full per-scan evidence and source blob check. No counterfactual views, measured entropy, deployed NBV/returnability, verified sensor calibration or physical trials. Source terms and standalone CLI/CI pending. [PR #315](https://github.com/panagiotagrosdouli/DynNav/pull/315)

Remaining gate: Replay real partial scans and held-out observations; measure information gain, coverage and executed return.

Historical synthetic tests remain software controls. Current full CI and physical efficacy are not established. [Repository-wide audit](../../docs/AUTHENTIC_DATA_REPO_AUDIT_2026-12-10.md).


[Ελληνικά](README_GR.md)

## Authentic data — 2026-12-10 update

**Research objective:** Choose informative observations while maintaining returnability.

**Evidence status:** Real-office map workflow exists; generated viewpoints are not executed sensor acquisitions.

**Next scientific gate:** Replay real partial scans and held-out observations; measure information gain, coverage and executed return.

Offline observations do not establish physical robot execution. Synthetic studies remain historical/software controls, not authentic-data acceptance evidence. [Repository-wide plan](../../docs/AUTHENTIC_DATA_TRANSITION.md).


[![Module](https://img.shields.io/badge/DynNav-Contribution%2007-6f42c1)](.)
[![Topic](https://img.shields.io/badge/Topic-Active%20Exploration-0366d6)](.)
[![Status](https://img.shields.io/badge/Status-Research%20Prototype-2ea44f)](.)

**English** | [Ελληνικά](README_GR.md)

<p align="center">
  <img src="assets/next_best_view_pipeline.svg" alt="Conceptual returnability-aware next-best-view exploration pipeline" width="100%" />
</p>

<p align="center"><em>Conceptual overview. The figure is not experimental evidence, a formal exploration-optimality result, or a safety guarantee.</em></p>

> **Executed actual office map study:** [REAL_OFFICE_FRONTIER_NBV_EVIDENCE.md](REAL_OFFICE_FRONTIER_NBV_EVIDENCE.md) reports four geographically separated real-map-geometry NBV problems with 361 generated reachable frontier scores, source hashes and actual policy selections. The partial observations are synthetic and the current results do **not** prove a returnability advantage or physical robot exploration.

This contribution studies **active exploration** in unknown environments. It extends classical next-best-view selection beyond information gain and travel cost by explicitly accounting for path risk, returnability, and connectivity.

The central premise is that an informative viewpoint is not necessarily an operationally acceptable viewpoint.

---

## Research question

> **How can a robot select informative viewpoints while preserving recovery freedom, limiting risk exposure, and maintaining communication quality?**

The contribution evaluates whether candidate viewpoints should be preferred based on:

1. expected information gain;
2. travel cost;
3. path risk;
4. returnability; and
5. communication quality.

---

## Problem formulation

For candidate viewpoint \(v\), the classical score is

\[
S_{\mathrm{classic}}(v)=\frac{I(v)}{\max(C(v),\epsilon)},
\]

where \(I(v)\) is information gain and \(C(v)\) is travel cost.

The implemented safety-aware score is

\[
S_{\mathrm{safe}}(v)=
\frac{I(v)\left(1+w_R R(v)\right)\left(1+w_Q Q(v)\right)}
{\max(C(v),\epsilon)\left(1+w_P P(v)\right)},
\]

where:

- \(R(v)\in[0,1]\) is returnability;
- \(Q(v)\in[0,1]\) is connectivity;
- \(P(v)\geq0\) is path risk;
- \(w_R,w_Q,w_P\) are configurable weights.

The implementation reports both scores and records whether each candidate is selected by the classical or safety-aware policy.

---

## Interpretation of the scoring rule

The safety-aware score rewards:

- high expected information gain;
- strong returnability; and
- preserved connectivity.

It penalizes:

- long travel cost; and
- high route risk.

This is a transparent scalarization of competing objectives. It is not a proof that the selected viewpoint is globally optimal or formally safe.

---

## Repository structure

```text
07_next_best_view/
├── README.md
├── README_GR.md
├── assets/
│   └── next_best_view_pipeline.svg
├── code/
│   └── nbv_scoring.py
├── docs/
│   └── SCIENTIFIC_UPGRADE.md
├── experiments/
│   └── eval_returnability_aware_nbv.py
└── results/
    └── c07_returnability_aware_nbv.csv
```

---

## Reproducibility

Run the benchmark from the repository root:

```bash
python contributions/07_next_best_view/experiments/eval_returnability_aware_nbv.py
```

The command writes:

```text
contributions/07_next_best_view/results/c07_returnability_aware_nbv.csv
```

A reportable experiment should preserve the exact commit, candidate definitions, scoring weights, map assumptions, and random seed where applicable.

---

## Evaluation protocol

The benchmark compares synthetic viewpoint candidates representing distinct exploration trade-offs, including:

- a nearby low-information viewpoint;
- a distant high-information viewpoint;
- a bottleneck frontier;
- a balanced low-risk and returnable frontier; and
- a relay-supported frontier.

For each candidate, the benchmark records information gain, travel cost, path risk, returnability, connectivity, classical score, safety-aware score, and policy selections.

The benchmark is intended for auditability of the scoring logic. It is not equivalent to closed-loop exploration with real sensor observations.

---

## Scientific contribution

C07 reframes next-best-view selection as an **information–risk–recoverability trade-off** rather than a purely entropy-driven objective.

The contribution is stronger than choosing the largest information-gain-to-cost ratio because it asks whether the robot can safely exploit the acquired information and preserve future decision freedom after reaching the viewpoint.

---

## Limitations

1. Candidate viewpoints and their attributes are synthetically specified in the current benchmark.
2. Information gain is not computed from a full probabilistic sensor and occlusion model.
3. The score weights are manually selected.
4. Returnability and path risk depend on upstream approximations.
5. Connectivity is represented as a scalar candidate attribute.
6. The benchmark does not implement repeated sensing, map update, frontier regeneration, and closed-loop replanning.
7. A high safety-aware score does not constitute a formal safety guarantee.

---

## Research directions

Relevant extensions include:

- map-derived frontier generation;
- entropy reduction from realistic sensor models;
- occlusion and field-of-view reasoning;
- adaptive or learned scoring weights;
- Pareto-front viewpoint selection;
- uncertainty-aware returnability estimation;
- connectivity prediction along the full route; and
- closed-loop exploration under dynamic obstacles and distribution shift.

A future system should adapt exploration aggressiveness to mission phase, resource margins, uncertainty, and safe-mode state.

---

## Scientific claims

The implementation supports the following limited claims:

- classical and returnability-aware NBV scores are computed explicitly;
- risk, returnability, and connectivity can change viewpoint ranking relative to the classical information-gain policy;
- viewpoint selection decisions are auditable through per-candidate metrics; and
- the benchmark exposes the operational trade-offs encoded by the chosen weights.

It does **not** establish globally optimal exploration, guaranteed map-completion efficiency, realistic sensor performance, or certified navigation safety.

---

## Role within DynNav

C07 consumes uncertainty and map information, route risk from C03, recoverability from C04, and connectivity from C06. It can also trigger C05 safe-mode behavior when all informative candidates have weak operational margins.

---

## Citation and reproducibility

When using this module academically, report the exact commit, candidate set, scoring weights, definitions of information gain, risk, returnability and connectivity, benchmark command, and random seed.

## Recorded LiDAR novelty — 2026-12-10

[Protocol](RECORDED_SCAN_NOVELTY_PROTOCOL.md) · [Ελληνικά](RECORDED_SCAN_NOVELTY_PROTOCOL_GR.md) · [All measured-derived evaluation rows](../../evidence/c07_intel_recorded_novelty_2026-12-10.json).

Actual offline first calculation: 910 recorded Intel Research Lab FLASER scans; 455 initial, 455 sequential evaluation. 27,300 sampled valid beams in evaluation, 1,896 newly observed grid cells. MAE (cells) 17.466 for optimistic ray novelty prediction, 4.804 for preceding-scan gain, 16.478 for initial-prefix mean. Negative result: optimistic prediction is inferior to both baselines. Four original timestamp inversions retained in provenance and stable timestamp sorting used. Corrected scan poses, processed public mirror, single recorded trajectory; no measured Shannon entropy, independent ground truth, physical action, returnability benefit or alternative-view outcome. No generated observation data. Independent Python replay pending; original source bytes are not redistributed.

[C07 experimental scope and outstanding checks](../../docs/RESEARCH_PROGRESS_MATRIX.md#c07)

[Mission results and experimental scope](../../docs/PHASE2_RESULTS.md)
