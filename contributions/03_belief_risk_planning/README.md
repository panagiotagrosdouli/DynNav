<h1 align="center">Aegis · C03</h1>
<p align="center"><strong>Belief-Space and Risk-Aware Planning</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README_GR.md">Ελληνικά</a> · <a href="../README.md">DynNav</a> · <a href="robot/README.md">Aegis</a> · <a href="RESEARCH_DOSSIER_EN.md">Research dossier</a></p>

<p align="center"><img src="robot/rendered.gif" width="480" alt="Aegis Gazebo motion commissioning"></p>

*Five Gazebo motion-commissioning frames, not a complete research mission.* [Metadata](robot/rendered.json)

<!-- replicated-study:start -->
**Replicated simulation test: supported.** Choosing by estimated CVaR lowers the true tail risk of the chosen route.

True CVaR95 of the chosen route (lower is better): 0.507 against 0.62 for the baseline (expected-risk choice with the same weight); difference -0.114 [-0.138, -0.0909], 95% CI, 300 paired units. [Protocol, limits and all results](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [LILocBench LiDAR scans](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/).
- **Evaluation:** Occupancy-weighted planning on sensor-derived belief maps; Brier score comparison.
- **Retained evidence:** [c03_two_site_lidar_risk_2026-12-10.json](../../evidence/c03_two_site_lidar_risk_2026-12-10.json) · [live repeat](../../evidence/c03_verified_live_repeat_2026-12-16.json).
- **Open scientific gate:** Independent dynamic obstacle labels and physical safety ground truth are absent.
- **Boundary:** Recorded-data planning and Gazebo simulation are separate; neither establishes physical safety guarantees.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C03 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18327063837) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Recorded Gazebo motion · C03

| Stage | Evidence |
|---|---|
| Method | Belief-space search combining motion cost, occupancy uncertainty and spatial risk. |
| Execution and result | Aegis known-map mission: 7/7 waypoints, 0.0762 m terminal error. Straight-route TurtleBot3: 0.088516 m. Earlier wheel-only mission: fail, 0.283 m. |
| Limitations | Straight-route success does not establish benefit on turning routes; modeled risk is not a calibrated physical hazard probability. |

**Files:** [code](code/) · [experiments](experiments/) · [results](results/) · [docs](docs/)

## Aegis — dedicated C03 research robot

| Engineering schematic | Simulated trajectory |
|:---:|:---:|
| ![Aegis](robot/overview.svg) | ![Trajectory](robot/native_mission_wheel_imu.svg) |

**Intended mission:** Plan routes under occupancy and localization uncertainty. Sensors: lidar, imu, wheel odometry. Dedicated Gazebo model and ROS 2 topics `/model/c03/...`.

[Robot architecture, operation and limits](robot/README.md)

---

## Plain-language summary

Classical path planning operates on a fixed known map and ignores uncertainty in both the map and the robot's position. Contribution 03 investigates how planning should change when neither the map nor the localization is reliable.

The contribution formulates path planning in belief space: the robot maintains a probability distribution over its state and propagates it forward, incorporating motion costs, uncertainty penalties, and modeled risk. Two decision-theoretic extensions — spatial CVaR (conditional value at risk) and minimax regret — are investigated as separate optional layers on top of the base planner.

The practical motivation is that a robot navigating near obstacles with poorly-known occupancy may execute what looks like a safe plan on the nominal map, only to find the actual path unsafe. Belief-space planning trades additional computation for robustness to this mismatch.

---

## Research Question

> **RQ03:** How should a robot select a route when occupancy and localization are uncertain?

This contribution studies:

- Belief-state propagation under a linear motion model,
- Risk-weighted A* search with uncertainty penalties,
- Spatial CVaR as a risk measure for belief-space planning,
- Minimax regret as an alternative decision criterion,
- Risk budget tracking during execution,
- Comparison against deterministic baselines on LiDAR-derived maps.

---

## Conceptual Pipeline

```text
LiDAR scan stream
        ↓
occupancy belief map (Brier-calibrated cells)
        ↓
BeliefState propagation (LinearMotionModel)
        ↓
belief_astar / spatial_belief_astar
        ↓
risk-weighted path (cost = motion + λ·risk + σ·uncertainty)
        ↓
RiskBudgetTracker: enforce per-step budget
        ↓
Nav2 / ROS 2 execution
```

---

## Existing Components

