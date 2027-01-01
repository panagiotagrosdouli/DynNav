<h1 align="center">Odysseus · C04</h1>
<p align="center"><strong>Irreversibility and Returnability</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README_GR.md">Ελληνικά</a> · <a href="../README.md">DynNav</a> · <a href="robot/README.md">Odysseus</a> · <a href="RESEARCH_DOSSIER_EN.md">Research dossier</a></p>

<p align="center"><img src="robot/rendered.gif" width="480" alt="Odysseus Gazebo motion commissioning"></p>

*Five Gazebo motion-commissioning frames, not a complete research mission.* [Metadata](robot/rendered.json)

<!-- replicated-study:start -->
**Replicated simulation test: not shown.** Planning with irreversibility and return maps built from a noisy risk estimate keeps a way back more often when used cells may close.

Probability that a way back remains (higher is better): 0.628 against 0.633 for the baseline (shortest path); difference -0.00455 [-0.0118, 0.00242], 95% CI, 200 paired units. [Protocol, limits and all results](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

**Follow-up, new method on unused seeds: supported, but too small to matter.** When the round trip must fit an energy budget, choosing among routes by simulated closures fits it in 56.8% of cases against 55.4% for the shortest route (300 pairs, never worse). Giving the same search the true risk changes nothing on average, so a better risk estimate is not what it lacks. [Method and limits](../../research_experiments/followup/README.md).

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [LILocBench LiDAR scans](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/) — Intel, MIT CSAIL, Örebro sites.
- **Evaluation:** Returnability under vertex deletion on recorded occupancy maps; minimum-cut analysis.
- **Retained evidence:** [c04_real_recorded_changes_2026-12-10.json](../../evidence/c04_real_recorded_changes_2026-12-10.json).
- **Open scientific gate:** No controlled action-triggered closure labels or actual physical return trials.
- **Boundary:** Graph-reachability analysis on recorded maps is not physical robot return.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C04 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18327943590) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Recorded Gazebo motion · C04

| Stage | Evidence |
|---|---|
| Method | Augmented-state A* with returnability cost: `c(z,z') = d(x,x') + λ(1 − R(z'))`. Directed return verification via minimum-cut graph analysis. |
| Execution and result | Odysseus known-map: 10 waypoints, 0.0543 m terminal error. TurtleBot3 outbound/return: 0.089691 / 0.019024 m. Earlier Odysseus failure: 0.616 m. |
| Limitations | Static-map simulation does not establish return under action-triggered topology changes. |

**Files:** [code](code/) · [experiments](experiments/) · [results](results/) · [docs](docs/)

## Odysseus — dedicated C04 research robot

| Engineering schematic | Simulated trajectory |
|:---:|:---:|
| ![Odysseus](robot/overview.svg) | ![Trajectory](robot/native_mission_wheel_imu.svg) |

**Intended mission:** Navigate while preserving return feasibility under changing topology. Sensors: lidar, imu, wheel odometry.

[Robot architecture, operation and limits](robot/README.md) · [DynNav-R core contribution](../../CORE_CONTRIBUTION.md)

---

## Plain-language summary

When a robot moves through an environment, some actions may change that environment — a door swings shut, a passage collapses, a valve closes. After such an event the robot may be unable to return home even if the outbound path was entirely safe. Standard planners that optimise only for reaching the goal do not account for this.

