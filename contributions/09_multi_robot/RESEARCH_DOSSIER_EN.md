# C09 · Convoy — Multi-Robot Coordination under Uncertainty

[Ελληνικά](README_GR.md) · [Research portfolio](../README.md) · [Convoy platform](robot/README.md)

## Research at a glance

C09 investigates decentralized coordination and proximity prediction under uncertain observations.

| Evidence | Interpretation |
|---|---|
| UTIAS MR.CLAM ranges | Chronological offline proximity evaluation |
| Gazebo route with virtual peer | Six waypoints; terminal error 0.0585 m |
| Independent interacting robots | Joint timing, deadlock and collision evaluation remains open |

A spatial route executed with a virtual peer does not establish decentralized coordination between independently controlled robots. Report minimum separation, completion rates, deadlocks and communication assumptions in future comparative experiments.

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [UTIAS MR.CLAM](https://asrl.utias.utoronto.ca/datasets/mrclam/).
- **Evaluation:** Recorded robot ranges, chronology split; proximity prediction and independent replay.
- **Retained evidence:** [report](../../evidence/c09_mrclam_recorded_ranges_2026-12-10.json) · [replay workflow](../../.github/workflows/c09-recorded-mrclam.yml).
- **Open scientific gate:** No deployed multi-robot coordination or collision ground truth.
- **Boundary:** Recorded-data replay and generated Gazebo observations are separate; neither is a new physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C09 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16934996570) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->


## Recorded Gazebo motion · C09

![C09 Gazebo](robot/rendered.gif)

### What was implemented and measured — Convoy

| Stage | Evidence |
|---|---|
| Method | Decentralized scheduling produces a spatial path, then wheel/IMU feedback executes it with one virtual peer. |
| Execution and result | 6 waypoints; terminal error 0.0585 m. |
| Limitations | No live two-robot timing, deadlock or collision validation. |

**Files:** [execution code](../../scripts/research_missions/run_missions.py) · [measured report](../../robots/nine_run_49313398996.json) · [run 49313398996](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49313398996) · [SDF](robot/model.sdf) · [code](code/) · [docs](docs/) · [experiments](experiments/) · [results](results/) · [tests](tests/).

