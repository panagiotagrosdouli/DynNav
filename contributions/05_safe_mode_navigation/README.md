<h1 align="center">Sentinel · C05</h1>
<p align="center"><strong>Runtime Supervision and Safe-Mode Navigation</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README_GR.md">Ελληνικά</a> · <a href="robot/README.md">Sentinel</a> · <a href="RESEARCH_DOSSIER_EN.md">Research dossier</a></p>

<p align="center"><img src="robot/research_video.gif" width="720" alt="Sentinel recorded simulation"></p>

*Recorded simulation, not physical validation.* [Provenance](robot/research_video.json)

<!-- replicated-study:start -->
**Replicated simulation test: supported.** Hysteresis reduces mode changes on noisy risk signals.

Mode changes per run (lower is better): 6.21 against 33.9 for the baseline (single threshold); difference -27.7 [-28.5, -27], 95% CI, 300 paired units. [Protocol, limits and all results](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** Dingo recorded LiDAR (2,400 scans); timestamp watchdog study (1,316 scans, 20 variants).
- **Evaluation:** Runtime supervisor state decisions; conservative clearance verification in static-wall Gazebo approach.
- **Retained evidence:** [c05_recorded_lidar_verified_2026-12-10.json](../../evidence/c05_recorded_lidar_verified_2026-12-10.json) · [watchdog study](RECORDED_TIME_GAP_EVIDENCE_2026-12-11.md).
- **Open scientific gate:** Physical stop latency, braking distance and dynamic-environment generalization not validated.
- **Boundary:** A STOP command in simulation is not evidence of physical stopping.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C05 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18328701377) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Recorded Gazebo motion · C05

| Stage | Evidence |
|---|---|
| Method | Runtime supervisor monitors LiDAR proximity and timestamp freshness; selects from {NOMINAL, CAUTIOUS, STOP} states. |
| Execution and result | Gazebo static-wall approach: 167 scans; minimum clearance 0.3172 m; final commanded velocity 0 m/s. Simulated stopped speed < 0.04 m/s. |
| Limitations | Offline decisions on recorded scans are not measured braking; physical stop latency not measured. |

**Files:** [code](code/) · [experiments](experiments/) · [results](results/) · [mission report](robot/lidar_safety_mission.json)

## Sentinel — dedicated C05 research robot

| Engineering schematic | Measured mission |
|:---:|:---:|
| ![Sentinel](robot/overview.svg) | ![Mission](robot/lidar_safety_mission.svg) |

**Intended mission:** Supervise navigation safety at runtime; switch to safe-mode when sensors indicate hazard. Sensors: lidar, imu, timestamps.

[Robot architecture, operation and limits](robot/README.md)

---

## Plain-language summary

A robot running a plan in a real environment may encounter sensor degradation, stale observations, or unexpectedly close obstacles. Standard planners continue executing even when sensor data is unreliable; a runtime supervisor can intervene before damage occurs.

Contribution 05 provides a layered supervisory architecture: a proximity proxy derived from LiDAR range data produces a risk score, a timestamp watchdog detects stale observations, and a state machine selects one of three operating modes — NOMINAL (proceed), CAUTIOUS (slow down), or STOP (halt). The supervisor also gates mission execution on returnability: if the C04 return cost exceeds a configured threshold, the supervisor switches to safe-mode return regardless of forward progress.

The key design principle is that supervision is modular and can be applied on top of any planner without modifying the underlying path computation.

---

## Research Question

> **RQ05:** How should a navigation supervisor restrict motion when observations indicate degraded operation?

This contribution studies:

- LiDAR proximity proxy as a risk score (10th-percentile valid range),
- Timestamp watchdog for stale sensor detection,
- State-machine supervision: NOMINAL / CAUTIOUS / STOP,
- Returnability gate: block mission if return cost exceeds budget,
- Safe-mode threshold ablation: effect of threshold on intervention rate,
- Paired mission supervision: compare matched supervised vs. unsupervised runs.

---

## Supervisory Architecture

```mermaid
flowchart LR
 A[LiDAR ranges + timestamps] --> B[proximity_proxy]
 B --> C[risk score + q10]
 A --> D[timestamp watchdog]
 D --> E[staleness flag]
 C --> F[SafeModeController]
 E --> F
 F --> G{SafeModeState}
 G -- NOMINAL --> H[full velocity]
 G -- CAUTIOUS --> I[reduced velocity]
 G -- STOP --> J[zero velocity]
 J --> K[ReturnabilityGate check]
 K --> L[safe-mode return path]
```

Conceptual evaluation architecture, not a certified safety system.

---