Contribution 04 formalises returnability: the probability (or binary feasibility) of a path from the current position back to a designated safe base. It introduces the augmented cost `c(z,z') = d(x,x') + λ(1 − R(z'))`, where R(z') is returnability at the successor state. The planner uses augmented-state A* to find paths that minimise this joint cost.

The minimum-cut analysis checks whether a single vertex deletion (or up to two deletions) can disconnect the robot from its base. Sites where MIT CSAIL has only 48/90 returnable queries under one deletion illustrate that standard maps contain topology hazards even without action-triggered changes.

---

## Research Question

> **RQ04:** How can return feasibility be preserved when environmental connectivity changes?

This contribution studies:

- Augmented-state A* with returnability cost shaping,
- Directed resource-bounded return: minimum cost to reach safe vertices,
- Returnability map construction from occupancy grids,
- Irreversibility map: dead-end scoring from free-space geometry,
- Vertex-deletion returnability analysis on three benchmark sites,
- `certify_outbound_prefixes`: verify that an outbound path preserves return budget.

---

## Conceptual Pipeline

```text
occupancy map / LiDAR scan
        ↓
returnability_map.py  →  R(x) for each cell
        ↓
irreversibility_map.py → dead-end score per cell
        ↓
astar_soft_I_R (augmented A*)
  cost = d(x,x') + λ(1-R) + μ·irreversibility
        ↓
PlanResult (path, total_cost, return_cost_margin)
        ↓
directed_return.py: certify_outbound_prefixes
        ↓
ROS 2 / Nav2 execution
```

---

## Mathematical Framework

For graph $G$, current vertex $v$, base $b$ and deleted internal vertices $D$, model-level returnability requires a path from $v$ to $b$ in $G-D$. Minimum-cut analysis examines robustness of this property.

The DynNav core cost formula:

$$c(z, z') = d(x, x') + \lambda\bigl(1 - R(z')\bigr)$$

where $R(z')$ is the returnability of the successor state.

![Conceptual recoverability pipeline](assets/recoverability_pipeline.svg)

---

## Existing Components

| Module | Key classes / functions |
|---|---|
| `directed_return.py` | `ReturnPrefix`, `directed_return_costs`, `certify_outbound_prefixes` |
| `returnability_planner.py` | `PlanResult`, `astar_soft_I_R` |
| `returnability_map.py` | Returnability field construction from occupancy |
| `irreversibility_map.py` | `IrreversibilityConfig`, `estimate_deadend_score`, `build_irreversibility_map` |
| `grid_contract.py` | Grid topology contraction utilities |
| `recoverability_metrics.py` | Returnability metrics for evaluation |
| `irreversibility_planner.py` | Joint irreversibility + returnability planner |
| `irreversibility_safe_mode.py` | Safe-mode activation from irreversibility score |

---

## Files

```text
04_irreversibility_returnability/
├── README.md
├── code/
│   ├── directed_return.py
│   ├── returnability_planner.py
│   ├── returnability_map.py
│   ├── irreversibility_map.py
│   ├── grid_contract.py
│   └── recoverability_metrics.py
├── assets/
│   └── recoverability_pipeline.svg
├── docs/
│   ├── CROSS_SITE_REPLACEMENT_DISTANCE_2026-12-14.md
│   └── MULTICELL_RETURNABILITY_2026-12-14.md
├── experiments/
└── results/
```

---

## Quick Start

```bash
# Run directed return analysis on a grid
python contributions/04_irreversibility_returnability/code/returnability_planner.py

# Build irreversibility map from a scan CSV
python contributions/04_irreversibility_returnability/code/irreversibility_map.py
```

---

## Recorded-map evaluation

| Site | One internal deletion | Up to two deletions |
|---|---:|---:|
| Intel | 90/90 | 90/90 |
| MIT CSAIL | 48/90 | 18/90 |
| Örebro | 90/90 | 42/90 |

Protected endpoints; 270 ordered queries per study. [Single deletion](docs/CROSS_SITE_REPLACEMENT_DISTANCE_2026-12-14.md) · [Multiple deletions](docs/MULTICELL_RETURNABILITY_2026-12-14.md).

---

## Metrics

| Metric | Meaning |
|---|---|
| Returnability rate | Fraction of queries with feasible return path |
| Return cost margin | Budget remaining after return path |
| Replacement distance | Minimum graph edit to restore returnability |
| Terminal position error | Distance from final pose to goal (m) |

---

## Scientific Contribution

Standard planners minimize travel distance to the goal. C04 adds a returnability term to the cost function, explicitly trading path optimality for return safety. The key insight is that two trajectories reaching the same position may leave entirely different return probabilities, so position alone is insufficient for safe planning.

The minimum-cut analysis on recorded maps reveals that many real environments have natural topology hazards (MIT CSAIL: only 48/90 queries returnable under single deletion) independent of any action-triggered change.

---

## Integration

- **Core formula of DynNav:** `c(z,z') = d(x,x') + λ(1 − R(z'))` is the central DynNav contribution
- **Used by:** C05 safe-mode (irreversibility score triggers safe-mode activation)
- **Used by:** C07 NBV exploration (return constraint filters candidate viewpoints)
- **Used by:** `dynnav/planners/commitment_aware_astar.py` (the production planner)

---

## Limitations

- Physical validation is not established.
- Action-triggered closure (door shutting, valve closing) is not tested; only static-map topology analysis.
- No controlled physical return trials exist.
- TurtleBot3 outbound/return mission used a static map, not a changing topology.

---

## Next Research Step

The direct next step is a controlled physical experiment where a robot executes an outbound path, an action-triggered topology change is introduced (a door closed remotely), and the robot must execute a return. Success requires a path in the modified topology; failure of a standard planner serves as the counter-example.

---

## Conclusion

Contribution 04 is the theoretical core of DynNav: the augmented cost function that makes returnability an explicit planning objective. The formula `c(z,z') = d(x,x') + λ(1 − R(z'))` and the supporting graph-reachability tools are verified on recorded maps; physical validation under action-triggered topology changes remains the open gate.

[Full protocols and retained evidence](RESEARCH_DOSSIER_EN.md) · [LILocBench source](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/)

## Dataset programme — retained audit

- official source: <https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/>
- retained report: evidence/c04_real_recorded_changes_2026-12-10.json
- remaining gate: No controlled action-triggered closure labels or actual physical return trials.

## Historical audit — 2026-12-10

Assess reachability to a reference base under changing observed topology.

Verified offline: 934 scans, 76,025 beams; 245 prior-free cells later labeled occupied, 2,563 unknown/ambiguous. Independent pinned-source rerun reproduced the exact archive SHA-256; PR #287 merged. Not action-triggered causality or physical return.

Compare verified recorded changes, independent map truth and controlled physical interventions; measure actual return success.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
