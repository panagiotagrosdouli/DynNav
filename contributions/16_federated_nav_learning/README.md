# Contribution 16 — Federated Navigation Learning

<!-- replicated-study:start -->
**Replicated simulation test: supported.** Federated averaging generalizes better than isolated training on different regions.

Error over all robots' regions (lower is better): 0.00155 against 0.0411 for the baseline (each robot training alone); difference -0.0396 [-0.0447, -0.0347], 95% CI, 100 paired units. [Protocol, limits and all results](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [Dingo four sessions + MR.CLAM](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/).
- **Evaluation:** FedAvg fit on three sessions, evaluate fourth; cross-robot diagnostic separate.
- **Retained evidence:** [report](../../evidence/c16_mrclam_fedavg_robot_holdout_2026-12-10.json) · [replay workflow](../../.github/workflows/c16-cross-session-fedavg.yml).
- **Open scientific gate:** Physical distributed client network/privacy and independent site absent.
- **Boundary:** Recorded-data replay and generated Gazebo observations are separate; neither is a new physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C16 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18329620445) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Recorded Gazebo motion · C16

![C16 Gazebo](robot/rendered.gif)

### What was implemented and measured — Federator

| Stage | Evidence |
|---|---|
| Method | Run ten local SGD rounds over four client partitions from the nine-robot archive; use aggregated residual prediction in motion feedback. |
| Execution and result | Held-out C02 yaw residual MSE 0.000824 rad² vs 0.0340 zero; 120 commands modified. |
| Limitations | One-host client emulation, no physical communications or generalization claim. |

**Files:** [execution code](../../scripts/research_missions/train_federated.py) · [measured report](../../scripts/research_missions/fed.json) · [run 49315459750](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49315459750) · [SDF](robot/model.sdf) · [docs](docs/) · [experiments](experiments/) · [tests](tests/).

