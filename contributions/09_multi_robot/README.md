<h1 align="center">Convoy · C09</h1>
<p align="center"><strong>Multi-Robot Coordination under Uncertainty</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README_GR.md">Ελληνικά</a> · <a href="robot/README.md">Convoy</a> · <a href="RESEARCH_DOSSIER_EN.md">Research dossier</a></p>

<p align="center"><img src="robot/research_video.gif" width="720" alt="Convoy recorded simulation"></p>

*Recorded simulation, not physical validation.* [Provenance](robot/research_video.json)

<!-- replicated-study:start -->
**Replicated simulation test: supported.** Decentralized yielding completes more six-robot tasks without conflict.

All robots arrive without conflict (higher is better): 0.97 against 0.29 for the baseline (independent shortest paths); difference 0.68 [0.615, 0.745], 95% CI, 200 paired units. [Protocol, limits and all results](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [MR.CLAM five robot pose streams](https://asrl.utias.utoronto.ca/datasets/mrclam/).
- **Evaluation:** Offline proximity forecast on five robots, ten pairs; six-waypoint Gazebo mission with virtual peer; terminal error 0.0585 m.
- **Retained evidence:** [ranges report](../../evidence/c09_mrclam_recorded_ranges_2026-12-10.json) · [proximity forecast](../../evidence/c09_mrclam_proximity_forecast_2026-12-10.json).
- **Open scientific gate:** No deployed multi-robot coordination or collision ground truth.
- **Boundary:** MR.CLAM replay and simulated virtual peer are separate; neither is a live multi-robot DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C09 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18328238646) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Recorded Gazebo motion · C09

### What was implemented and measured — Convoy

| Stage | Evidence |
|---|---|
| Method | Decentralized A* with priority-based reservation; memory-aware planner with failure memory map; virtual peer broadcast |
| Execution and result | Six waypoints completed; terminal error 0.0585 m; five MR.CLAM robot pairs evaluated offline |
| Limitations | Virtual peer only; real simultaneous multi-robot coordination pending |

**Files:** [code](code/) · [experiments](experiments/) · [tests](tests/) · [SDF](robot/model.sdf).

**Data and reproduction:** [c09_mrclam_recorded_ranges_2026-12-10.json](../../evidence/c09_mrclam_recorded_ranges_2026-12-10.json).

## Convoy — dedicated C09 research robot

![Convoy robot design and intended function](robot/overview.svg)

**Intended mission:** Coordinate with peer robots under uncertain sensing.

| Engineering schematic | Measured simulated motion |
|:---:|:---:|
| ![Convoy](robot/overview.svg) | ![Trajectory](robot/measured_commissioning.svg) |

[Robot architecture, operation and limits](robot/README.md) · [Fleet guide](../../robots/README.md).

[Ελληνικά](README_GR.md)

## Plain-language summary

When multiple robots operate in the same environment, their paths can collide even if each robot navigates correctly on its own. The challenge is coordination: how should robots share information about their intentions without a central controller?

Contribution 09 implements decentralized multi-robot navigation where each robot plans independently using A* and shares its position and next waypoint with neighbours within communication range. A priority-based reservation scheme (lower robot ID has priority) resolves path conflicts without central arbitration.

Additionally, a memory-aware planner augments each robot's cost function with a failure memory map — regions where the robot or its peers previously failed receive higher traversal costs, steering future plans away from known hazardous areas.

---

## Research Question

> **RQ09:** Can decentralized priority-based path coordination reduce multi-robot conflicts compared with independent planning, without requiring a central controller?

This contribution studies:

- decentralized path planning with local communication,
- priority-based reservation and conflict resolution,
- risk sharing among robots via local risk maps,
- memory-aware A* planner with failure memory,
- multi-robot disagreement detection,
- risk budget allocation across a robot team,
- team-level feasibility metrics.

---

## Conceptual Pipeline

```text
each robot independently:
  occupancy grid + peer broadcasts
        ↓
  RobotAgent.plan_path()   (A* with priority reservations)
        ↓
  MemoryAwareAStar          (adds failure memory cost δ_M)
        ↓
  broadcast (position, intent) to neighbours in comm_range
        ↓
  receive peer risk updates → merge into local risk map
        ↓
  execute step, record outcome to FailureMemoryMap

team-level:
  CoordinationReport = check_coordination(plans)
```

---

## Existing Components

| Class / Function | File | Purpose |
|---|---|---|
| `RobotAgent` | `decentralized_nav.py` | Individual robot with A*, communication and replanning |
| `DecentralizedFleet` | `decentralized_nav.py` | Runs N robots in a shared grid, step-by-step |
| `MemoryAwareAStar` | `memory_aware_planner.py` | A* augmented with failure memory penalty δ_M |
| `MemoryWeights` | `memory_aware_planner.py` | α_L (path), β_R (risk), δ_M (memory) weights |
| `MultiRobotCoverageSim` | `multi_robot_coverage_sim.py` | Coverage simulation for a robot fleet |
| `MultiRobotDisagreement` | `multi_robot_disagreement.py` | Detects belief disagreement between robots |
| `MultiRobotRiskAllocation` | `multi_robot_risk_allocation.py` | Allocates risk budget across robot team |
| `MultiRobotSafeModeDemo` | `multi_robot_safe_mode_demo.py` | Demonstrates coordinated safe-mode activation |
| `MultiRobotUncertainty` | `multi_robot_uncertainty.py` | Shared uncertainty model for robot fleet |
| `TeamCoordinationMetrics` | `team_coordination_metrics.py` | Spatial-temporal conflict, risk budget, feasibility |
| `RobotPlan` | `team_coordination_metrics.py` | Frozen plan record: path, risk, budget, belief hash |
| `CoordinationReport` | `team_coordination_metrics.py` | Team-level coordination quality report |

---

## Files

```text
09_multi_robot/
├── README.md
├── code/
│   ├── decentralized_nav.py
│   ├── memory_aware_planner.py
│   ├── multi_robot_coverage_sim.py
│   ├── multi_robot_disagreement.py
│   ├── multi_robot_risk_allocation.py
│   ├── multi_robot_safe_mode_demo.py
│   ├── multi_robot_safe_mode_experiment.py
│   ├── multi_robot_safe_mode_logged.py
│   ├── multi_robot_uncertainty.py
│   └── team_coordination_metrics.py
├── experiments/
├── results/
├── robot/
└── tests/
```

---

## Quick Start

```bash
# Run multi-robot coordination experiment
python contributions/09_multi_robot/experiments/eval_multi_robot_coordination.py

# Run unit tests
pytest contributions/09_multi_robot/tests/ -v
```

---

## Metrics

| Metric | Meaning |
|---|---|
| d_min | Minimum inter-robot separation over all time steps |
| Completion rate | Fraction of robots that reached their goal |
| Deadlock count | Runs where robots stopped making progress |
| Replans | Number of times each robot had to replan |
| Team feasibility | Whether the full plan set is conflict-free |
| Risk budget compliance | Whether each robot stays within its allocated risk |
| Disagreement score | Divergence between robot belief summaries |

---

## Scientific Contribution

The C09 contribution is not simply:

> Run multiple robots in a shared environment.

It is stronger:

> Implement decentralized coordination with priority-based reservations, failure memory sharing, and team-level coordination metrics — making multi-robot safety measurable without a central controller.

The memory-aware planner is a direct extension of the DynNav core: failure memories are shared across robots, so the team collectively learns which regions are hazardous.

---

## Integration

- **Feeds into:** C05 safe-mode coordination when multiple robots need to return simultaneously
- **Uses:** core `FailureMemoryMap` from `utils/` for shared failure memory
- **Augments:** C04 returnability with multi-robot escape route analysis
- **Can be monitored by:** C08 IDS for inter-robot spoofing or coordination attacks
- **Scales with:** C02 calibrated uncertainty for per-robot position belief

Recommended runtime interface:

```text
fleet_output = {
    robot_plans: list[RobotPlan],
    coordination_report: CoordinationReport,
    shared_risk_map: np.ndarray,
    alarm_robots: list[int]  # robots in safe mode
}
```

---

## Limitations

- Coordination uses a simulated virtual peer, not real simultaneous ROS 2 robots.
- Priority ordering (lower ID wins) is a heuristic; deadlock scenarios remain possible.
- Communication range is a parameter; real radio range and packet loss are not modelled.
- MR.CLAM evaluation uses offline recorded poses, not live coordination.
- Physical multi-robot DynNav validation is not established.

---

## Next Research Step

The strongest extension is risk-budget-aware coordination:

```text
each robot computes its C04 returnability score
      ↓
team risk allocator assigns budgets proportional to returnability
      ↓
robots near irrecoverable states yield priority
      ↓
team-level returnability guarantee
```

This would connect C09 directly to C04 returnability theory and C05 safe-mode coordination.

---

## Conclusion

Contribution 09 extends DynNav from single-robot to multi-robot operation with decentralized coordination, shared failure memory, and measurable team-level safety metrics.

The key insight is that failure memory is a team resource: when one robot discovers a hazardous region, all robots should benefit from that knowledge.

[Research dossier](RESEARCH_DOSSIER_EN.md) · [MR.CLAM evidence](../../evidence/c09_mrclam_recorded_ranges_2026-12-10.json)

## Dataset programme — retained audit

- official source: <https://asrl.utias.utoronto.ca/datasets/mrclam/>
- remaining gate: No deployed multi-robot coordination or collision ground truth.

## Historical audit — 2026-12-10

Coordinate paths and avoid conflicts among robots.

Real multi-robot trajectories and transport evidence not established by this audit; software collision checks are separate.

Acquire synchronized multi-robot poses and messages; evaluate collisions, deadlocks and coordination latency.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
