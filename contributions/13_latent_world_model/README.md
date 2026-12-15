# Contribution 13 — Latent World Model and Imagined Rollout Audit

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [Dingo dynamics + MR.CLAM](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/).
- **Evaluation:** Actual recorded action-conditioned dynamics training and held-out rollout comparison.
- **Retained evidence:** [report](../../evidence/c13_mrclam_cross_robot_rollout_2026-12-10.json) · [replay workflow](../../.github/workflows/c13-real-dingo-dynamics.yml).
- **Open scientific gate:** Independent longer-horizon stochastic world-model validation missing.
- **Boundary:** Recorded-data replay and generated Gazebo observations are separate; neither is a new physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

[Dedicated simulation workflow](../../.github/workflows/dedicated-robot-nav2.yml) · [run history](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/dedicated-robot-nav2.yml). Original capture verified; see artifact below. Existing commissioning clips below are not replaced or relabeled.

[Reviewed original recording](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16936850195) (4.875 s; exit 0 within the stated diagnostic scope). Original manifest hashes verified. GIF embedding pending.
<!-- dynnav-research-video:end -->


## Recorded Gazebo motion · C13

![C13 Gazebo](robot/rendered.gif)

### What was implemented and measured — Orion

| Stage | Evidence |
|---|---|
| Method | Train a deterministic eight-state tanh transition on observed command/motion streams from C01/C03/C04/C06 and use prediction feedback. |
| Execution and result | C13 held-out speed MSE 0.000120 vs 0.000579 persistence; 87 nonzero commands modified in route run. |
| Limitations | Shared short commissioning profile; not a stochastic RSSM or long-horizon validation. |

**Files:** [execution code](../../scripts/research_missions/train_transition.py) · [measured report](../../scripts/research_missions/transition.json) · [run 49315459750](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49315459750) · [SDF](robot/model.sdf) · [docs](docs/) · [experiments](experiments/) · [tests](tests/).