**Data and reproduction:** [c16_mrclam_fedavg_robot_holdout_2026-12-10.json](../../evidence/c16_mrclam_fedavg_robot_holdout_2026-12-10.json). [Run the fleet](../../robots/README.md#run-one-or-more-robots) · [verify the recordings](../../scripts/rendered_fleet/extract_verified.py). The GIF contains five original frames from motion commissioning, not a video of the separate algorithm-specific mission. Full validation remains open.

Independent verification of all 5 original frames, SHA-256 digests and MCAP messages: [fleet verification report](../../robots/rendered_verification_49300308130.json). Rendering evidence does not certify a complete research mission or physical robot.

Five observed camera frames. Motion commissioning recorded scan × 28. The shared batch MCAP contains 3961 messages. This simulation checks motion and sensors only.

[Frame](robot/rendered.png) · [Trajectory](robot/rendered.csv) · [Metadata](robot/rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16759252324)

## Federator — dedicated C16 research robot

![Federator robot design and intended function](robot/overview.svg)

**Intended mission:** Train local client and aggregate models. Sensors: imu, lidar. Dedicated Gazebo model and ROS 2 topics `/model/c16/...`.

[Robot architecture, operation and limits](robot/README.md) · [SDF](robot/model.sdf) · [ROS 2/Gazebo runs and trajectory artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

The image is a design schematic. Initial commissioning measures simulator motion and messages, not validation of the intended mission or a physical robot.

### Measured ROS 2 / Gazebo execution — 2026-12-14

![Measured Federator trajectory and speed](robot/measured_commissioning.svg)

**PASS — motion commissioning:** displacement 0.598 m, 101 world pose samples, 101 wheel odometry messages and 108 IMU messages. This is executed simulation, not physical robot data. The motion check does not establish contribution mission efficacy.

[Measured JSON](robot/measured_commissioning.json) · [Raw run artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16752659194)

[Ελληνικά](README_GR.md)

## Authentic data — 2026-12-10 update

**Research objective:** Aggregate learning updates across clients while preserving local data.

**Evidence status:** Recorded Dingo FedAvg workflow exists; partitions of one recording are not independent physical clients.

**Next scientific gate:** Acquire distinct client recordings; measure actual training updates, communication and held-out generalization.

Offline observations do not establish physical robot execution. Synthetic studies remain historical/software controls, not authentic-data acceptance evidence. [Repository-wide plan](../../docs/AUTHENTIC_DATA_TRANSITION.md).

[![Module](https://img.shields.io/badge/Module-16-purple)](.) [![Type](https://img.shields.io/badge/Type-Federated%20Learning-blue)](.) [![Status](https://img.shields.io/badge/Status-Core%20Upgraded-brightgreen)](.)

> **Executed actual recorded-data evidence:** [REAL_DINGO_PSEUDO_FEDAVG_EVIDENCE.md](REAL_DINGO_PSEUDO_FEDAVG_EVIDENCE.md) documents a genuine 2,305-step Dingo odometry/command dataset, actual FedAvg supervised fitting on six chronological **pseudo-clients from ONE robot**, chronological held-out centralized baselines, weights, tests and clear physical/privacy limitations. **This is not a real fleet or verified differential privacy.**
> **Cross-session extension:** [CROSS_SESSION_FEDAVG_PROTOCOL.md](CROSS_SESSION_FEDAVG_PROTOCOL.md) preregisters three whole-session pseudo-clients and an entirely held-out fourth LILocBench session, with new locally tested split/hash contracts. Real replay pending; no new RMSE or fleet/privacy claim.

## Plain-language summary

A robot fleet can learn from many environments, but raw maps and trajectories may be private or sensitive.

Contribution 16 implements privacy-preserving multi-robot learning using federated averaging. Each robot trains locally on its own navigation data and shares only model parameters or updates, not raw sensor data.

The upgraded version adds a trade-off benchmark:

> Does federated learning still work when clients are heterogeneous, aggregation changes, privacy noise is added, and communication cost matters?

---

## Research Question

> **RQ16:** Can federated learning improve navigation generalization across a robot fleet without sharing private map or trajectory data?

This contribution studies:

- FedAvg aggregation,
- weighted vs uniform aggregation,
- local robot training,
- differential privacy noise,
- heterogeneous client data,
- fleet-level fairness,
- communication cost.

---

## Conceptual Pipeline

```text
global model
      ↓
broadcast to robots
      ↓
local training on private robot data
      ↓
model update / DP-noised update
      ↓
FedAvg aggregation
      ↓
new global model
      ↓
fleet-level evaluation
```

---

## Existing Components

The original C16 implementation includes:

- `FedNavConfig`,
- `NavModel`,
- `FederatedRobotClient`,
- `FederatedServer`,
- FedAvg aggregation,
- optional Gaussian differential privacy noise,
- weighted or uniform aggregation.

---

## New Upgrade Added

C16 now includes:

```text
federated_evaluator.py
```

This evaluator measures:

- mean client MSE,
- worst client MSE,
- best client MSE,
- fairness gap,
- final server validation MSE,
- communication floats,
- whether DP was enabled,
- DP epsilon.

---

## Files

```text
16_federated_nav_learning/
├── README.md
├── federated_nav.py
├── federated_evaluator.py
├── docs/
│   └── SCIENTIFIC_UPGRADE.md
├── experiments/
│   └── eval_federated_tradeoffs.py
└── results/
    └── c16_federated_tradeoffs.csv
```

---

## Quick Start

Run the federated trade-off benchmark:

```bash
python contributions/16_federated_nav_learning/experiments/eval_federated_tradeoffs.py
```

This generates:

```text
contributions/16_federated_nav_learning/results/c16_federated_tradeoffs.csv
```

---

## Benchmark Scenarios

The new benchmark compares:

| Scenario | Aggregation | Privacy |
|---|---|---|
| `weighted_no_dp` | sample-weighted FedAvg | none |
| `uniform_no_dp` | equal client weights | none |
| `uniform_dp_eps_2` | uniform FedAvg | Gaussian noise on the clipped mean update, epsilon 2 |
| `uniform_dp_eps_1` | uniform FedAvg | stronger Gaussian DP noise, epsilon 1 |

---

## Metrics

| Metric | Meaning |
|---|---|
| Mean client MSE | Average model error across robot-specific validation sets |
| Worst client MSE | Error on the most poorly served robot |
| Best client MSE | Error on the best-served robot |
| Fairness gap | Worst client MSE minus best client MSE |
| Server validation MSE | Global synthetic validation error |
| Communication floats | Approximate transmitted parameter count |
| DP epsilon | Privacy setting used for noised updates |

---

## Scientific Contribution

The upgraded C16 contribution is not simply:

> Run FedAvg for robot clients.

It is stronger:

> Evaluate federated navigation learning as a fleet-level trade-off between generalization, privacy, fairness, aggregation strategy, and communication cost.

This makes the module more relevant to real multi-robot systems.

---

## Integration

- **Distributed extension of:** C01 learned navigation heuristics
- **Uses:** C09 multi-robot communication and coordination concepts
- **Can be protected by:** C08 IDS when client updates are suspicious
- **Can be made robust by:** C26 swarm consensus / Byzantine fault tolerance
- **Can support:** fleet-wide adaptation for C22 curriculum RL policies

Recommended runtime interface:

```text
federated_update = {
    robot_id,
    model_delta,
    n_samples,
    dp_epsilon,
    validation_summary,
    trust_score
}
```

---

## Limitations

- The navigation model is a lightweight linear policy.
- Client datasets are synthetic.
- DP noise is simplified and not a complete privacy accountant.
- Secure aggregation is not implemented.
- Robust aggregation against poisoned updates is left for future work.

---

## Next Research Step

The strongest extension is robust federated aggregation:

```text
client updates
      ↓
trust / anomaly filtering
      ↓
robust aggregation
      ↓
global navigation model
```

This would connect C16 with C08 and C26.

---

## Conclusion

Contribution 16 establishes the federated learning layer of DynNav.

The upgraded version makes the module scientifically stronger by evaluating privacy, fairness, communication, and aggregation trade-offs instead of only demonstrating FedAvg mechanics.

[C16 experimental scope and outstanding checks](../../docs/RESEARCH_PROGRESS_MATRIX.md#c16)

[Experimental results and limitations](../../docs/PHASE2_RESULTS.md)

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
