# C08 · Guardian — Intrusion Detection and Trust-Aware Response

[Ελληνικά](README_GR.md) · [Research portfolio](../README.md) · [Guardian platform](robot/README.md)

## Research at a glance

C08 investigates defensive detection of anomalous robot telemetry and bounded supervisory responses.

| Evidence | Interpretation |
|---|---|
| NAVBOT25 labeled flows | Offline defensive evaluation |
| Dingo odometry | Recorded observations and separately declared counterfactual faults |
| Gazebo route execution | 131 nonzero linear commands modified; scoped gate passed |
| Live defensive recovery | Independent validation remains open |

Detection and response require separate evaluation. Report false-alarm rates, recall, detection delay and recovery outcomes on capture/session-disjoint data. A successful route does not establish intrusion-detection efficacy.

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [NAVBOT25 + Dingo odometry](https://zenodo.org/records/18210878).
- **Evaluation:** Offline defensive alarms, actual labeled flows and separately declared counterfactual faults.
- **Retained evidence:** [report](../../evidence/c08_c25_real_navbot25_2026-12-14.json) · [replay workflow](../../.github/workflows/c25-real-navbot.yml).
- **Open scientific gate:** Capture/session-disjoint labels and live defensive recovery missing.
- **Boundary:** Recorded-data replay and generated Gazebo observations are separate; neither is a new physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C08 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16932339901) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->


## Recorded Gazebo motion · C08

![C08 Gazebo](robot/rendered.gif)

### What was implemented and measured — Guardian

| Stage | Evidence |
|---|---|
| Method | Feed measured heading disagreement into a bounded defensive control modification; evaluate NAVBOT25 separately offline. |
| Execution and result | 131 nonzero linear commands modified in the fourteen-robot route execution; scoped gate passed. |
| Limitations | Route response does not establish detection recall, false alarms or real attack recovery. |

**Files:** [execution code](../../scripts/research_missions/feedback.py) · [measured report](../../robots/fourteen_run_49315459750.json) · [run 49315459750](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49315459750) · [SDF](robot/model.sdf) · [code](code/) · [docs](docs/) · [experiments](experiments/) · [results](results/) · [tests](tests/).