**Data and reproduction:** [c09_c13_mrclam_alignment_excerpt_2026-12-14.json](../../evidence/c09_c13_mrclam_alignment_excerpt_2026-12-14.json) · [c13_mrclam_cross_robot_rollout_2026-12-10.json](../../evidence/c13_mrclam_cross_robot_rollout_2026-12-10.json). [Run the fleet](../../robots/README.md#run-one-or-more-robots) · [verify the recordings](../../scripts/rendered_fleet/extract_verified.py). The GIF contains five original frames from motion commissioning, not a video of the separate algorithm-specific mission. Full validation remains open.


Independent verification of all 5 original frames, SHA-256 digests and MCAP messages: [fleet verification report](../../robots/rendered_verification_49300308130.json). Rendering evidence does not certify a complete research mission or physical robot.

Five observed camera frames. Motion commissioning recorded scan × 28. The shared batch MCAP contains 3961 messages. This simulation checks motion and sensors only.

[Frame](robot/rendered.png) · [Trajectory](robot/rendered.csv) · [Metadata](robot/rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16759252324)

## Orion — dedicated C13 research robot

![Orion robot design and intended function](robot/overview.svg)

**Intended mission:** Predict action-conditioned motion. Sensors: imu, lidar. Dedicated Gazebo model and ROS 2 topics `/model/c13/...`.

[Robot architecture, operation and limits](robot/README.md) · [SDF](robot/model.sdf) · [ROS 2/Gazebo runs and trajectory artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

The image is a design schematic. Initial commissioning measures simulator motion and messages, not validation of the intended mission or a physical robot.

### Measured ROS 2 / Gazebo execution — 2026-12-14

![Measured Orion trajectory and speed](robot/measured_commissioning.svg)

**PASS — motion commissioning:** displacement 0.469 m, 101 world pose samples, 101 wheel odometry messages and 108 IMU messages. This is executed simulation, not physical robot data. The motion check does not establish contribution mission efficacy.

[Measured JSON](robot/measured_commissioning.json) · [Raw run artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16753534888)



[Ελληνικά](README_GR.md)

## Authentic data — 2026-12-10 update

**Research objective:** Predict future states conditioned on observed actions.

**Evidence status:** Recorded Dingo dynamics workflow exists; independent sequence transfer and learned latent-model efficacy not established here.

**Next scientific gate:** Train on recorded command-motion pairs and evaluate held-out sequences and rollout error by horizon.

Offline observations do not establish physical robot execution. Synthetic studies remain historical/software controls, not authentic-data acceptance evidence. [Repository-wide plan](../../docs/AUTHENTIC_DATA_TRANSITION.md).


[![Module](https://img.shields.io/badge/Module-13-purple)](.) [![Type](https://img.shields.io/badge/Type-Model--Based%20RL-blue)](.) [![Status](https://img.shields.io/badge/Status-Core%20Upgraded-brightgreen)](.)

> **Actual model training from physically recorded robot data:** [REAL_DINGO_TRAINED_DYNAMICS_EVIDENCE.md](REAL_DINGO_TRAINED_DYNAMICS_EVIDENCE.md) reports the successful training and independent chronological testing of an action-conditioned PyTorch GRU on genuine Dingo `Odometry` and `cmd_vel`. The GRU improved heading prediction, but was worse than a persistence baseline for one-step translation. This is **offline learned dynamics**, not a fully trained DreamerV3/RSSM, not validated multi-step imagination, and not C13-controlled physical motion.

## Plain-language summary

A robot should not always learn from mistakes only after making them.

Contribution 13 gives DynNav a lightweight world-model layer. The robot maintains a latent belief state and imagines possible future action sequences before executing them.

The upgraded version adds an audit layer that explains why one imagined sequence is preferred over another.

The key idea is:

> Before the robot commits to an action, it should simulate possible futures and reject futures that look unrecoverable or irreversible.

---

## Research Question

> **RQ13:** Can latent mental rollouts reduce irreversible navigation failures compared with purely reactive replanning?

This contribution studies:

- latent world models,
- RSSM-style belief states,
- imagined rollouts,
- random shooting / model-predictive planning,
- recoverability-aware sequence scoring,
- irreversibility penalties,
- rollout auditability.

---

## Conceptual Pipeline

```text
real observation
      ↓
RSSM posterior update
      ↓
latent belief state (h, z)
      ↓
imagine candidate action sequences
      ↓
score return + effort + recoverability + irreversibility
      ↓
execute best sequence or trigger safe mode
```

---

## Existing World Model

The existing C13 implementation includes:

- `RSSMConfig`,
- `RSSM`,
- `WorldModelPlanner`,
- latent posterior update,
- prior rollout,
- reward prediction,
- discounted imagined return,
- random action-sequence generation.

This provides a compact model-based planning skeleton similar in spirit to Dreamer-style planning, while remaining lightweight and numpy-only.

---

## New Upgrade Added

C13 now includes:

```text
rollout_auditor.py
```

The new audit layer evaluates candidate imagined sequences using:

- imagined discounted return,
- action effort,
- terminal latent norm,
- recoverability proxy,
- irreversibility flag,
- final rollout score,
- selected sequence.

This makes world-model planning more explainable and scientifically auditable.

---

## Files

```text
13_latent_world_model/
├── README.md
├── latent_world_model.py
├── rollout_auditor.py
├── docs/
│   └── SCIENTIFIC_UPGRADE.md
├── experiments/
│   └── eval_rollout_audit.py
└── results/
    └── c13_rollout_audit.csv
```

---

## Quick Start

Run the rollout audit benchmark:

```bash
python contributions/13_latent_world_model/experiments/eval_rollout_audit.py
```

This generates:

```text
contributions/13_latent_world_model/results/c13_rollout_audit.csv
```

---

## Benchmark Sequences

The benchmark compares:

| Sequence | Meaning |
|---|---|
| `cautious_forward` | Low-effort forward motion |
| `aggressive_forward` | High-speed forward commitment |
| `turning_probe` | Exploratory turning motion |
| `retreat_recover` | Conservative recovery-oriented action |
| `oscillatory_uncertain` | Unstable high-effort sequence |

---

## Rollout Audit Metrics

| Metric | Meaning |
|---|---|
| Imagined return | Discounted reward predicted by the world model |
| Action effort | Average action magnitude |
| Terminal latent norm | Proxy for how unfamiliar/extreme the imagined terminal state is |
| Recoverability proxy | Interpretable proxy for future recovery freedom |
| Irreversible flag | Whether recoverability falls below threshold |
| Final score | Combined selection score |

---

## Scientific Contribution

The upgraded C13 contribution is not simply:

> Imagine future trajectories and pick the highest reward.

It is stronger:

> Audit imagined futures using return, effort, latent familiarity, recoverability, and irreversibility before selecting an action sequence.

This makes the world model useful for safety-aware planning rather than only reward prediction.

---

## Integration

- **Uses:** C04 recoverability and irreversibility concepts
- **Can trigger:** C05 safe mode when imagined futures degrade
- **Can consume:** C12 diffusion occupancy risk maps as future-risk priors
- **Supports:** C22 reinforcement learning and curriculum learning
- **Production extension:** replace numpy RSSM with PyTorch GRU / RSSM / Dreamer-style components

Recommended runtime interface:

```text
world_model_input = {
    observation,
    previous_action,
    candidate_sequences,
    recoverability_checker,
    risk_prior
}
```

---

## Limitations

- The RSSM is a lightweight numpy stub, not a trained DreamerV3 implementation.
- The recoverability proxy is based on terminal latent magnitude, not formal reachability.
- The benchmark is synthetic and intended for auditability.
- Real use requires training on logged trajectories and validating imagined rollouts against real futures.
- Random shooting should eventually be replaced with CEM or MPC-style optimization.

---

## Next Research Step

The strongest extension is recoverability-aware latent MPC:

```text
candidate action sequences
      ↓
imagined futures
      ↓
recoverability-aware MPC selection
      ↓
execution or safe-mode fallback
```

This would connect the world model directly to C04 and C05.

---

## Conclusion

Contribution 13 establishes the latent predictive-planning layer of DynNav.

The upgraded version makes the module more research-ready by adding auditable rollout metrics for return, effort, recoverability, and irreversibility.

[C13 experimental scope and outstanding checks](../../docs/RESEARCH_PROGRESS_MATRIX.md#c13)

[Experimental results and limitations](../../docs/PHASE2_RESULTS.md)
