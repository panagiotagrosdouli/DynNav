# Contribution 18 — Formal Safety Shields

<!-- replicated-study:start -->
**Replicated simulation test: supported.** The barrier filter prevents collisions in discrete time with motion noise.

Collision (lower is better): 0 against 0.875 for the baseline (unfiltered goal seeking); difference -0.875 [-0.92, -0.83], 95% CI, 200 paired units. [Protocol, limits and all results](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [MR.CLAM groundtruth + Dingo/LiDAR](https://asrl.utias.utoronto.ca/datasets/mrclam/).
- **Evaluation:** Recorded instantaneous point-velocity CBF diagnostic; new original Python replay requested.
- **Retained evidence:** [report](../../evidence/c18_mrclam_recorded_cbf_2026-12-14.json) · [replay workflow](../../.github/workflows/c18-ros2-cbf-gate.yml).
- **Open scientific gate:** Physical dynamics, obstacle velocity and actuator bounds not established.
- **Boundary:** Recorded-data replay and generated Gazebo observations are separate; neither is a new physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C18 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18328342908) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Recorded Gazebo motion · C18

![C18 Gazebo](robot/rendered.gif)

### What was implemented and measured — Shield

| Stage | Evidence |
|---|---|
| Method | Apply the bounded safety controller to a LiDAR wall approach; separately test point-robot constraint projections on recorded MR.CLAM poses. |
| Execution and result | Scoped LiDAR gate passed; 230 robot snapshots per radius in the separate recorded diagnostic were feasible. |
| Limitations | No physical dynamics/actuator validation or certified safety guarantee. |

**Files:** [implementation or weights](../../scripts/research_safety_missions/run_safety.py) · [measured report](../../robots/EXECUTED_NATIVE_AND_LIDAR_MISSIONS_2026-12-14.json) · [run 49300150589](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300150589) · [SDF](robot/model.sdf) · [docs](docs/) · [experiments](experiments/) · [tests](tests/).

**Data and reproduction:** [c18_mrclam_recorded_cbf_2026-12-14.json](../../evidence/c18_mrclam_recorded_cbf_2026-12-14.json). [Run the fleet](../../robots/README.md#run-one-or-more-robots) · [verify the recordings](../../scripts/rendered_fleet/extract_verified.py). The GIF contains five original frames from motion commissioning, not a video of the separate algorithm-specific mission. Full validation remains open.

Independent verification of all 5 original frames, SHA-256 digests and MCAP messages: [fleet verification report](../../robots/rendered_verification_49300308130.json). Rendering evidence does not certify a complete research mission or physical robot.

Five observed camera frames. Motion commissioning recorded scan × 27. The shared batch MCAP contains 4015 messages. This simulation checks motion and sensors only.

[Frame](robot/rendered.png) · [Trajectory](robot/rendered.csv) · [Metadata](robot/rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16759187229)

### Executed native research mission in Gazebo — 2026-12-14

![Observed Gazebo mission](robot/lidar_safety_mission.svg)

**PASS** — 167 rendered LiDAR scans; minimum conservative body clearance 0.271 m, final command 0 m/s. Static straight wall approach, not general safety certification.

[Observed evidence](robot/lidar_safety_mission.json) · [ROS 2/Gazebo run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300150589)

## Shield — dedicated C18 research robot

![Shield robot design and intended function](robot/overview.svg)

**Intended mission:** Enforce a formal command safety gate. Sensors: imu, lidar. Dedicated Gazebo model and ROS 2 topics `/model/c18/...`.

[Robot architecture, operation and limits](robot/README.md) · [SDF](robot/model.sdf) · [ROS 2/Gazebo runs and trajectory artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

The image is a design schematic. Initial commissioning measures simulator motion and messages, not validation of the intended mission or a physical robot.

### Measured ROS 2 / Gazebo execution — 2026-12-14

![Measured Shield trajectory and speed](robot/measured_commissioning.svg)

**PASS — motion commissioning:** displacement 0.682 m, 101 world pose samples, 101 wheel odometry messages and 108 IMU messages. This is executed simulation, not physical robot data. The motion check does not establish contribution mission efficacy.

[Measured JSON](robot/measured_commissioning.json) · [Raw run artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16752659194)

[Ελληνικά](README_GR.md)

## Authentic data — 2026-12-10 update

**Research objective:** Check safety constraints under explicit dynamics assumptions.

**Evidence status:** Formal and numerical checks are separate from physical validity of model assumptions.

**Next scientific gate:** Measure dynamics, actuator bounds and disturbances; validate assumptions and feasibility in commissioned tests.

Offline observations do not establish physical robot execution. Synthetic studies remain historical/software controls, not authentic-data acceptance evidence. [Repository-wide plan](../../docs/AUTHENTIC_DATA_TRANSITION.md).

[![Module](https://img.shields.io/badge/Module-18-purple)](.) [![Type](https://img.shields.io/badge/Type-Formal%20Methods-blue)](.) [![Status](https://img.shields.io/badge/Status-Core%20Upgraded-brightgreen)](.)

> **CBF feasibility correction:** [CBF_FEASIBILITY_REPORT.md](CBF_FEASIBILITY_REPORT.md) documents the validated 2D instantaneous constraint solver, infeasible-state fail-closed reporting, randomized tests, and why this is **not a formal proof of physical robot safety**.

## Plain-language summary

A robot planner can make mistakes.

A safety shield sits between the planner and the robot actuators and checks:

```text
Is this command safe to execute right now?
Will it violate obstacle-distance or temporal safety constraints?
If unsafe, how should the command be minimally corrected?
```

Contribution 18 implements runtime safety shielding with Signal Temporal Logic and Control Barrier Functions.

The upgraded version adds a stress-test benchmark comparing shielded and unshielded execution.

---

## Research Question

> **RQ18:** Do STL+CBF safety shields reduce runtime constraint violations without excessive correction cost or navigation-efficiency loss?

This contribution studies:

- Signal Temporal Logic monitoring,
- STL robustness values,
- Control Barrier Function command filtering,
- minimum-distance constraints,
- shield intervention rate,
- command correction cost,
- safety-efficiency trade-offs.

---

## Conceptual Pipeline

```text
planner command
      ↓
STL monitor evaluates trajectory safety
      ↓
CBF filter checks immediate obstacle safety
      ↓
unsafe command is minimally corrected
      ↓
safe command sent to robot
```

---

## Existing Components

The original C18 implementation includes:

- `STLFormula`,
- `STLAtom`,
- `STLAlways`,
- `STLEventually`,
- `STLAnd`,
- `STLOr`,
- `STLMonitor`,
- `CBFConfig`,
- `CBFSafetyFilter`,
- `SafetyShield`.

---

## CBF Condition

The implemented CBF condition is:

```text
∇h(x) · u + α h(x) ≥ 0
```

where:

```text
h(x) = ||robot - obstacle|| - safety_radius
```

If the condition is violated, the velocity command is corrected toward the safe set.

---

## New Upgrade Added

C18 now includes:

```text
shield_evaluator.py
```

This evaluator reports:

- minimum obstacle distance,
- safety violation count,
- mean correction norm,
- total path length,
- final goal distance,
- minimum STL robustness,
- shield intervention rate.

---

## Files

```text
18_formal_safety_shields/
├── README.md
├── formal_safety_shields.py
├── shield_evaluator.py
├── docs/
│   └── SCIENTIFIC_UPGRADE.md
├── experiments/
│   ├── eval_safety_shields.py
│   └── eval_shield_stress_test.py
└── results/
    ├── shield_eval.csv
    └── c18_shield_stress_test.csv
```

---

## Quick Start

Run the existing evaluation:

```bash
python contributions/18_formal_safety_shields/experiments/eval_safety_shields.py \
    --n_episodes 50 \
    --out_csv contributions/18_formal_safety_shields/results/shield_eval.csv
```

Run the new stress-test benchmark:

```bash
python contributions/18_formal_safety_shields/experiments/eval_shield_stress_test.py
```

This generates:

```text
contributions/18_formal_safety_shields/results/c18_shield_stress_test.csv
```

---

## Stress-Test Scenarios

| Scenario | Purpose |
|---|---|
| `single_obstacle_direct` | Planner command points directly through an obstacle |
| `narrow_gap` | Robot must pass between nearby obstacles |
| `offset_hazard` | Obstacle is near the nominal route |

Each scenario is evaluated with and without the safety shield.

---

## Metrics

| Metric | Meaning |
|---|---|
| Safety violations | Number of steps below safety radius |
| Minimum obstacle distance | Closest approach to any obstacle |
| Mean correction norm | Average magnitude of command modification |
| Total path length | Executed trajectory length |
| Final goal distance | Remaining distance to goal |
| Minimum STL robustness | Worst temporal-logic robustness margin |
| Intervention rate | Fraction of steps where the shield modified the command |

---

## Scientific Contribution

The upgraded C18 contribution is not simply:

> Add a safety filter to planner commands.

It is stronger:

> Evaluate the safety filter under stress-test scenarios using violation, robustness, correction-cost, and efficiency metrics.

This makes formal shielding experimentally auditable.

---

## Integration

- **Wraps:** any planner command from C01, C03, C07, C13, C21, or C22
- **Complements:** C05 safe mode for higher-level behavioural fallback
- **Uses:** C04 recoverability when deciding whether to continue or stop
- **Can tighten under:** C08 IDS alerts or low trust
- **Can consume:** C12 predicted future occupancy as dynamic obstacles

Recommended runtime interface:

```text
shield_input = {
    desired_velocity,
    robot_position,
    obstacles,
    robot_state,
    stl_specs,
    safety_radius
}
```

---

## Limitations

- The CBF filter uses a lightweight gradient-projection approximation, not a production QP solver.
- The robot is modeled as a point robot.
- Dynamics, actuator limits, latency, and perception uncertainty are simplified.
- Stress-test scenarios are synthetic.
- A software shield does not replace certified hardware emergency stop.

---

## Next Research Step

The strongest extension is risk-adaptive shielding:

```text
uncertainty / risk / IDS alert rises
      ↓
tighten safety radius and STL robustness margin
      ↓
more conservative runtime command filtering
```

This would connect C18 directly to C02, C03, C05, and C08.

---

## Conclusion

Contribution 18 establishes the formal runtime safety layer of DynNav.

The upgraded version makes the contribution more research-ready by evaluating shield effectiveness and cost under explicit stress-test conditions.

[C18 experimental scope and outstanding checks](../../docs/RESEARCH_PROGRESS_MATRIX.md#c18)

[Mission results and experimental scope](../../docs/PHASE2_RESULTS.md)

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
