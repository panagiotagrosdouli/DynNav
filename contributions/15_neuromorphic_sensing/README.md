# Contribution 15 — Neuromorphic Sensing for Low-Latency Obstacle Detection

<!-- replicated-study:start -->
**Replicated simulation test: supported.** The trained event detector reports an obstacle sooner.

Detection latency in ms with misses counted as the full remainder (lower is better): 3.25 against 29.3 for the baseline (tuned frame camera at 30 Hz); difference -26 [-29.3, -22.9], 95% CI, 200 paired units. [Protocol, limits and all results](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [DAVIS native event sample](https://rpg.ifi.uzh.ch/davis_data.html).
- **Evaluation:** Decode native asynchronous event timestamps and activity; compare separate simulator benchmark.
- **Retained evidence:** [report](../../evidence/c15_davis_event_activity_2026-12-10.json) · [replay workflow](../../.github/workflows/c15-native-events.yml).
- **Open scientific gate:** Native event-based control and labeled latency/accuracy still needed.
- **Boundary:** Recorded-data replay and generated Gazebo observations are separate; neither is a new physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C15 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18327549485) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Real event-driven LIF follow-up — 2026-12-11

[Actual DAVIS replay](../../evidence/c15_davis_lif_2026-12-11.json): 50,000 events, four time windows, explicit spiking state and learned readout. Markov has lower Brier at every horizon. Not native trained SNN or hardware timing.

## Recorded Gazebo motion · C15

![C15 Gazebo](robot/rendered.gif)

### What was implemented and measured — Pulse

| Stage | Evidence |
|---|---|
| Method | Convert RGB frame changes to simulated events; fit a regional depth proxy on C11/C24 and use bounded feedback. |
| Execution and result | C23 held-out MSE 0.308 vs 0.181 constant baseline (worse); motion error 0.04082 m. |
| Limitations | Frame differences are not native event-camera measurements; sensors have offset. |

**Files:** [execution code](../../scripts/rendered_fleet/perception.py) · [measured report](../../scripts/rendered_fleet/perception.json) · [run 49317507388](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49317507388) · [SDF](robot/model.sdf) · [docs](docs/) · [experiments](experiments/) · [tests](tests/).

**Data and reproduction:** [c15_davis_event_activity_2026-12-10.json](../../evidence/c15_davis_event_activity_2026-12-10.json). [Run the fleet](../../robots/README.md#run-one-or-more-robots) · [verify the recordings](../../scripts/rendered_fleet/extract_verified.py). The GIF contains five original frames from motion commissioning, not a video of the separate algorithm-specific mission. Full validation remains open.

Independent verification of all 5 original frames, SHA-256 digests and MCAP messages: [fleet verification report](../../robots/rendered_verification_49300308130.json). Rendering evidence does not certify a complete research mission or physical robot.

Measured scoped feedback gate: terminal error 0.04082 m ([artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49317507388/artifacts/16768972577)). Scope: Frame-difference event proxy; not physical event-camera validation.

Five observed camera frames. Motion commissioning recorded rgb × 17. The shared batch MCAP contains 3961 messages. This simulation checks motion and sensors only.

[Frame](robot/rendered.png) · [Trajectory](robot/rendered.csv) · [Metadata](robot/rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16759252324)

## Pulse — dedicated C15 research robot

![Pulse robot design and intended function](robot/overview.svg)

**Intended mission:** Process asynchronous visual events. Sensors: imu, rgb. Dedicated Gazebo model and ROS 2 topics `/model/c15/...`.

[Robot architecture, operation and limits](robot/README.md) · [SDF](robot/model.sdf) · [ROS 2/Gazebo runs and trajectory artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

The image is a design schematic. Initial commissioning measures simulator motion and messages, not validation of the intended mission or a physical robot.

### Measured ROS 2 / Gazebo execution — 2026-12-14

![Measured Pulse trajectory and speed](robot/measured_commissioning.svg)

**PASS — motion commissioning:** displacement 0.552 m, 101 world pose samples, 101 wheel odometry messages and 108 IMU messages. This is executed simulation, not physical robot data. The motion check does not establish contribution mission efficacy.

[Measured JSON](robot/measured_commissioning.json) · [Raw run artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16752659194)

[Ελληνικά](README_GR.md)

## Authentic data — 2026-12-10 update

**Research objective:** Process native event-camera measurements for navigation.

**Evidence status:** Synthetic event generation or latency tests are not native sensor data.

**Next scientific gate:** Acquire native events with timestamps and reference labels; measure latency and accuracy.

Offline observations do not establish physical robot execution. Synthetic studies remain historical/software controls, not authentic-data acceptance evidence. [Repository-wide plan](../../docs/AUTHENTIC_DATA_TRANSITION.md).

[![Module](https://img.shields.io/badge/Module-15-purple)](.) [![Type](https://img.shields.io/badge/Type-Neuromorphic%20%2F%20Bio--inspired-blue)](.) [![Status](https://img.shields.io/badge/Status-Core%20Upgraded-brightgreen)](.)

> **Critical corrected benchmarking evidence:** [TIME_ALIGNED_LATENCY_EVIDENCE.md](TIME_ALIGNED_LATENCY_EVIDENCE.md) reports the executed time-aligned six-scenario comparison. With equal frame input frequency, the existing randomly initialized SNN detected **0/6** obstacles while the frame baseline detected **6/6**. A neuromorphic latency advantage is **not demonstrated**. Both inputs were synthetic greyscale-derived events, not physical DVS sensor recordings.
> **Native-event replay protocol:** [NATIVE_EVENT_AUDIT_PROTOCOL.md](NATIVE_EVENT_AUDIT_PROTOCOL.md) adds a bounded, source-pinned DAVIS event-stream audit. New local fixture tests passed; the actual native recording replay is pending. No new detection or latency claim.

## Plain-language summary

Frame cameras observe the world in fixed snapshots.

Event cameras observe changes as they happen.

Contribution 15 explores this idea for navigation. It simulates an event camera and uses a lightweight spiking neural network style detector to identify moving obstacles with low latency.

The upgraded version adds a latency benchmark, so the contribution can test the actual claim:

> Does event-based sensing react earlier than a simple frame-based pipeline?

---

## Research Question

> **RQ15:** Does event-camera-based obstacle detection reduce reaction latency and false negatives in high-speed scenarios compared with frame-based perception?

This contribution studies:

- Dynamic Vision Sensor simulation,
- asynchronous ON/OFF events,
- event time surfaces,
- leaky integrate-and-fire neurons,
- SNN-style obstacle detection,
- moving-obstacle latency,
- false-negative behaviour.

---

## Conceptual Pipeline

```text
greyscale frames
      ↓
DVS simulator
      ↓
asynchronous ON/OFF events
      ↓
time surface representation
      ↓
SNN obstacle detector
      ↓
obstacle probability grid
      ↓
safe-mode or planner update
```

---

## Existing Components

The original C15 implementation includes:

- `DVSSimulator`,
- `DVSSimulatorConfig`,
- `DVSEvent`,
- `event_to_time_surface`,
- `LIFNeuron`,
- `SNNObstacleDetector`.

These components provide a lightweight, dependency-free simulation of event-based obstacle perception.

---

## New Upgrade Added

C15 now includes:

```text
neuromorphic_benchmark.py
```

This module evaluates detection performance using:

- detection latency,
- false-negative status,
- number of events,
- event rate per millisecond,
- maximum detection score,
- comparison against a frame-based baseline.

---

## Files

```text
15_neuromorphic_sensing/
├── README.md
├── neuromorphic_sensing.py
├── neuromorphic_benchmark.py
├── docs/
│   └── SCIENTIFIC_UPGRADE.md
├── experiments/
│   └── eval_neuromorphic_latency.py
└── results/
    └── c15_neuromorphic_latency.csv
```

---

## Quick Start

Run the new latency benchmark:

```bash
python contributions/15_neuromorphic_sensing/experiments/eval_neuromorphic_latency.py
```

This generates:

```text
contributions/15_neuromorphic_sensing/results/c15_neuromorphic_latency.csv
```

---

## Benchmark Scenarios

The benchmark compares:

| Scenario | Meaning |
|---|---|
| `slow_obstacle` | Slowly moving bright obstacle |
| `medium_obstacle` | Medium-speed moving obstacle |
| `fast_obstacle` | Fast-moving obstacle |

For each scenario, it evaluates:

- event/SNN detection,
- simple frame-based detection.

---

## Metrics

| Metric | Meaning |
|---|---|
| Detection latency | Time until detector first reports obstacle |
| False negative | Whether the obstacle was missed |
| Number of events | Total generated DVS events |
| Event rate | Events per millisecond |
| Max score | Maximum detector confidence |

---

## Scientific Contribution

The upgraded C15 contribution is not simply:

> Simulate event-camera outputs.

It is stronger:

> Evaluate whether event-based obstacle detection provides lower-latency response than frame-based detection on moving-obstacle sequences.

This makes the neuromorphic sensing claim measurable.

---

## Integration

- **Feeds into:** C03 risk-aware planning as fast local obstacle risk
- **Triggers:** C05 safe mode when event bursts indicate imminent obstacle risk
- **Can be monitored by:** C08 IDS when event rates become abnormal
- **Can update:** C12 future occupancy risk maps
- **ROS 2 integration:** publish event stream on `/dvs/events`

Recommended runtime interface:

```text
neuromorphic_output = {
    events,
    event_rate,
    time_surface,
    obstacle_probability_grid,
    detection_latency
}
```

---

## Limitations

- The benchmark uses synthetic greyscale moving obstacles.
- The SNN detector is lightweight and randomly initialized.
- The frame baseline is intentionally simple and audit-friendly.
- Real validation requires DVS hardware or event-camera datasets.
- The current detector does not yet perform learned spiking classification.

---

## Next Research Step

The strongest extension is event-triggered safe-mode activation:

```text
event burst
      ↓
obstacle probability spike
      ↓
local risk increase
      ↓
safe-mode slowdown or emergency stop
```

This would connect C15 directly to C05 and make low-latency sensing actionable.

---

## Conclusion

Contribution 15 establishes the neuromorphic sensing layer of DynNav.

The upgraded version adds explicit latency evaluation, making the contribution stronger and more experimentally grounded.

[C15 experimental scope and outstanding checks](../../docs/RESEARCH_PROGRESS_MATRIX.md#c15)

[Experimental results and limitations](../../docs/PHASE2_RESULTS.md)

## Trained readout and onset latency (30 December 2026)

The original SNN has random weights whose current stays far below the firing threshold, so it could never detect anything. A linear readout is now trained on 200 synthetic scenes and installed as input current. Obstacles enter at a random time; both detectors are tuned on the same scenes to the same false-alarm limit and scored on 600 disjoint scenes (300 with an obstacle).

| Detector | Detected | Faint obstacles | Median latency | False alarms (empty scenes) |
|---|---:|---:|---:|---:|
| Trained event SNN, 1 ms steps | 0.96 | 0.88 | 1 ms | 0.03 |
| Tuned frame change, 33 ms camera | 0.88 | 0.63 | 22 ms | 0.01 |
| Original random SNN | 0.00 | 0.00 | – | 0.00 |

The latency gap mostly reflects the modelled 33 ms camera period, and 1 ms is the resolution of the simulation. The event detector also raised more false alarms on the test scenes. Transport and inference time are not modelled, and no physical event camera was used.

```bash
python contributions/15_neuromorphic_sensing/experiments/eval_trained_onset_latency.py --out-dir /tmp/c15
```

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
