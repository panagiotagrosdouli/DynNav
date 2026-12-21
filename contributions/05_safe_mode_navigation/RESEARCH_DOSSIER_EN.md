# C05 · Sentinel — Runtime Supervision and Safe-Mode Navigation

[Ελληνικά](README_GR.md) · [Research portfolio](../README.md) · [Sentinel platform](robot/README.md)

## Research at a glance

C05 investigates supervisory state transitions and fallback behavior when navigation observations or modeled risk indicate degraded operation. A stop request is a software output, not a measured physical stop.

| Evidence | Interpretation |
|---|---|
| Recorded Dingo LiDAR | Offline supervisor evaluation on 2,400 scans |
| Timestamp watchdog replay | Sensitivity to recorded sampling gaps on 1,316 scans |
| Gazebo wall approach | Scoped simulated LiDAR mission passed |
| Physical braking | Stop latency and intervention outcomes remain unvalidated |

[Controller formulation](#controller-formulation) · [Runtime outputs](#runtime-outputs) · [Reproducibility](#reproducibility)

The term safe mode identifies an operational fallback state; it does not imply a formal safety certificate or universal collision avoidance.


## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [LILocBench Dingo full-rate LiDAR](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/).
- **Evaluation:** Evaluate 2400 actual scans with safe-mode controller; retain all states and missing-sector cases.
- **Retained evidence:** [report](../../evidence/c05_recorded_lidar_verified_2026-12-10.json) · [replay workflow](../../.github/workflows/c05-full-rate-recorded-safety.yml).
- **Open scientific gate:** Physical stop latency and interventions absent.
- **Boundary:** Recorded-data replay and generated Gazebo observations are separate; neither is a new physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C05 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16933802930) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->


## Recorded timestamp watchdog follow-up — 2026-12-11

[Executed 20-variant replay](RECORDED_TIME_GAP_EVIDENCE_2026-12-11.md) on 1,316 real LiDAR scans; prior site summaries reproduced exactly. Recorded sampling gaps strongly affect watchdog stop-time diagnostics. No native ROS watchdog or physical braking validation.

## Recorded Gazebo motion · C05

![C05 Gazebo](robot/rendered.gif)

### What was implemented and measured — Sentinel

| Stage | Evidence |
|---|---|
| Method | Exercise the original safe-mode state machine in commissioning and a separate LiDAR wall-approach controller with real simulated scan feedback. |
| Execution and result | Separate LiDAR safety mission passed the scoped wall-approach gate; the initial commissioning used declared synthetic risk. |
| Limitations | No physical stop-latency, certification or universal collision avoidance claim. |

**Files:** [execution code](../../scripts/research_safety_missions/run_safety.py) · [measured report](../../robots/EXECUTED_NATIVE_AND_LIDAR_MISSIONS_2026-12-14.json) · [run 49300150589](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300150589) · [SDF](robot/model.sdf) · [assets](assets/) · [code](code/) · [docs](docs/) · [experiments](experiments/) · [results](results/) · [tests](tests/).