| Module | Key classes / functions |
|---|---|
| `belief_risk_planner.py` | `SimpleRiskPlanner`, `evaluate_path_cost`, `select_best_path` |
| `belief_space_planner.py` | `BeliefState`, `LinearMotionModel`, `belief_astar`, `compare_belief_vs_deterministic` |
| `spatial_belief_planner.py` | `Label`, `spatial_belief_astar` |
| `risk_budget.py` | `RiskBudgetTracker` |
| `risk_cost_utils.py` | Risk cost shaping utilities |
| `risk_tradeoff_analyzer.py` | Trade-off analysis between safety and path length |
| `interval_risk.py` | Interval-based risk estimation |
| `general_robust_cvar.mjs` | Spatial CVaR formulation (JS reference implementation) |
| `shared_cell_regret.mjs` | Minimax regret over shared belief cells |

---

## Files

```text
03_belief_risk_planning/
├── README.md
├── code/
│   ├── belief_risk_planner.py
│   ├── belief_space_planner.py
│   ├── spatial_belief_planner.py
│   ├── risk_budget.py
│   ├── risk_cost_utils.py
│   └── risk_tradeoff_analyzer.py
├── docs/
│   └── GENERAL_ROBUST_CVAR_2026-12-14.md
├── experiments/
└── results/
```

---

## Quick Start

```bash
# Run belief vs deterministic comparison
python contributions/03_belief_risk_planning/code/belief_space_planner.py

# Analyse risk-length trade-off
python analysis/analyze_belief_risk_paths.py
```

---

## Experimental Results

| Configuration | Reported outcome |
|---|---|
| Aegis, known map | 7/7 waypoints; 0.0762 m error |
| TurtleBot3, 14 Dec | Pass; 0.099279 m error |
| TurtleBot3, 16 Dec | Straight-route pass; 0.088516 m error |
| Earlier wheel-only mission | Fail; 0.283 m error |
| Separate dedicated recording | Fail |
| Offline Brier score | 0.1130 vs 0.25 baseline (119 scans, 9,672 beams) |

The straight-route repeat does not establish a causal benefit on turning routes. Modeled risk is not a calibrated physical hazard probability.

[Repeat evidence](../../evidence/c03_verified_live_repeat_2026-12-16.json) · [Recorded LiDAR evaluation](../../evidence/c03_two_site_lidar_risk_2026-12-10.json)

---

## Metrics

| Metric | Meaning |
|---|---|
| Terminal position error | Distance from final pose to goal (m) |
| Brier score | Probabilistic calibration of occupancy beliefs |
| Path length | Total travel distance |
| Risk budget compliance | Fraction of steps within declared budget |
| Feasible query rate | Fraction of planning queries with a path found |

---

## Scientific Contribution

Classical A* on a known map is the baseline. C03 makes the uncertainty explicit: rather than planning on a point estimate of the map, it propagates a belief and penalises high-uncertainty regions in the cost function. The key question is whether this caution translates to measurably safer execution on real sensor data, not just on simulated maps.

---

## Integration

- **Receives:** Calibrated uncertainty intervals from C02 (`QuantileBinCalibrator` output)
- **Feeds into:** C05 safe-mode gate (risk budget breach triggers safe-mode switch)
- **Feeds into:** C06 connectivity planning (risk cost reused in connectivity-aware A*)
- **Dataset:** LILocBench two-site LiDAR maps

---

## Limitations

- Physical validation is not established.
- Straight-route success does not generalise to turning routes.
- Modeled risk is a proxy, not a calibrated collision probability.
- Independent dynamic obstacle labels and safety ground truth are absent.

---

## Next Research Step

The highest-value extension is to evaluate belief-space planning against classical A* on turning routes with independently labelled obstacle ground truth, so the safety benefit (or its absence) can be measured rather than inferred from terminal error.

---

## Conclusion

Contribution 03 extends path planning into belief space, making uncertainty an explicit planning cost. The offline Brier improvement is verified, but no planner advantage was found on two of three offline queries and physical safety validation remains open.

[Full protocols and retained evidence](RESEARCH_DOSSIER_EN.md) · [LILocBench source](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/)

## Dataset programme

- Official source: <https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/>
- Retained report: [evidence/c03_two_site_lidar_risk_2026-12-10.json](../../evidence/c03_two_site_lidar_risk_2026-12-10.json)
- Remaining gate: Independent dynamic obstacle/hazard labels, safety ground truth absent.

## Historical audit — 2026-12-10

Compare distance and occupancy-weighted search on sensor-derived beliefs.

Verified offline: 119 mapped scans, 9,672 beams, 2,458 comparable cells, Brier 0.1130 vs 0.25; two of three queries feasible, no planner advantage. Strict 100 ms TF protocol blocked; exploratory 200 ms bag window succeeded.

Acquire independent occupancy and hazard labels, validate frame/time calibration and evaluate safety separately.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