## Existing Components

| Module | Key classes / functions |
|---|---|
| `safe_mode_controller.py` | `SafeModeState`, `SafeModeConfig`, `SafeModeOutput`, `SafeModeController`, `summarize_outputs` |
| `lidar_proximity.py` | `proximity_proxy` |
| `paired_supervisor.py` | `Decision`, `PairedSupervisor` |
| `returnability_gate.py` | `ReturnabilityGate`, `gate_risk`, `supervise` |
| `risk_feed_watchdog.py` | Timestamp freshness watchdog |
| `safe_mode_threshold_ablation.py` | Threshold sensitivity analysis |
| `grid_candidate_source.py` | Grid-based candidate generation for supervised exploration |
| `mission_pair_producer.py` | Produce matched supervised/unsupervised mission pairs |

---

## Files

```text
05_safe_mode_navigation/
├── README.md
├── code/
│   ├── safe_mode_controller.py
│   ├── lidar_proximity.py
│   ├── paired_supervisor.py
│   ├── returnability_gate.py
│   ├── risk_feed_watchdog.py
│   └── safe_mode_threshold_ablation.py
├── experiments/
└── results/
```

---

## Quick Start

```bash
# Run the proximity proxy on a scan CSV
python contributions/05_safe_mode_navigation/code/lidar_proximity.py

# Ablate threshold sensitivity
python contributions/05_safe_mode_navigation/code/safe_mode_threshold_ablation.py
```

---

## Experimental Evidence

| Evaluation | Outcome |
|---|---|
| Dingo recorded LiDAR | 2,400 scans |
| Timestamp watchdog | 1,316 scans; 20 variants |
| Gazebo static-wall approach | 167 scans; minimum conservative clearance 0.3172 m |
| Final commanded velocity | 0 m/s |
| Physical braking | Not validated |

Measured simulated stopped speed was below 0.04 m/s. A STOP command is not evidence of physical stopping.

[Recorded LiDAR](../../evidence/c05_recorded_lidar_verified_2026-12-10.json) · [Watchdog study](RECORDED_TIME_GAP_EVIDENCE_2026-12-11.md) · [Mission report](robot/lidar_safety_mission.json)

---

## Metrics

| Metric | Meaning |
|---|---|
| Intervention rate | Fraction of steps where supervisor overrides planner |
| Conservative clearance | Minimum clearance when CAUTIOUS/STOP issued |
| Final velocity | Commanded speed at end of approach |
| Staleness detections | Count of timestamp watchdog triggers |
| Returnability gate activations | Count of safe-mode switches from return budget |

---

## Scientific Contribution

The key contribution over a simple threshold stop is the layered architecture: a graduated response (CAUTIOUS before STOP) reduces false positives while still halting before collision. The `ReturnabilityGate` adds a second independent safety layer that fires on topology hazard rather than proximity hazard, so the two mechanisms cover different failure modes.

---

## Integration

- **Receives:** Returnability cost from C04 (`astar_soft_I_R` output) for `ReturnabilityGate`
- **Receives:** Uncertainty magnitude from C02 for threshold calibration
- **Feeds into:** C06 connectivity planning (supervisor can disable high-risk connectivity moves)
- **Feeds into:** C09 multi-robot coordination (shared supervisor state)
- **Feeds into:** C15 neuromorphic sensing (event burst triggers CAUTIOUS state)

---

## Limitations

- Physical stop latency, braking distance and dynamic-environment generalization remain open.
- A STOP command is not evidence of physical stopping.
- Threshold values are not calibrated against measured stopping distances.
- No verified physical Sentinel trials.

---

## Next Research Step

The necessary validation is measuring actual stop latency: from LiDAR proximity below threshold to zero wheel odometry, with timestamps and independently verified obstacle distance. Without this, the supervisor is a software controller whose physical behaviour is unknown.

---

## Conclusion

Contribution 05 provides a layered runtime supervisor that combines LiDAR proximity monitoring with returnability-budget gating. Offline decisions on recorded scans verify the logic; physical braking validation is the open gate.

[Full protocols and evidence](RESEARCH_DOSSIER_EN.md) · [Fleet guide](../../robots/README.md)

## Dataset programme — retained audit

- official source: <https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/>
- remaining gate: Physical stop latency and interventions absent.

## Historical audit — 2026-12-10

Reject unsafe/stale observations and supervise stop decisions.

Recorded Dingo LiDAR workflow exists; earlier verified 20 tests / 480 scans (PR #280). Offline decisions are not measured braking.

Measure actual supervisor command/odometry stop latency with calibrated sensors and commissioned hardware.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