**Data and reproduction:** [c09_c13_mrclam_alignment_excerpt_2026-12-14.json](../../evidence/c09_c13_mrclam_alignment_excerpt_2026-12-14.json) · [c09_mrclam_proximity_forecast_2026-12-10.json](../../evidence/c09_mrclam_proximity_forecast_2026-12-10.json) · [c09_mrclam_recorded_ranges_2026-12-10.json](../../evidence/c09_mrclam_recorded_ranges_2026-12-10.json). [Run the fleet](../../robots/README.md#run-one-or-more-robots) · [verify the recordings](../../scripts/rendered_fleet/extract_verified.py). The GIF contains five original frames from motion commissioning, not a video of the separate algorithm-specific mission. Full validation remains open.


Independent verification of all 5 original frames, SHA-256 digests and MCAP messages: [fleet verification report](../../robots/rendered_verification_49300308130.json). Rendering evidence does not certify a complete research mission or physical robot.

Five observed camera frames. Motion commissioning recorded scan × 28. The shared batch MCAP contains 4147 messages. This simulation checks motion and sensors only.

[Frame](robot/rendered.png) · [Trajectory](robot/rendered.csv) · [Metadata](robot/rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16757622792)

## Convoy — dedicated C09 research robot

![Convoy robot design and intended function](robot/overview.svg)

**Intended mission:** Coordinate with a second mobile robot. Sensors: imu, lidar. Dedicated Gazebo model and ROS 2 topics `/model/c09/...`.

[Robot architecture, operation and limits](robot/README.md) · [SDF](robot/model.sdf) · [ROS 2/Gazebo runs and trajectory artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

The image is a design schematic. Initial commissioning measures simulator motion and messages, not validation of the intended mission or a physical robot.

### Measured ROS 2 / Gazebo execution — 2026-12-14

![Measured Convoy trajectory and speed](robot/measured_commissioning.svg)

**PASS — motion commissioning:** displacement 0.554 m, 101 world pose samples, 101 wheel odometry messages and 107 IMU messages. This is executed simulation, not physical robot data. The motion check does not establish contribution mission efficacy.

[Measured JSON](robot/measured_commissioning.json) · [Raw run artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16753534888)



## Latest authentic-data audit — 2026-12-10

Ten complete pinned MR.CLAM pose and odometry files. Compares persistence, constant twist and recent pose velocity for all ten pairs at horizons 1/2/3 s. Causal initial observations, nearest target pose alignment, common eligible timestamps and descriptive center-distance thresholds 0.5/0.75/1 m. Per-pair and pooled metrics, optional replay trace and source blob verification. Oracle initial groundtruth, correlated observations, one session; no actual collision labels, coordination intervention, on-robot controller, or independent CLI/CI. Data terms pending. [PR #316](https://github.com/panagiotagrosdouli/DynNav/pull/316)

Remaining gate: Acquire synchronized multi-robot poses and messages; evaluate collisions, deadlocks and coordination latency.

Historical synthetic tests remain software controls. Current full CI and physical efficacy are not established. [Repository-wide audit](../../docs/AUTHENTIC_DATA_REPO_AUDIT_2026-12-10.md).


[Ελληνικά](README_GR.md)

## Authentic data — 2026-12-10 update

**Research objective:** Coordinate paths and avoid conflicts among robots.

**Evidence status:** Real multi-robot trajectories and transport evidence not established by this audit; software collision checks are separate.

**Next scientific gate:** Acquire synchronized multi-robot poses and messages; evaluate collisions, deadlocks and coordination latency.

Offline observations do not establish physical robot execution. Synthetic studies remain historical/software controls, not authentic-data acceptance evidence. [Repository-wide plan](../../docs/AUTHENTIC_DATA_TRANSITION.md).


[![Module](https://img.shields.io/badge/Module-09-purple)](.) [![Type](https://img.shields.io/badge/Type-Multi--Robot%20Systems-blue)](.) [![Status](https://img.shields.io/badge/Status-Core%20Upgraded-brightgreen)](.)

> **Executed C09 collision counterexamples:** [DISCRETE_COLLISION_VALIDATION.md](DISCRETE_COLLISION_VALIDATION.md) documents successful actual CI regression tests and the fixed scheduler: a head-on swap in a 1×2 corridor is safely refused (but deadlocks); two agents on separate synthetic routes reach their goals. This proves only discrete in-process simulator properties, **not ROS2 fleet deployment or physical robot safety**.

## Plain-language summary

A group of robots should not behave like independent robots that accidentally share the same environment.

They need to coordinate:

```text
Where is each robot going?
Will two robots collide or swap positions at the same time?
Is each robot staying within its risk budget?
Do all robots agree about the map?
```

Contribution 09 studies decentralized multi-robot coordination under uncertainty. The upgraded version adds explicit metrics for team feasibility, path conflicts, risk-budget violations, and belief disagreement.

---

## Research Question

> **RQ9:** How can multiple robots coordinate navigation under uncertainty without relying on a single central coordinator?

This contribution studies:

- decentralized path coordination,
- map and belief sharing,
- spatial-temporal path conflicts,
- team risk allocation,
- belief disagreement,
- team-level feasibility.

---

## Motivation

Multi-robot navigation can fail even when every individual robot has a valid path.

Examples:

- two robots plan to occupy the same cell at the same time,
- two robots swap positions across the same edge at the same time,
- one robot consumes more than its allocated risk budget,
- one robot has a map that disagrees with the rest of the team,
- communication delay creates inconsistent planning assumptions.

C09 makes these failures measurable.

---

## Conceptual Pipeline

```text
N robot local plans
      ↓
shared belief / map summary
      ↓
path conflict detection
      ↓
risk-budget check
      ↓
belief-disagreement check
      ↓
team feasibility verdict
```

---

## Coordination Strategies

| Strategy | Description | Scalability |
|---|---|---|
| Centralized | Single coordinator plans all paths | Low |
| Decentralized priority | Robots reserve paths by priority | Medium |
| Market-based | Robots bid for frontiers or path segments | High |
| Consensus-based | Robots agree on shared plan or belief | Medium–High |

---

## Metrics Added

| Metric | Meaning |
|---|---|
| Vertex conflict | Two robots occupy the same location at the same time |
| Edge-swap conflict | Two robots swap positions across the same edge at the same time |
| Risk-budget violation | A robot's planned risk exceeds its allocated budget |
| Belief disagreement | One robot's belief summary differs from the team majority |
| Team feasibility | True only when no conflicts, no budget violations, and no belief disagreement are detected |

---

## Files

```text
09_multi_robot/
├── README.md
├── code/
│   └── team_coordination_metrics.py
├── docs/
│   └── SCIENTIFIC_UPGRADE.md
├── experiments/
│   └── eval_team_coordination.py
└── results/
    └── c09_team_coordination.csv       # generated by the new benchmark
```

---

## Quick Start

Run the team-coordination benchmark:

```bash
python contributions/09_multi_robot/experiments/eval_team_coordination.py
```

This generates:

```text
contributions/09_multi_robot/results/c09_team_coordination.csv
```

---

## New Benchmark

The benchmark evaluates four small but interpretable scenarios:

| Scenario | Purpose |
|---|---|
| `conflicting_paths` | Detects vertex and edge-swap conflicts |
| `risk_budget_violation` | Detects robot-level risk overuse |
| `belief_disagreement` | Detects inconsistency in shared belief summaries |
| `coordinated_feasible` | Shows a clean team plan with no detected violations |

---

## Scientific Contribution

The upgraded C09 contribution is not simply:

> Multiple robots share maps and coordinate.

It is stronger:

> Multi-robot coordination is evaluated through explicit team-level feasibility metrics covering path conflicts, risk-budget allocation, and belief consistency.

This makes the module auditable and easier to connect to later swarm consensus and fault-tolerance modules.

---

## Integration

- **Uses:** C03 risk-aware planning for per-robot path risk
- **Uses:** C06 connectivity when robots act as communication relays
- **Uses:** C07 next-best-view exploration for multi-robot frontier allocation
- **Uses:** C08 trust monitoring when one robot's data becomes unreliable
- **Extended by:** C16 federated learning for fleet-wide model sharing
- **Extended by:** C26 BFT swarm consensus for fault-tolerant planning

Recommended team-plan interface:

```text
team_plan = {
    robot_id,
    timed_path,
    risk,
    allocated_risk_budget,
    belief_summary
}
```

---

## Limitations

- The current benchmark uses discrete time and grid paths.
- Belief disagreement is represented by compact hashes, not full probabilistic map comparison.
- Risk budgets are scalar and do not yet capture spatial or temporal risk distribution.
- Real deployment should model communication delay, packet loss, ROS 2 namespaces, kinodynamics, and decentralized replanning.

---

## Next Research Step

The strongest next extension is decentralized repair:

```text
conflict / risk violation / belief disagreement
      ↓
local negotiation
      ↓
revised team plan
```

This would turn C09 from a coordination evaluator into a decentralized multi-robot replanning module.

---

## Conclusion

Contribution 09 establishes the multi-robot coordination layer of DynNav.

The upgraded version makes coordination measurable by checking whether a team plan is conflict-free, risk-budget-feasible, and belief-consistent.

[C09 experimental scope and outstanding checks](../../docs/RESEARCH_PROGRESS_MATRIX.md#c09)

[Mission results and experimental scope](../../docs/PHASE2_RESULTS.md)