**Data and reproduction:** [c05_recorded_lidar_verified_2026-12-10.json](../../evidence/c05_recorded_lidar_verified_2026-12-10.json) · [c05_two_site_lidar_supervisor_2026-12-10.json](../../evidence/c05_two_site_lidar_supervisor_2026-12-10.json). [Run the fleet](../../robots/README.md#run-one-or-more-robots) · [verify the recordings](../../scripts/rendered_fleet/extract_verified.py). The GIF contains five original frames from motion commissioning, not a video of the separate algorithm-specific mission. Full validation remains open.


Independent verification of all 5 original frames, SHA-256 digests and MCAP messages: [fleet verification report](../../robots/rendered_verification_49300308130.json). Rendering evidence does not certify a complete research mission or physical robot.

Five observed camera frames. Motion commissioning recorded scan × 27. The shared batch MCAP contains 4096 messages. This simulation checks motion and sensors only.

[Frame](robot/rendered.png) · [Trajectory](robot/rendered.csv) · [Metadata](robot/rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16757482660)

### Executed native research mission in Gazebo — 2026-12-14

![Observed Gazebo mission](robot/lidar_safety_mission.svg)

**PASS** — 167 rendered LiDAR scans; minimum conservative body clearance 0.317 m, final command 0 m/s. Static straight wall approach, not general safety certification.

[Observed evidence](robot/lidar_safety_mission.json) · [ROS 2/Gazebo run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300150589)


### Actual Gazebo Harmonic rendering and ROS bag — 2026-12-14

![Sentinel actual Gazebo overhead camera frame](robot/gazebo_scene.png)

**PASS — rendered sensor commissioning.** Sensor counts during the motion check: scan: 27. MCAP bag: 2739 messages for the batch. The PNG is from an independent simulator observer camera, with SHA-256 verified on decoded bytes. Not a physical robot photograph or validation of the full autonomous mission.

[Image and sensor provenance](robot/gazebo_rendered_evidence.json) · [ROS bag and full artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299634657/artifacts/16759785742)


## Sentinel — dedicated C05 research robot

![Sentinel robot design and intended function](robot/overview.svg)

**Intended mission:** Switch speed and stop under risk. Sensors: imu, lidar. Dedicated Gazebo model and ROS 2 topics `/model/c05/...`.

[Robot architecture, operation and limits](robot/README.md) · [SDF](robot/model.sdf) · [ROS 2/Gazebo runs and trajectory artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

The image is a design schematic. Initial commissioning measures simulator motion and messages, not validation of the intended mission or a physical robot.

### Measured ROS 2 / Gazebo execution — 2026-12-14

![Measured Sentinel trajectory and speed](robot/measured_commissioning.svg)

**PASS — motion commissioning:** displacement 0.302 m, 101 world pose samples, 101 wheel odometry messages and 108 IMU messages. This is executed simulation, not physical robot data. The original C05 controller used declared synthetic risk inputs.

[Measured JSON](robot/measured_commissioning.json) · [Raw run artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16753839005)



## 2026-12-14 — New Freiburg FR079 real scan replay

[Recorded FR079 watchdog study](docs/FR079_RECORDED_WATCHDOG_2026-12-14.md): 4934 real FLASER records from a pinned full CARMEN log; q10/sector/all-min comparators, virtual deadline sensitivity and recorded timestamp gaps. Diagnostic JS only; original archive checksum reconciliation and native ROS/physical validation pending.


## 2026-12-14 — Chronological C04–C05 returnability replay

[Three-site chronological supervision](docs/CHRONOLOGICAL_RETURN_SUPERVISION_2026-12-14.md) uses ten cumulative later scan snapshots per site on the pinned Intel, MIT and Örebro logs. Compares optimistic baseline, coverage gate and two-update recovery persistence with three distance budgets. Fixed query endpoints, no future observations in decisions; all abstentions and next-snapshot violations retained. Diagnostic policy only, not native C05 or physical actuation. No new independent dataset or verified Gazebo run.


## Latest authentic-data audit — 2026-12-10

Executed on all 1,316 scans from pinned Intel Research Lab and MIT CSAIL preprocessed mirrors. Compares q10, all-beam minimum and assumed forward-sector minimum with instantaneous thresholds and standalone transcription of C05 default hysteresis. Archives site-specific state counts, critical input invariants, score disagreements and pose-derived motion context. Reproduction script checks Git blob hashes and optionally exports every scan trace. No independent collision ground truth, sensor calibration verification, original Python/ROS watchdog execution, or physical braking validation. Original dataset terms and CLI/CI pending; no raw data redistributed. [PR #313](https://github.com/panagiotagrosdouli/DynNav/pull/313)

Remaining gate: Measure actual supervisor command/odometry stop latency with calibrated sensors and commissioned hardware.

Historical synthetic tests remain software controls. Current full CI and physical efficacy are not established. [Repository-wide audit](../../docs/AUTHENTIC_DATA_REPO_AUDIT_2026-12-10.md).


[Ελληνικά](README_GR.md)

## Authentic data — 2026-12-10 update

**Research objective:** Reject unsafe/stale observations and supervise stop decisions.

**Evidence status:** Recorded Dingo LiDAR workflow exists; earlier verified 20 tests / 480 scans (PR #280). Offline decisions are not measured braking.

**Next scientific gate:** Measure actual supervisor command/odometry stop latency with calibrated sensors and commissioned hardware.

Offline observations do not establish physical robot execution. Synthetic studies remain historical/software controls, not authentic-data acceptance evidence. [Repository-wide plan](../../docs/AUTHENTIC_DATA_TRANSITION.md).


[![Module](https://img.shields.io/badge/DynNav-Contribution%2005-6f42c1)](.)
[![Topic](https://img.shields.io/badge/Topic-Runtime%20Safety%20Supervision-0366d6)](.)
[![Status](https://img.shields.io/badge/Status-Research%20Prototype-2ea44f)](.)

[Ελληνική έκδοση](README_GR.md)

<p align="center">
  <img src="assets/safe_mode_navigation_pipeline.svg" alt="Conceptual safe-mode navigation supervision pipeline" width="100%" />
</p>

<p align="center"><em>Conceptual overview. The figure is not experimental evidence, a formal safety proof, or a certified emergency-stop implementation.</em></p>

> **C05 executed real recorded Dingo LiDAR and real ROS2 Jazzy supervision:** [REAL_RECORDED_LIDAR_AND_ROS2_EVIDENCE.md](REAL_RECORDED_LIDAR_AND_ROS2_EVIDENCE.md) documents 480 actual recorded LaserScan-derived risk observations, finite-state decisions, actual ROS2 hysteresis and stale-feed watchdog, reproducible CI artifacts and clear evidence boundaries. Physical robot C05 control was **not** performed.

## Overview

Contribution 05 implements an auditable runtime supervisor that adapts navigation behaviour when risk becomes elevated or critical. The controller does not replace the planner. It changes operational commands—speed, obstacle inflation, replanning, operator alerts, and stopping—according to an explicit finite-state policy.

The implementation distinguishes three states:

- `NORMAL`: nominal navigation parameters;
- `SAFE_MODE`: conservative navigation with reduced speed and increased obstacle margin;
- `EMERGENCY_STOP`: zero commanded speed and operator alert.

The module is a research prototype for degraded-operation supervision. It must not be interpreted as a certified hardware safety controller.

---

## Research question

> **How should an autonomous robot modify its navigation behaviour when risk, uncertainty, or loss of recoverability makes nominal operation inappropriate?**

The study focuses on:

1. reliable mode activation and recovery;
2. suppression of rapid state oscillation;
3. conservative command generation;
4. emergency-stop escalation;
5. the trade-off between risk exposure and navigation efficiency.

---

## Controller formulation

Let \(r_t\) denote the runtime risk signal at time step \(t\). The supervisor uses three thresholds and temporal conditions:

- activation threshold \(r_{\mathrm{on}}\);
- recovery threshold \(r_{\mathrm{off}} < r_{\mathrm{on}}\);
- critical threshold \(r_{\mathrm{crit}} \ge r_{\mathrm{on}}\).

The principal transitions are:

```text
NORMAL -> SAFE_MODE
    risk >= risk_on_threshold for activation_steps_required steps

SAFE_MODE -> NORMAL
    risk <= risk_off_threshold for recovery_steps_required steps

ANY STATE -> EMERGENCY_STOP
    risk >= critical_threshold

EMERGENCY_STOP -> SAFE_MODE
    risk <= risk_off_threshold for recovery_steps_required steps
```

The separation between `risk_on_threshold` and `risk_off_threshold` creates hysteresis. Activation persistence, recovery persistence, and cooldown further reduce mode chattering near decision boundaries.

---

## Runtime outputs

For every update, the controller returns:

| Output | Meaning |
|---|---|
| `state` | Current supervisory state |
| `speed_scale` | Nominal, reduced, or zero commanded speed |
| `inflation_radius` | Obstacle-margin parameter associated with the state |
| `should_replan` | Whether the state transition requests replanning |
| `alert_operator` | Whether escalation requires operator notification |
| `emergency_stop` | Whether the controller is in the simulated stop state |
| `transition` | Logged state transition |

The current default configuration is defined in `SafeModeConfig` and should be reported explicitly in reproducible experiments.

---

## Repository structure

```text
05_safe_mode_navigation/
├── README.md
├── README_GR.md
├── assets/
│   └── safe_mode_navigation_pipeline.svg
├── code/
│   └── safe_mode_controller.py
├── docs/
│   └── SCIENTIFIC_UPGRADE.md
├── experiments/
│   └── eval_safe_mode_thresholds.py
└── results/
    └── c05_safe_mode_thresholds.csv
```

---

## Reproducibility

Run from the repository root:

```bash
python contributions/05_safe_mode_navigation/experiments/eval_safe_mode_thresholds.py
```

The benchmark writes:

```text
contributions/05_safe_mode_navigation/results/c05_safe_mode_thresholds.csv
```

The evaluation includes synthetic traces representing nominal noise, temporary hazards, critical spikes, and risk values that fluctuate near the switching threshold.

---

## Reported experiment

A reported ablation compares a normal policy with safe-mode behaviour.

| Metric | Normal policy | Safe mode |
|---|---:|---:|
| Total distance | 1.1 | 4.0 |
| Total risk | 1.2 | 0.4 |
| Maximum risk | 0.9 | 0.2 |
| Total cost | 4.9 | 10.4 |

Corresponding relative changes were:

| Metric | Change |
|---|---:|
| Accumulated-risk reduction | 66.7% |
| Maximum-risk reduction | 77.8% |
| Distance increase | 263.6% |
| Total-cost increase | 112.2% |

These values support a limited conclusion: the evaluated safe-mode policy reduced accumulated and peak risk, but paid a substantial efficiency cost. Safe mode is therefore a configurable risk–efficiency trade-off rather than a free performance improvement.

---

## Scientific interpretation

The contribution is stronger than a single threshold rule because it implements an explicit finite-state supervisor with:

- hysteresis;
- activation and recovery persistence;
- post-recovery cooldown;
- emergency escalation;
- transition logging; and
- trace-level summary metrics.

This makes switching behaviour measurable and auditable. It does not establish formal safety, because the risk signal, thresholds, plant dynamics, low-level controller, and stopping hardware are not jointly verified.

---

## Integration within DynNav

The supervisor can consume:

```text
safe_mode_input = {
    calibrated_uncertainty,
    path_risk,
    recoverability_score,
    ids_alert,
    mission_context
}
```

It is designed to connect:

- calibrated uncertainty from C02;
- risk-aware planning from C03;
- recoverability and irreversibility from C04;
- cyber-physical alerts from C08; and
- formal safety constraints from C18.

---

## Limitations

1. The benchmark uses synthetic risk traces for controlled evaluation.
2. Thresholds are hand-selected and may not generalize across robots or environments.
3. `EMERGENCY_STOP` is a software state, not a certified hardware stop.
4. The implementation does not model braking distance, actuator latency, or robot dynamics.
5. Reduced risk exposure does not constitute a mathematical safety guarantee.
6. Deployment requires integration with validated planners, low-level controllers, hardware interlocks, and applicable safety standards.

---

## Research directions

A natural extension is adaptive thresholding:

\[
r_{\mathrm{on},t}=f(\sigma_t^{\mathrm{cal}},R_t,\rho_t,a_t,m_t),
\]

where calibrated uncertainty, path risk, recoverability, alert state, and mission context jointly determine supervisory sensitivity. Further work should evaluate threshold robustness, transition delay, false activations, missed activations, stopping distance, and closed-loop mission outcomes.

---

## Supported claims

The available implementation and reported benchmark support the following statements:

- C05 implements a three-state runtime supervisor with hysteresis and temporal persistence.
- The evaluated safe-mode policy reduced risk exposure while increasing distance and total cost.
- State transitions and controller outputs can be logged and summarized reproducibly.

They do not support unrestricted claims that the controller guarantees collision avoidance, implements a certified emergency stop, or is safe for deployment without independent validation.

---

## Citation and reporting

Academic use should report the repository commit, controller configuration, risk-trace source, random seed, evaluation command, and hardware or simulation context. These details are necessary to distinguish software supervision results from formal or physical safety evidence.

## Authentic recorded-data audit (2026-12-10)

The [actual prior workflow](https://github.com/panagiotagrosdouli/DynNav/actions/runs/48420876479) evaluated 480 original recorded front LaserScan messages: 17 NORMAL, 9 SAFE_MODE, 454 EMERGENCY_STOP, 0 invalid frames; 20 regression tests passed. These are replay decisions, not 454 observed physical stops. The [complete retained evidence](../../evidence/c05_recorded_lidar_verified_2026-12-10.json) preserves the original aggregate and log ZIP. The [full-rate follow-up](FULL_RATE_RECORDED_PROTOCOL.md) is proposed in PR #289; its execution is blocked before runner steps, so no new measurements are claimed.

[C05 experimental scope and outstanding checks](../../docs/RESEARCH_PROGRESS_MATRIX.md#c05)

[Mission results and experimental scope](../../docs/PHASE2_RESULTS.md)
