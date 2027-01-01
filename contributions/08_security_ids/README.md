<h1 align="center">Guardian · C08</h1>
<p align="center"><strong>Intrusion Detection and Trust-Aware Response</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README_GR.md">Ελληνικά</a> · <a href="robot/README.md">Guardian</a> · <a href="RESEARCH_DOSSIER_EN.md">Research dossier</a></p>

<p align="center"><img src="robot/research_video.gif" width="720" alt="Guardian recorded simulation"></p>

*Recorded simulation, not physical validation.* [Provenance](robot/research_video.json)

<!-- replicated-study:start -->
**Replicated simulation test: supported.** CUSUM detects a constant bias sooner.

Steps to alarm at equal false-alarm rate (lower is better): 12.6 against 40.6 for the baseline (single-sample threshold); difference -28 [-29.9, -26], 95% CI, 400 paired units. [Protocol, limits and all results](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [NAVBOT25 dataset](https://zenodo.org/records/18210878).
- **Evaluation:** Offline detection evaluation on labeled Dingo telemetry and separately declared counterfactual faults; 131 nonzero linear commands modified in Gazebo.
- **Retained evidence:** [NAVBOT25 report](../../evidence/c08_c25_real_navbot25_2026-12-14.json) · [IDS workflow](../../.github/workflows/c08-recorded-dingo-ids.yml).
- **Open scientific gate:** Authorized capture-disjoint labels and live defensive recovery still needed.
- **Boundary:** Recorded-data replay and simulated attack injection are separate; neither is a new physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C08 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18329000274) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Recorded Gazebo motion · C08

### What was implemented and measured — Guardian

| Stage | Evidence |
|---|---|
| Method | CUSUM detector on UKF innovation sequence; attack injector replays / biases clean measurements |
| Execution and result | 131 nonzero linear commands modified; detection alarm triggered on injected step-bias |
| Limitations | Declared counterfactual faults; not externally authorized capture-disjoint attacks |

**Files:** [code](code/) · [experiments](experiments/) · [tests](tests/) · [SDF](robot/model.sdf).

**Data and reproduction:** [c08_c25_real_navbot25_2026-12-14.json](../../evidence/c08_c25_real_navbot25_2026-12-14.json).

## Guardian — dedicated C08 research robot

![Guardian robot design and intended function](robot/overview.svg)

**Intended mission:** Detect anomalous sensor telemetry and trigger defensive responses.

| Engineering schematic | Measured simulated motion |
|:---:|:---:|
| ![Guardian](robot/overview.svg) | ![Trajectory](robot/measured_commissioning.svg) |

[Robot architecture, operation and limits](robot/README.md) · [Fleet guide](../../robots/README.md).

[Ελληνικά](README_GR.md)

## Plain-language summary

Robots that navigate in unknown environments may experience sensor anomalies: GPS spoofing, LiDAR occlusion attacks, or motor-command injection. Without detection, the robot continues to execute plans based on corrupted sensor data.

Contribution 08 adds a security monitoring layer to DynNav. The detector tracks the innovation sequence from the state estimator (UKF) and raises an alarm when the residuals deviate beyond what normal sensor noise would produce.

When an alarm triggers, the robot switches to a defensive response: it increases risk weights for nearby cells and may activate safe-mode return (Contribution 05). The system is thus attack-aware rather than attack-blind.

---

## Research Question

> **RQ08:** Can CUSUM-based anomaly detection on UKF innovations identify sensor attacks with low delay and false-positive rate without access to the attack signal?

This contribution studies:

- UKF innovation sequences as attack signals,
- two-sided CUSUM detectors,
- attack injection models (replay, step bias, ramp bias, burst noise),
- detection delay and alarm rate,
- trust-aware cost shaping after detection,
- IDS mitigation policy (safe mode activation).

---

## Conceptual Pipeline

```text
raw sensor measurements
        ↓
AttackInjector (optional — for evaluation)
        ↓
AttackAwareUKF (state estimator)
        ↓
innovation z_t = y_t − ŷ_t
        ↓
CUSUMDetector
  S_t = max(0, S_{t−1} + z_t − k)
  alarm if S_t > h
        ↓
IDSCostShaper / IDSMitigationPolicy
        ↓
risk-weighted planner update
```

---

## Existing Components

| Class / Function | File | Purpose |
|---|---|---|
| `CUSUMDetector` | `cusum_detector.py` | Two-sided CUSUM on scalar innovation sequences |
| `CUSUMConfig` | `cusum_detector.py` | Slack k, threshold h, noise sigma |
| `CUSUMState` | `cusum_detector.py` | Running S_pos, S_neg, alarm flag, step count |
| `AttackInjector` | `attack_injector.py` | Injects replay / step-bias / ramp-bias / burst-noise attacks |
| `AttackConfig` | `attack_injector.py` | Attack mode and parameters |
| `AttackAwareUKF` | `attack_aware_ukf.py` | UKF with CUSUM integration and chi-square gating |
| `SecurityMonitor` | `security_monitor.py` | High-level monitor combining CUSUM + response |
| `SecurityMonitorCUSUM` | `security_monitor_cusum.py` | CUSUM-specific security monitor variant |
| `IDSCostShaper` | `ids_cost_shaping.py` | Increases planner edge costs when alarm is active |
| `IDSMitigationPolicy` | `ids_mitigation_policy.py` | Decides response (increase risk / safe mode) |
| `IDSResponsePolicy` | `ids_response_policy.py` | Maps alarm state to robot action |

---

## Files

```text
08_security_ids/
├── README.md
├── code/
│   ├── cusum_detector.py
│   ├── attack_injector.py
│   ├── attack_aware_ukf.py
│   ├── security_monitor.py
│   ├── security_monitor_cusum.py
│   ├── ids_cost_shaping.py
│   ├── ids_mitigation_policy.py
│   └── ids_response_policy.py
├── experiments/
├── results/
├── robot/
└── tests/
```

---

## Quick Start

```bash
# Run C08 IDS detection experiment
python contributions/08_security_ids/experiments/eval_ids_detection.py

# Run unit tests
pytest contributions/08_security_ids/tests/ -v
```

---

## Metrics

| Metric | Meaning |
|---|---|
| Detection recall | TP / (TP + FN) — fraction of attacks detected |
| False-positive rate | FP / (FP + TN) — alarm rate under clean conditions |
| Detection delay | Steps from attack start to first alarm |
| S_pos / S_neg | Running CUSUM statistics |
| n_alarms | Total alarm events in a run |

---

## Scientific Contribution

The C08 contribution is not simply:

> Detect anomalies in robot sensor data.

It is stronger:

> Apply two-sided CUSUM detection to UKF innovation sequences and use the alarm signal to reshape planner risk weights and trigger safe-mode responses — making the navigation system attack-aware at the planning level.

This closes the loop between detection and action: a detected attack directly affects the cost function used for replanning.

---

## Integration

- **Feeds into:** C05 safe-mode navigation when alarm triggers
- **Uses:** C02 uncertainty calibration to set normal innovation variance σ
- **Augments:** core UKF (dynnav/state_estimation/) with attack awareness
- **Monitors:** C09 multi-robot coordination for inter-robot spoofing
- **Can trigger:** C04 returnability check if the attack compromises escape routes

Recommended runtime interface:

```text
ids_output = {
    alarm: bool,
    S_pos: float,
    S_neg: float,
    n_alarms: int,
    cost_scale: float,  # from IDSCostShaper
    response: str       # "normal" | "elevated_risk" | "safe_mode"
}
```

---

## Limitations

- The evaluation uses declared / simulated attacks, not externally authorized real attacks.
- CUSUM is tuned for scalar innovations; multi-dimensional sensor fusion needs vector extension.
- False-positive rate depends heavily on correct noise sigma calibration.
- Recovery measurement after alarm is not yet independently validated.
- Physical DynNav security validation is not established.

---

## Next Research Step

The strongest extension is alarm-conditioned replanning:

```text
CUSUM alarm
      ↓
estimate corrupted observation window
      ↓
retroactively re-weight map cells seen during attack
      ↓
trigger full A* replan with updated risk map
```

This would connect C08 directly to C03 belief-risk planning and C04 returnability.

---

## Conclusion

Contribution 08 adds an intrusion-detection layer to DynNav that makes sensor attacks visible to the planner rather than transparent to it.

The CUSUM-UKF integration provides a principled statistical basis for detecting drift attacks with configurable sensitivity, and the IDS mitigation policy closes the loop between detection and defensive replanning.

[Research dossier](RESEARCH_DOSSIER_EN.md) · [NAVBOT25 evidence](../../evidence/c08_c25_real_navbot25_2026-12-14.json)

## Dataset programme — retained audit

- official source: <https://zenodo.org/records/18210878>
- remaining gate: Capture/session-disjoint labels and live defensive recovery missing.

## Historical audit — 2026-12-10

Detect anomalous observations and evaluate defensive responses.

Recorded Dingo IDS workflow exists; normal recordings or injected test faults do not establish detection of actual attacks.

Acquire authorized isolated labeled fault traces; measure false alarms, detection delay and recovery.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