**Data and reproduction:** [c08_c25_real_navbot25_2026-12-14.json](../../evidence/c08_c25_real_navbot25_2026-12-14.json). [Run the fleet](../../robots/README.md#run-one-or-more-robots) · [verify the recordings](../../scripts/rendered_fleet/extract_verified.py). The GIF contains five original frames from motion commissioning, not a video of the separate algorithm-specific mission. Full validation remains open.


Independent verification of all 5 original frames, SHA-256 digests and MCAP messages: [fleet verification report](../../robots/rendered_verification_49300308130.json). Rendering evidence does not certify a complete research mission or physical robot.

Five observed camera frames. Motion commissioning recorded scan × 27. The shared batch MCAP contains 4096 messages. This simulation checks motion and sensors only.

[Frame](robot/rendered.png) · [Trajectory](robot/rendered.csv) · [Metadata](robot/rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16757482660)

## Guardian — dedicated C08 research robot

![Guardian robot design and intended function](robot/overview.svg)

**Intended mission:** Detect anomalous robot telemetry offline. Sensors: imu, lidar. Dedicated Gazebo model and ROS 2 topics `/model/c08/...`.

[Robot architecture, operation and limits](robot/README.md) · [SDF](robot/model.sdf) · [ROS 2/Gazebo runs and trajectory artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

The image is a design schematic. Initial commissioning measures simulator motion and messages, not validation of the intended mission or a physical robot.

### Measured ROS 2 / Gazebo execution — 2026-12-14

![Measured Guardian trajectory and speed](robot/measured_commissioning.svg)

**PASS — motion commissioning:** displacement 0.512 m, 101 world pose samples, 101 wheel odometry messages and 107 IMU messages. This is executed simulation, not physical robot data. The motion check does not establish contribution mission efficacy.

[Measured JSON](robot/measured_commissioning.json) · [Raw run artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16753534888)



## Latest authentic-data audit — 2026-12-10

Recorded Dingo IDS workflow exists; normal recordings or injected test faults do not establish detection of actual attacks. 

Remaining gate: Acquire authorized isolated labeled fault traces; measure false alarms, detection delay and recovery.

Historical synthetic tests remain software controls. Current full CI and physical efficacy are not established. [Repository-wide audit](../../docs/AUTHENTIC_DATA_REPO_AUDIT_2026-12-10.md).


[Ελληνικά](README_GR.md)

## Authentic data — 2026-12-10 update

**Research objective:** Detect anomalous observations and evaluate defensive responses.

**Evidence status:** Recorded Dingo IDS workflow exists; normal recordings or injected test faults do not establish detection of actual attacks.

**Next scientific gate:** Acquire authorized isolated labeled fault traces; measure false alarms, detection delay and recovery.

Offline observations do not establish physical robot execution. Synthetic studies remain historical/software controls, not authentic-data acceptance evidence. [Repository-wide plan](../../docs/AUTHENTIC_DATA_TRANSITION.md).


[![Module](https://img.shields.io/badge/Module-08-purple)](.) [![Type](https://img.shields.io/badge/Type-Cybersecurity%20%2F%20IDS-blue)](.) [![Status](https://img.shields.io/badge/Status-Core%20Upgraded-brightgreen)](.)

> **Executed genuine source-data IDS test:** [REAL_DINGO_OFFLINE_IDS_EVIDENCE.md](REAL_DINGO_OFFLINE_IDS_EVIDENCE.md) records actual ROS1 Dingo odometry input, separate artificial offline speed-bias injection and a **poor 521-sample detection delay**. The original bag has no verified real attack labels, and this is **not physical C08 robot control or live intrusion detection**.

> **Verified original Dingo odometry IDS and measured delay:** [REAL_DINGO_IDS_EVIDENCE.md](REAL_DINGO_IDS_EVIDENCE.md) reports the actual source-bag analysis and a counterfactual **in-memory synthetic velocity spoofing** experiment. The +0.35 m/s injection was detected after **521 samples**, which is NOT real-time physical safety evidence. The source Dingo was never controlled or attacked by C08.

## Plain-language summary

A robot should not blindly trust its sensors, localization, or external signals.

Contribution 08 adds an anomaly-based intrusion detection system for robot navigation. It monitors innovation residuals and detects abnormal behaviour that may indicate spoofing, drift, sensor failure, or adversarial interference.

The upgraded version goes one step further:

> It converts IDS evidence into trust scores, alert severities, and planner mitigation actions.

This means the IDS is not only a diagnostic module. It becomes a navigation safety input.

---

## Research Question

> **RQ8:** How can an autonomous navigation system detect degraded trust and convert cyber-physical anomalies into safe planner responses?

This contribution studies:

- innovation monitoring,
- Mahalanobis anomaly scores,
- chi-square thresholding,
- consecutive and k-of-n trigger policies,
- trust scoring,
- alert severity classification,
- safe-mode and emergency-stop recommendations.

---

## Motivation

Navigation systems can fail when the robot receives unreliable information.

Examples:

- GPS spoofing shifts the estimated pose,
- IMU drift accumulates slowly,
- LiDAR or depth data becomes corrupted,
- map updates are manipulated,
- communication links inject inconsistent information,
- localization residuals become statistically abnormal.

A planner should know when the information it uses is no longer trustworthy.

---

## Conceptual Pipeline

```text
sensor / estimator output
      ↓
innovation residual
      ↓
Mahalanobis distance / chi-square test / CUSUM-like trigger
      ↓
IDS alert
      ↓
trust score + alert severity
      ↓
planner mitigation: caution, safe mode, or emergency stop
```

---

## Detection Methods

| Method | Best For | Typical latency |
|---|---|---|
| χ² / Mahalanobis test | Single-step anomalies | 1 step |
| Consecutive trigger | Sustained abnormal residuals | few steps |
| k-of-n trigger | Noisy repeated anomalies | configurable |
| CUSUM-style monitoring | Gradual spoofing / drift | 5–20 steps |

---

## Files

```text
08_security_ids/
├── README.md
├── code/
│   ├── security_monitor.py
│   └── ids_response_policy.py
├── docs/
│   └── SCIENTIFIC_UPGRADE.md
├── experiments/
│   └── eval_ids_response_policy.py
└── results/
    └── c08_ids_response_policy.csv       # generated by the new benchmark
```

---

## Quick Start

Run the IDS response-policy benchmark:

```bash
python contributions/08_security_ids/experiments/eval_ids_response_policy.py
```

This generates:

```text
contributions/08_security_ids/results/c08_ids_response_policy.csv
```

---

## Existing Core Monitor

The existing monitor computes an innovation anomaly score:

```text
d² = νᵀ S⁻¹ ν
```

where:

- `ν` is the innovation residual,
- `S` is the innovation covariance,
- `d²` is the Mahalanobis squared distance.

The score is compared with an approximate chi-square threshold.

If anomaly evidence persists, the monitor triggers an IDS alert.

---

## New Upgrade Added

C08 now includes:

```text
code/ids_response_policy.py
```

This maps IDS monitor outputs to:

- alert severity,
- trust score,
- planner mitigation,
- explanation.

### Alert levels

| Severity | Meaning | Planner response |
|---|---|---|
| `NORMAL` | Innovation is expected | No mitigation |
| `WATCH` | Innovation is elevated | Increase caution |
| `WARNING` | IDS trigger or high anomaly evidence | Trigger safe mode |
| `CRITICAL` | Sustained or extreme anomaly | Emergency stop |

---

## Benchmark

The new benchmark evaluates scenarios such as:

- normal noise,
- elevated innovation,
- single large spike,
- gradual spoofing,
- sustained attack.

It reports:

- `d2_ratio`,
- flag rate,
- trigger status,
- trust score,
- severity,
- mitigation action.

---

## Scientific Contribution

The upgraded C08 contribution is not simply:

> Detect anomalous residuals.

It is stronger:

> Convert anomaly evidence into trust-aware navigation responses.

This closes the loop between cybersecurity monitoring and autonomous navigation behaviour.

---

## Integration

- **Triggers:** C05 safe-mode navigation
- **Modifies:** C03 risk-aware planning by lowering trust in risky information
- **Feeds into:** C14 causal risk attribution
- **Tested by:** C25 adversarial attack simulator
- **ROS 2 integration:** `cybersecurity_ros2/` nodes for real-time monitoring

Recommended runtime interface:

```text
ids_output = {
    d2,
    threshold,
    flag_rate,
    triggered,
    trust_score,
    severity,
    mitigation
}
```

---

## Limitations

- The response policy is currently rule-based.
- Thresholds should be validated per sensor and estimator.
- Synthetic benchmark outputs are useful for auditability but not enough for final deployment claims.
- Emergency stop is represented as a planner-level mitigation recommendation, not a certified hardware stop.
- IDS detection does not by itself identify root cause; C14 addresses attribution.

---

## Next Research Step

The strongest next extension is attack-conditioned mitigation:

```text
mitigation = f(sensor_type, anomaly_source, d2_ratio, attack_duration, navigation_context)
```

This would allow the system to respond differently to GPS spoofing, IMU drift, LiDAR corruption, map tampering, or communication attacks.

---

## Conclusion

Contribution 08 establishes the cyber-physical trust-monitoring layer of DynNav.

The upgraded version makes the module more useful for navigation by converting anomaly detection into explicit trust and mitigation decisions.

[C08 experimental scope and outstanding checks](../../docs/RESEARCH_PROGRESS_MATRIX.md#c08)

[Experimental results and limitations](../../docs/PHASE2_RESULTS.md)
