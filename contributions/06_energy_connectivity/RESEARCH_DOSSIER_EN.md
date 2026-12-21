# C06 · Relay — Energy and Connectivity-Aware Planning

[Ελληνικά](README_GR.md) · [Research portfolio](../README.md) · [Relay platform](robot/README.md)

## Research at a glance

C06 studies mission feasibility under modeled energy budgets and communication constraints. Electrical energy and received signal strength are distinct quantities and require separate measurement before joint validation.

| Evidence | Interpretation |
|---|---|
| MiR100 received RSSI | 69,138 accepted packets, ten files, four radio-date test groups |
| Chronological evaluation | Improved spatial MAE; weak-signal recall remains poor |
| Gazebo Relay mission | Three waypoints; terminal error 0.0714 m |
| Joint electrical and radio telemetry | Synchronized physical validation remains open |

[Problem formulation](#problem-formulation) · [Evaluation protocol](#evaluation-protocol) · [Reproducibility](#reproducibility)

Received-packet RSSI alone cannot establish packet delivery probability. Motion-derived resource proxies are not measured electrical energy.

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [MiR100 multimodal RSSI + Dingo motion](https://github.com/GiovanniPettorru/multimodal-RSSI-localization-dataset).
- **Evaluation:** Cross-day RSSI prediction; separate recorded resource-motion proxy.
- **Retained evidence:** [report](../../evidence/c06_mir100_rssi_holdout_2026-12-10.json) · [replay workflow](../../.github/workflows/c06-real-mir100-rssi.yml).
- **Open scientific gate:** Energy and radio are not jointly measured; synchronized current/voltage needed.
- **Boundary:** Recorded-data replay and generated Gazebo observations are separate; neither is a new physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C06 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16934846962) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->


## Chronological radio evaluation — 2026-12-11

[Executed forward-date received-RSSI analysis](CHRONOLOGICAL_RSSI_EVIDENCE_2026-12-11.md), 69,138 accepted real received packets across ten files, four radio-date test groups. Spatial MAE improves but weak-signal recall remains poor; no electrical energy or delivery-rate claim.

## Recorded Gazebo motion · C06

![C06 Gazebo](robot/rendered.gif)

### What was implemented and measured — Relay

| Stage | Evidence |
|---|---|
| Method | Choose a feasible goal using modeled energy and radio constraints, execute with wheel/IMU feedback; assess recorded MiR100 RSSI separately. |
| Execution and result | 3 waypoints; terminal error 0.0714 m. |
| Limitations | No synchronized measured voltage/current and radio energy validation. |

**Files:** [execution code](../../scripts/research_missions/run_missions.py) · [measured report](../../robots/nine_run_49313398996.json) · [run 49313398996](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49313398996) · [SDF](robot/model.sdf) · [assets](assets/) · [code](code/) · [docs](docs/) · [experiments](experiments/) · [results](results/) · [tests](tests/).

**Data and reproduction:** [c06_four_day_mir100_rssi_2026-12-10.json](../../evidence/c06_four_day_mir100_rssi_2026-12-10.json) · [c06_mir100_rssi_holdout_2026-12-10.json](../../evidence/c06_mir100_rssi_holdout_2026-12-10.json). [Run the fleet](../../robots/README.md#run-one-or-more-robots) · [verify the recordings](../../scripts/rendered_fleet/extract_verified.py). The GIF contains five original frames from motion commissioning, not a video of the separate algorithm-specific mission. Full validation remains open.


Independent verification of all 5 original frames, SHA-256 digests and MCAP messages: [fleet verification report](../../robots/rendered_verification_49300308130.json). Rendering evidence does not certify a complete research mission or physical robot.

Five observed camera frames. Motion commissioning recorded scan × 27. The shared batch MCAP contains 4096 messages. This simulation checks motion and sensors only.

[Frame](robot/rendered.png) · [Trajectory](robot/rendered.csv) · [Metadata](robot/rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16757482660)

## Relay — dedicated C06 research robot

![Relay robot design and intended function](robot/overview.svg)

**Intended mission:** Balance energy and link availability. Sensors: imu, lidar. Dedicated Gazebo model and ROS 2 topics `/model/c06/...`.

[Robot architecture, operation and limits](robot/README.md) · [SDF](robot/model.sdf) · [ROS 2/Gazebo runs and trajectory artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

The image is a design schematic. Initial commissioning measures simulator motion and messages, not validation of the intended mission or a physical robot.

### Measured ROS 2 / Gazebo execution — 2026-12-14

![Measured Relay trajectory and speed](robot/measured_commissioning.svg)

**PASS — motion commissioning:** displacement 0.685 m, 101 world pose samples, 101 wheel odometry messages and 107 IMU messages. This is executed simulation, not physical robot data. The motion check does not establish contribution mission efficacy.

[Measured JSON](robot/measured_commissioning.json) · [Raw run artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16753839005)



## Latest authentic-data audit — 2026-12-10

Processed ten pinned original BLE and WiFi CSV files from four dates. Eight leave-one-date-out folds, separate radio models, anchor median vs 1 m spatial cell median, test MAE/RMSE and observed weak-signal classifications per trajectory. Includes exclusions and exact source Git blob identities. Retrospective within-site evaluation, no packet transmission denominator, electrical measurements, planner execution or physical intervention. Source data terms and standalone CLI/CI pending. [PR #314](https://github.com/panagiotagrosdouli/DynNav/pull/314)

Remaining gate: Acquire synchronized current, voltage and wireless telemetry; compare joules and link availability.

Historical synthetic tests remain software controls. Current full CI and physical efficacy are not established. [Repository-wide audit](../../docs/AUTHENTIC_DATA_REPO_AUDIT_2026-12-10.md).


[Ελληνικά](README_GR.md)

## Authentic data — 2026-12-10 update

**Research objective:** Plan under energy and communication constraints.

**Evidence status:** Recorded Dingo odometry evaluation exists; motion-derived resource proxies are not measured energy or radio performance.

**Next scientific gate:** Acquire synchronized current, voltage and wireless telemetry; compare joules and link availability.

Offline observations do not establish physical robot execution. Synthetic studies remain historical/software controls, not authentic-data acceptance evidence. [Repository-wide plan](../../docs/AUTHENTIC_DATA_TRANSITION.md).


[![Module](https://img.shields.io/badge/DynNav-Contribution%2006-6f42c1)](.)
[![Topic](https://img.shields.io/badge/Topic-Resource--Aware%20Planning-0366d6)](.)
[![Status](https://img.shields.io/badge/Status-Research%20Prototype-2ea44f)](.)

**English** | [Ελληνικά](README_GR.md)

<p align="center">
  <img src="assets/energy_connectivity_pipeline.svg" alt="Conceptual energy and connectivity-aware mission-feasibility pipeline" width="100%" />
</p>

<p align="center"><em>Conceptual overview. The figure is not experimental evidence, a collision-safety guarantee, or a formal mission-assurance certificate.</em></p>

> **Executed physical-world recorded data study:** [REAL_DINGO_ODOMETRY_RESOURCE_EVIDENCE.md](REAL_DINGO_ODOMETRY_RESOURCE_EVIDENCE.md) reports actual Dingo odometry measurements, a separately labelled hypothetical J/m energy estimate, the verified CI run and the explicit lack of genuine battery/RSSI/SNR telemetry. This is offline analysis, **not physical C06 robot control**.

This contribution studies navigation under two operational constraints that geometric planners usually omit: **finite energy** and **limited communication quality**. It evaluates candidate routes using explicit resource margins and returns an auditable mission verdict rather than treating battery and connectivity as informal penalties.

---

## Research question

> **How should a navigation system classify and select routes when battery reserve and communication constraints determine mission feasibility?**

The contribution separates three questions:

1. Is the route feasible with the currently usable battery energy?
2. Does the route maintain the required minimum communication quality?
3. Can recharge or relay support repair an otherwise infeasible route?

---

## Problem formulation

For a candidate route \(\pi\), the current implementation estimates energy as

\[
E_{\mathrm{req}}(\pi)=d(\pi)c_E,
\]

where \(d(\pi)\) is route distance and \(c_E\) is a scalar energy cost per metre. Usable energy is

\[
E_{\mathrm{use}}=\max(0,E_{\mathrm{battery}}-E_{\mathrm{reserve}}),
\]

and the energy margin is

\[
m_E=E_{\mathrm{use}}-E_{\mathrm{req}}.
\]

For a route-level minimum connectivity estimate \(q_{\min}(\pi)\) and required threshold \(q_{\mathrm{req}}\), the connectivity margin is

\[
m_Q=q_{\min}(\pi)-q_{\mathrm{req}}.
\]

A direct route is feasible when \(m_E\geq0\) and \(m_Q\geq0\). Recharge and relay flags represent simplified mitigation options.

---

## Implemented mission verdicts

| Verdict | Interpretation |
|---|---|
| `DIRECT_FEASIBLE` | Energy and connectivity constraints are satisfied directly |
| `NEEDS_RECHARGE` | Energy feasibility depends on recharge support |
| `NEEDS_RELAY` | Connectivity feasibility depends on relay support |
| `NEEDS_RECHARGE_AND_RELAY` | Both support mechanisms are required |
| `INFEASIBLE` | Available support does not repair all resource violations |

The route selector first prefers lower-support verdicts, then shorter routes, and finally larger resource margins.

---

## Repository structure

```text
06_energy_connectivity/
├── README.md
├── README_GR.md
├── assets/
│   └── energy_connectivity_pipeline.svg
├── code/
│   └── resource_feasibility.py
├── docs/
│   └── SCIENTIFIC_UPGRADE.md
├── experiments/
│   ├── eval_energy_connectivity.py
│   └── eval_resource_feasibility.py
└── results/
    ├── c06_energy_connectivity_summary.csv
    ├── c06_energy_connectivity_summary.md
    └── c06_resource_feasibility.csv
```

---

## Reproducibility

Run all commands from the repository root.

### Energy/connectivity route demo

```bash
python contributions/06_energy_connectivity/experiments/eval_energy_connectivity.py
```

### Mission-feasibility benchmark

```bash
python contributions/06_energy_connectivity/experiments/eval_resource_feasibility.py
```

The second command writes:

```text
contributions/06_energy_connectivity/results/c06_resource_feasibility.csv
```

A reportable run should preserve the repository commit, configuration values, route definitions, thresholds, and random seed where applicable.

---

## Evaluation protocol

The benchmark compares candidate routes representing different operational cases, including:

- a short route with weak link quality;
- a longer route with stronger connectivity;
- a route that uses recharge support;
- a route that uses a communication relay;
- a route requiring both support mechanisms; and
- an unrepaired infeasible route.

Primary outputs are energy required, usable energy, energy margin, minimum connectivity, connectivity margin, support flags, feasibility, and mission verdict.

---

## Interpretation

C06 should be interpreted as a **resource-feasibility layer**. It makes mission assumptions explicit and allows the planner or supervisor to distinguish direct execution, supported execution, and rejection.

It does not establish that the selected route is collision-free, dynamically feasible, cyber-secure, or formally safe. Those properties require separate planning and safety modules.

---

## Limitations

1. Energy consumption is modeled as distance multiplied by a scalar coefficient.
2. Terrain, payload, acceleration, turning, sensing, computation, and battery dynamics are omitted.
3. Connectivity is represented by route-level summary values rather than packet-level network behavior.
4. Recharge and relay are Boolean route attributes, not scheduling or allocation decisions.
5. Communication latency, packet loss, ROS 2 QoS, interference, and multi-hop topology are not modeled.
6. Resource feasibility does not replace collision avoidance or formal safety verification.

---

## Research directions

Relevant extensions include energy models conditioned on terrain and velocity, probabilistic connectivity fields, relay assignment, charger scheduling, joint resource-risk optimization, online battery estimation, and dynamic replanning before resource margins become negative.

A stronger future objective could optimize

\[
J(\pi)=w_L L(\pi)+w_E E(\pi)+w_Q Q_{\mathrm{loss}}(\pi)
\]

subject to explicit reserve and link-quality constraints.

---

## Scientific claims

The implementation supports the following limited claims:

- route energy and connectivity margins are computed explicitly;
- candidate routes are assigned auditable mission-feasibility verdicts;
- simplified recharge and relay support can be represented in the decision layer; and
- feasible routes can be ranked using support requirements, distance, and margins.

It does **not** support unrestricted claims of realistic battery prediction, guaranteed network availability, optimal support scheduling, or certified mission safety.

---

## Role within DynNav

C06 provides resource constraints to risk-aware planning, safe-mode supervision, multi-robot relay coordination, and active exploration. It is particularly relevant when a geometrically valid mission would become operationally fragile because of low battery reserve or communication loss.

---

## Citation and reproducibility

When using this module academically, report the exact commit, route definitions, battery budget, reserve requirement, energy coefficient, connectivity threshold, support assumptions, and benchmark command.

## Authentic recorded RSSI — 2026-12-10

[Greek summary](REAL_MIR100_RSSI_PROTOCOL_GR.md) · [Full protocol](REAL_MIR100_RSSI_PROTOCOL.md) · [Retained actual results](../../evidence/c06_mir100_rssi_holdout_2026-12-10.json).

Four original MiR100 CSV recordings were retrieved and evaluated without generated measurements. Fit on June 26, 2024 and evaluate on July 5, 2024, in the same laboratory. 12,246 source packets, 11,820 accepted (7,333 fit, 4,487 held out); 426 WiFi values outside [-150, 0] dBm excluded and counted without sign correction. BLE MAE: 4.962 baseline, 4.425 spatial; WiFi MAE: 6.505 baseline, 5.595 spatial (dB). This is an exploratory cross-day prediction comparison, not measured link availability, physical route selection or an energy-aware mission. Original raw-file license not established; raw recordings are not redistributed. The independent Python rerun is pending CI. The measured electrical-energy track remains blocked on source acquisition.

[C06 experimental scope and outstanding checks](../../docs/RESEARCH_PROGRESS_MATRIX.md#c06)

[Mission results and experimental scope](../../docs/PHASE2_RESULTS.md)

## Additional independent physical-source candidates (C06)

- Renan Maidana (2018), [RSSI-based mobile robot localization datasets](https://doi.org/10.5281/zenodo.1219249), CC-BY-4.0: two original outdoor ROS bag archives, including wheel odometry, IMU and radio signal strength, with RTK GPS in experiment 1. The new importer verifies the publisher's file MD5, records SHA-256, decodes original messages and retains topic/type/time inventory. It does not invent RSSI fields or units.
- Emanuele Zarfati and Luca Bedogni (2023), [AGV battery discharge observations](https://doi.org/10.5281/zenodo.7748947), CC-BY-4.0: actual aggregate cumulative discharge in Ah. The new battery-disjoint protocol predicts adjacent observed increments using a training-group median and prior observed increment; counter gaps/reset intervals are not filled. Ah is charge, not Wh; voltage and instantaneous power are absent.
- [FRIULBOT](https://github.com/diegotiozzo21/FRIULBOT_DATASET) documents recorded battery voltage/current and wheel odometry in vineyard runs. Acquisition and data/license verification remain open; the source is a candidate, not an executed experiment.

These are **separate physical datasets**, not synchronized energy and RSSI from one robot. No joint resource planner or physical actuation validation is claimed. Direct source downloads were unavailable in the authoring environment; [CI acquisition and evaluation](../../.github/workflows/c06-external-observations.yml) must succeed before reporting empirical results. The existing MiR100 and Dingo results remain separate.

## Simultaneous physical power and radio gate

[Physical gap intake](../../docs/INDEPENDENT_REAL_WORLD_GAP_PROGRAMME.md) accepts only same-source/session voltage, current and RSSI with explicit time basis and gap-aware integration. No qualifying simultaneous session acquired; separate datasets remain separate.
