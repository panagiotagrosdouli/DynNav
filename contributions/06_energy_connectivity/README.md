<h1 align="center">Relay · C06</h1>
<p align="center"><strong>Energy and Connectivity-Aware Planning</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README_GR.md">Ελληνικά</a> · <a href="robot/README.md">Relay</a> · <a href="RESEARCH_DOSSIER_EN.md">Research dossier</a></p>

<p align="center"><img src="robot/research_video.gif" width="720" alt="Relay recorded simulation"></p>

*Recorded simulation, not physical validation.* [Provenance](robot/research_video.json)

<!-- replicated-study:start -->
**Replicated simulation test: supported.** Recharge-aware planning reaches more goals.

Goal reached within battery (higher is better): 0.64 against 0.353 for the baseline (shortest path that charges only when passing a station); difference 0.287 [0.237, 0.337], 95% CI, 300 paired units. [Protocol, limits and all results](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [MiR100 multimodal RSSI dataset](https://github.com/GiovanniPettorru/multimodal-RSSI-localization-dataset) — 69,138 accepted packets across ten files.
- **Evaluation:** Forward-date chronological RSSI holdout; spatial signal-strength prediction; feasibility classification of candidate routes.
- **Retained evidence:** [c06_mir100_rssi_holdout_2026-12-10.json](../../evidence/c06_mir100_rssi_holdout_2026-12-10.json) · [chronological evaluation](CHRONOLOGICAL_RSSI_EVIDENCE_2026-12-11.md).
- **Open scientific gate:** Electrical energy and radio not jointly measured; synchronized current/voltage absent.
- **Boundary:** Motion-derived resource proxies are not electrical energy; received-packet RSSI is not delivery probability.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C06 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18327243791) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Recorded Gazebo motion · C06

| Stage | Evidence |
|---|---|
| Method | A* with joint cost: `step_cost = 1 + λ·risk + γ·(1 − C)`, where C is a spatial connectivity proxy derived from RSSI. |
| Execution and result | Relay Gazebo mission: 3 waypoints, terminal error 0.0714 m. RSSI spatial prediction improved MAE but weak-signal recall remains poor. |
| Limitations | Motion proxy is not electrical energy; RSSI is not delivery probability; joint measurement not validated. |

**Files:** [code](code/) · [experiments](experiments/) · [results](results/)

## Relay — dedicated C06 research robot

![Relay engineering schematic](robot/overview.svg)

**Intended mission:** Plan routes feasible under energy budget and communication quality constraints. Sensors: lidar, imu, wheel odometry, (simulated) RSSI.

[Robot architecture, operation and limits](robot/README.md)

---

## Plain-language summary

A robot operating in a large environment has two resource constraints beyond path length: energy (battery capacity) and communication (link quality to base station). A route that reaches the goal may still be infeasible if the battery is depleted en route, or undesirable if it traverses a radio dead zone.

Contribution 06 addresses both constraints jointly. It models energy consumption from motion parameters (mass, speed, terrain slope) and models communication quality from spatially-predicted RSSI. Routes are classified as FEASIBLE, RISKY, or INFEASIBLE by a resource feasibility layer before being passed to the connectivity-aware A* planner.

The A* cost function augments standard travel distance with a connectivity penalty: `step_cost = 1 + λ·risk + γ·(1 − C)`, where C is the connectivity proxy. This discourages paths through known radio dead zones, even if they are geometrically shorter.

---

## Research Question

> **RQ06:** How can a robot select feasible missions under resource and communication constraints?

This contribution studies:

- Energy model from kinematic parameters (mass, speed, slope),
- RSSI spatial prediction and forward-date chronological evaluation,
- Resource feasibility classification for candidate routes,
- Connectivity-aware A* cost shaping,
- Recharge-aware planning (stop at recharge stations when needed),
- Joint energy–connectivity trade-off analysis.

---

## Conceptual Pipeline

```text
candidate route list
        ↓
EnergyModel.consumed(route)
        ↓
ResourceConfig feasibility check
        ↓
MissionVerdict: FEASIBLE / RISKY / INFEASIBLE
        ↓
connectivity_map C(x) from RSSI model
        ↓
astar_connectivity
  cost = 1 + λ·risk + γ·(1 − C)
        ↓
ResourceReport (verdict, energy_margin, link_margin)
        ↓
choose_best_feasible → selected route
        ↓
ROS 2 / Nav2 execution
```

---

## Mathematical Framework

Electrical energy requires synchronized current and voltage measurements:

$$E=\int_{t_0}^{t_1}V(t)I(t)\,dt.$$

Motion-derived resource proxies are not electrical energy measurements. Received-packet RSSI is not packet delivery probability. The A* step cost is:

$$\text{step\_cost} = 1 + \lambda \cdot \text{risk}(v) + \gamma \cdot (1 - C(v))$$

where $C(v) \in [0,1]$ is the connectivity proxy at vertex $v$.

---

## Existing Components

| Module | Key classes / functions |
|---|---|
| `energy_model.py` | `EnergyParams`, `EnergyModel` |
| `resource_feasibility.py` | `MissionVerdict`, `ResourceConfig`, `CandidateRoute`, `ResourceReport`, `classify_route`, `choose_best_feasible` |
| `connectivity_aware_planner.py` | `astar_connectivity`, `build_simple_risk` |
| `connectivity_map.py` | Spatial RSSI connectivity map |
| `energy_connectivity_planner.py` | Joint energy + connectivity planner |
| `energy_risk_time_planner.py` | Three-objective planner (energy, risk, time) |
| `net_channel.py` | Radio channel model |
| `recharge_planner.py` | Recharge-aware route planning |

---

## Files

```text
06_energy_connectivity/
├── README.md
├── code/
│   ├── energy_model.py
│   ├── resource_feasibility.py
│   ├── connectivity_aware_planner.py
│   ├── connectivity_map.py
│   ├── energy_connectivity_planner.py
│   └── recharge_planner.py
├── experiments/
└── results/
```

---

## Quick Start

```bash
# Classify candidate routes by feasibility
python contributions/06_energy_connectivity/code/resource_feasibility.py

# Run connectivity-aware A*
python contributions/06_energy_connectivity/code/connectivity_aware_planner.py
```

---

## Experimental Evidence

| Evaluation | Outcome |
|---|---|
| MiR100 received RSSI | 69,138 accepted packets; ten files |
| Forward-date evaluation | Four radio-date test groups |
| Spatial RSSI prediction | Improved MAE; weak-signal recall remains poor |
| Relay Gazebo mission | Three waypoints; terminal error 0.0714 m |
| Joint electrical/radio telemetry | Not validated |

[Chronological evaluation](CHRONOLOGICAL_RSSI_EVIDENCE_2026-12-11.md) · [RSSI report](../../evidence/c06_mir100_rssi_holdout_2026-12-10.json)

---

## Metrics

| Metric | Meaning |
|---|---|
| Energy margin | Battery remaining after route completion |
| Link margin | RSSI above minimum threshold |
| Mission verdict | FEASIBLE / RISKY / INFEASIBLE |
| RSSI prediction MAE | Mean absolute error of spatial signal model |
| Terminal position error | Distance from final pose to goal (m) |

---

## Scientific Contribution

Standard planners minimize path length alone. C06 adds two independent resource constraints: an energy budget verified by feasibility classification before execution, and a connectivity cost baked into A* to avoid radio dead zones. The classification layer catches infeasible routes before they are attempted, reducing mission failures.

---

## Integration

- **Receives:** Risk map from C03 or C05 (combined in joint cost function)
- **Feeds into:** C09 multi-robot coordination (resource feasibility per robot)
- **Dataset:** MiR100 RSSI dataset for spatial connectivity model training

---

## Limitations

- Synchronized current, voltage and radio telemetry not measured jointly.
- Motion-derived energy proxy is not calibrated electrical energy.
- Received-packet RSSI is not delivery probability.
- No verified physical Relay trials.

---

## Next Research Step

The direct validation step is synchronized telemetry: measure current and voltage while recording RSSI and transmission attempts, on the same trajectory at the same time. Without this, energy and connectivity are separately modeled proxies, not jointly validated constraints.

---

## Conclusion

Contribution 06 extends the DynNav cost function with energy and connectivity constraints, implemented as a feasibility classifier and a connectivity-aware A* planner. RSSI spatial prediction shows improved MAE on holdout data; joint electrical-radio validation remains the open gate.

[Full protocols and evidence](RESEARCH_DOSSIER_EN.md) · [MiR100 RSSI dataset](https://github.com/GiovanniPettorru/multimodal-RSSI-localization-dataset)

## Dataset programme — retained audit

- official source: <https://github.com/GiovanniPettorru/multimodal-RSSI-localization-dataset>
- remaining gate: Energy and radio are not jointly measured; synchronized current/voltage needed.

## Historical audit — 2026-12-10

Plan under energy and communication constraints.

Recorded Dingo odometry evaluation exists; motion-derived resource proxies are not measured energy or radio performance.

Acquire synchronized current, voltage and wireless telemetry; compare joules and link availability.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
