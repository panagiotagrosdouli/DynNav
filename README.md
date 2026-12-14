# DynNav — Autonomous Robotics Research

**Panagiota Grosdouli** · [Ελληνικά](README_GR.md) · [Publication](paper/dynnav_r/main.tex) · [Reproducibility](docs/REPRODUCIBILITY.md)

DynNav investigates autonomous, adaptive, risk-aware navigation with recoverability as a central research quantity. Its canonical publication studies history-conditioned safe-return planning under action-triggered topology hazards. The broader programme comprises 26 registered contribution tracks and a separate C27 theory proposal.

[![CI](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/ci.yml/badge.svg)](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/ci.yml) [![Documentation](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/documentation.yml/badge.svg)](https://github.com/panagiotagrosdouli/DynNav/actions) [![License](https://img.shields.io/badge/license-Apache--2.0-4C1.svg)](LICENSE)

## ROS 2 SLAM, Gazebo and RViz2

The [actual Gazebo/RViz2 MP4 and GIF artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49323193286/artifacts/16772723540) contains the screen recording, live SLAM map, navigation report and SHA-256 file checks. The ROS 2 Jazzy baseline Nav2 stack passed all readiness checks: 112 × 102 map cells at 0.05 m resolution, 1,174 known cells, 1,077 free cells, LiDAR, odometry and TF2. The goal action returned success, but independent displacement was 0.264 m (required 0.30 m): **the stricter navigation gate failed**. This is a shared TurtleBot3 baseline experiment, not evidence that every dedicated robot runs SLAM or the DynNav planner.

[Capture source](scripts/slam_video/record.sh) · [workflow](.github/workflows/slam-video.yml) · [SLAM readiness and goal geometry](ros2_ws/src/dynnav_bringup/) · [RGB-D reconstruction](robots/rgbd/README.md) · [LiDAR mapping](robots/lidar/report.json)

## Dedicated robot contributions — C01–C26

| Atlas — C01 | Iris — C11 | Splat — C23 |
|:---:|:---:|:---:|
| [![Atlas](contributions/01_learned_astar/robot/rendered.gif)](contributions/01_learned_astar/README.md) | [![Iris](contributions/11_vlm_navigation_agent/robot/rendered.gif)](contributions/11_vlm_navigation_agent/README.md) | [![Splat](contributions/23_gaussian_splatting_mapper/robot/rendered.gif)](contributions/23_gaussian_splatting_mapper/README.md) |

**Evidence at a glance:** all 26 robot models passed motion/communications commissioning (2,626 world poses, 2,626 odometry messages and 2,799 IMU messages). Seven independently verified rendered batches contain 130 retained PNG frames and 27,054 ROS messages. 24 contribution-specific bounded gates passed; C21 and C22 policy evaluation failed. None establishes physical deployment or complete research validation. The separate visual recordings are commissioning evidence, not recordings of the corresponding algorithm-specific missions.

| ID / robot | Research direction | Detailed READMEs | Own video preview | Scoped mission |
|---|---|---|---|---|
| C01 · Atlas | Learned A* | [EN](contributions/01_learned_astar/README.md) · [GR](contributions/01_learned_astar/README_GR.md) | [Clip](contributions/01_learned_astar/robot/rendered.gif) | Scoped PASS |
| C02 · Sigma | Uncertainty calibration | [EN](contributions/02_uncertainty_calibration/README.md) · [GR](contributions/02_uncertainty_calibration/README_GR.md) | [Clip](contributions/02_uncertainty_calibration/robot/rendered.gif) | Scoped PASS |
| C03 · Aegis | Belief and risk planning | [EN](contributions/03_belief_risk_planning/README.md) · [GR](contributions/03_belief_risk_planning/README_GR.md) | [Clip](contributions/03_belief_risk_planning/robot/rendered.gif) | Scoped PASS |
| C04 · Odysseus | Irreversibility and returnability | [EN](contributions/04_irreversibility_returnability/README.md) · [GR](contributions/04_irreversibility_returnability/README_GR.md) | [Clip](contributions/04_irreversibility_returnability/robot/rendered.gif) | Scoped PASS |
| C05 · Sentinel | Safe-mode navigation | [EN](contributions/05_safe_mode_navigation/README.md) · [GR](contributions/05_safe_mode_navigation/README_GR.md) | [Clip](contributions/05_safe_mode_navigation/robot/rendered.gif) | Scoped PASS |
| C06 · Relay | Energy and connectivity | [EN](contributions/06_energy_connectivity/README.md) · [GR](contributions/06_energy_connectivity/README_GR.md) | [Clip](contributions/06_energy_connectivity/robot/rendered.gif) | Scoped PASS |
| C07 · Scout | Next-best view | [EN](contributions/07_next_best_view/README.md) · [GR](contributions/07_next_best_view/README_GR.md) | [Clip](contributions/07_next_best_view/robot/rendered.gif) | Scoped PASS |
| C08 · Guardian | Security IDS | [EN](contributions/08_security_ids/README.md) · [GR](contributions/08_security_ids/README_GR.md) | [Clip](contributions/08_security_ids/robot/rendered.gif) | Scoped PASS |
| C09 · Convoy | Multi-robot navigation | [EN](contributions/09_multi_robot/README.md) · [GR](contributions/09_multi_robot/README_GR.md) | [Clip](contributions/09_multi_robot/robot/rendered.gif) | Scoped PASS |
| C10 · Agora | Human, language and ethics | [EN](contributions/10_human_language_ethics/README.md) · [GR](contributions/10_human_language_ethics/README_GR.md) | [Clip](contributions/10_human_language_ethics/robot/rendered.gif) | Scoped PASS |
| C11 · Iris | VLM navigation | [EN](contributions/11_vlm_navigation_agent/README.md) · [GR](contributions/11_vlm_navigation_agent/README_GR.md) | [Clip](contributions/11_vlm_navigation_agent/robot/rendered.gif) | Scoped PASS |
| C12 · Nimbus | Diffusion occupancy | [EN](contributions/12_diffusion_occupancy/README.md) · [GR](contributions/12_diffusion_occupancy/README_GR.md) | [Clip](contributions/12_diffusion_occupancy/robot/rendered.gif) | Scoped PASS |
| C13 · Orion | Latent world model | [EN](contributions/13_latent_world_model/README.md) · [GR](contributions/13_latent_world_model/README_GR.md) | [Clip](contributions/13_latent_world_model/robot/rendered.gif) | Scoped PASS |
| C14 · Socrates | Causal risk attribution | [EN](contributions/14_causal_risk_attribution/README.md) · [GR](contributions/14_causal_risk_attribution/README_GR.md) | [Clip](contributions/14_causal_risk_attribution/robot/rendered.gif) | Scoped PASS |
| C15 · Pulse | Neuromorphic sensing | [EN](contributions/15_neuromorphic_sensing/README.md) · [GR](contributions/15_neuromorphic_sensing/README_GR.md) | [Clip](contributions/15_neuromorphic_sensing/robot/rendered.gif) | Scoped PASS |
| C16 · Federator | Federated learning | [EN](contributions/16_federated_nav_learning/README.md) · [GR](contributions/16_federated_nav_learning/README_GR.md) | [Clip](contributions/16_federated_nav_learning/robot/rendered.gif) | Scoped PASS |
| C17 · Cartographer | Topological semantic maps | [EN](contributions/17_topological_semantic_maps/README.md) · [GR](contributions/17_topological_semantic_maps/README_GR.md) | [Clip](contributions/17_topological_semantic_maps/robot/rendered.gif) | Scoped PASS |
| C18 · Shield | Formal safety shields | [EN](contributions/18_formal_safety_shields/README.md) · [GR](contributions/18_formal_safety_shields/README_GR.md) | [Clip](contributions/18_formal_safety_shields/robot/rendered.gif) | Scoped PASS |
| C19 · Hermes | LLM mission planning | [EN](contributions/19_llm_mission_planner/README.md) · [GR](contributions/19_llm_mission_planner/README_GR.md) | [Clip](contributions/19_llm_mission_planner/robot/rendered.gif) | Scoped PASS |
| C20 · Clarity | Multimodal failure explanation | [EN](contributions/20_multimodal_failure_explainer/README.md) · [GR](contributions/20_multimodal_failure_explainer/README_GR.md) | [Clip](contributions/20_multimodal_failure_explainer/robot/rendered.gif) | Scoped PASS |
| C21 · Pioneer | PPO navigation | [EN](contributions/21_ppo_navigation_agent/README.md) · [GR](contributions/21_ppo_navigation_agent/README_GR.md) | [Clip](contributions/21_ppo_navigation_agent/robot/rendered.gif) | Evaluation failed |
| C22 · Mentor | Curriculum RL | [EN](contributions/22_curriculum_rl/README.md) · [GR](contributions/22_curriculum_rl/README_GR.md) | [Clip](contributions/22_curriculum_rl/robot/rendered.gif) | Evaluation failed |
| C23 · Splat | Gaussian splatting | [EN](contributions/23_gaussian_splatting_mapper/README.md) · [GR](contributions/23_gaussian_splatting_mapper/README_GR.md) | [Clip](contributions/23_gaussian_splatting_mapper/robot/rendered.gif) | Scoped PASS |
| C24 · Radiance | NeRF uncertainty | [EN](contributions/24_nerf_uncertainty/README.md) · [GR](contributions/24_nerf_uncertainty/README_GR.md) | [Clip](contributions/24_nerf_uncertainty/robot/rendered.gif) | Scoped PASS |
| C25 · Resilient | Adversarial robustness | [EN](contributions/25_adversarial_attack_simulator/README.md) · [GR](contributions/25_adversarial_attack_simulator/README_GR.md) | [Clip](contributions/25_adversarial_attack_simulator/robot/rendered.gif) | Scoped PASS |
| C26 · Harmonia | Swarm consensus | [EN](contributions/26_swarm_consensus/README.md) · [GR](contributions/26_swarm_consensus/README_GR.md) | [Clip](contributions/26_swarm_consensus/robot/rendered.gif) | Scoped PASS |

[C27 — Recoverability Theory](contributions/27_Recoverability_Theory/README.md) is a proposal, without its own robot/video or registered benchmark. [Hybrid A*](contributions/hybrid_learned_astar/README.md) relates to C01 and is not an additional fleet member.

## Repository navigation

| Layer | Entry point |
|---|---|
| Robot models, SDF, sensors and reproduction | [Fleet catalogue](robots/README.md) |
| Measured results, training and negative outcomes | [Phase 2 results](docs/PHASE2_RESULTS.md) · [progress matrix](docs/RESEARCH_PROGRESS_MATRIX.md) |
| Original archives and verification | [Archive manifest](robots/rendered_archives.json) · [verified report](robots/rendered_verification_49300308130.json) |
| Code and ROS 2 | [Core](dynnav/) · [ROS workspace](ros2_ws/) · [mission runners](scripts/research_missions/) · [rendered experiments](scripts/rendered_fleet/) |
| Scientific audit and datasets | [Research status](docs/MASTER_RESEARCH_STATUS.md) · [authentic data audit](docs/AUTHENTIC_DATA_REPO_AUDIT_2026-12-10.md) · [evidence](evidence/) |
| Tests, experiments and paper | [Tests](tests/) · [experiments](experiments/) · [paper](paper/) |

The detailed original scientific account follows; previous measurements, caveats and research history are retained. The [research-to-reality programme](docs/REAL_INTEGRATION_LEDGER.md) and [bilingual evidence index](docs/AUTHENTIC_CONTRIBUTION_INDEX.md) distinguish recorded data, simulation and physical experiments.

## Canonical publication focus

**History-Conditioned Safe-Return Planning for Autonomous Robots under Action-Triggered Topology Hazards**

> **Same place does not always mean the same planning state.**

DynNav studies autonomous navigation in environments where a robot's **executed actions can change future topology**. Two trajectories can end at the same geometric location while leaving the robot with different safe-return options because one trajectory activated a future hazard and the other did not.

[English](README.md) · [Ελληνικά](README_GR.md) · [Repository guide](docs/REPOSITORY_GUIDE.md) · [IEEE manuscript](paper/dynnav_r/main.tex)

[![CI](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/ci.yml/badge.svg)](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/ci.yml)
[![Paper](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/paper-build.yml/badge.svg)](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/paper-build.yml)
[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12-3776AB)](pyproject.toml)
[![ROS 2](https://img.shields.io/badge/ROS_2-Jazzy-22314E)](ros2_ws/src/dynnav_nav2_cpp/README.md)
[![License](https://img.shields.io/badge/license-Apache--2.0-4C1.svg)](LICENSE)

## The idea in 20 seconds

Consider two histories that reach the same cell:

```text
History A: start ── trigger ──► x     hazard activated
History B: start ── detour  ──► x     hazard not activated
```

Both robots are at the same geometric state `x`, but they do not necessarily have the same future:

```text
x_A = x_B

P(return | x, H_A) ≠ P(return | x, H_B)
```

A planner that reasons only about position aliases these cases. DynNav instead plans over the augmented state

```text
(position, activated-hazard history) = (x, H)
```

so the consequences of **what the robot actually executed** remain part of the planning problem.

## Why this matters

A shortest path can be attractive now while committing the robot to a future topology change that makes safe return impossible if a closure realizes. DynNav explicitly reasons about this commitment instead of treating future hazard probability as a state-only map.

The project asks a narrow research question:

> **Does executed path history contain recoverability-relevant information that a state-only future-risk model discards when robot actions activate future topology hazards?**

## What is implemented

- **Exact history-aware A\*** over `(grid cell, activated hazards)`
- **Exact safe-return probability** for bounded hazard sets
- **State-only, shortest-path, hard safe-return, and approximation baselines**
- **Critical-cut approximation** with retained counterexamples showing where it fails
- **Paired stochastic and held-out geometric evaluation**
- **C++ ROS 2 Jazzy / Nav2 global planner**
- **Persistent executed-history tracking**: planned paths do not activate hazards
- **Gazebo benchmark infrastructure** for action-triggered topology changes
- **Reproducible evidence pipeline** with frozen protocols, statistical tests, negative results, and explicit limitations

## Representative evidence

In the retained constructed evaluations, the exact history-aware planner avoids action-triggered closures that cause high irreversible-failure rates for shortest/state-only planning:

| Scenario | Shortest / state-only failure | Exact history-aware failure |
|---|---:|---:|
| 3-module execution, `p=0.8` | 0.992 | 0.000 |
| Held-out 6 modules | 0.992 | 0.000 |
| Fork topology | 0.810 | 0.000 |
| L-room topology | 0.756 | 0.000 |
| Chamber topology | 0.890 | 0.000 |

These are **mechanism-level results in controlled synthetic/geometric environments**, not evidence of universal planner superiority or real-world safety.

An important negative result is retained as well: hard safe-return constraints can match the zero-hazard behavior of the soft history-aware objective in some tested environments. The main contribution is therefore the **history-conditioned state representation and action-triggered return-connectivity model**, not a claim that one objective always wins.

## From research model to robotics stack

```text
Executed robot motion
        │
        ▼
Directed trigger detection
        │
        ▼
Activated hazard history H
        │
        ├──────────────► Safe-return model R(x, H)
        │                         │
        ▼                         ▼
   Nominal cost ─────────► History-aware search
                                  │
                                  ▼
                            ROS 2 / Nav2
                                  │
                                  ▼
                         Gazebo validation
```

The ROS 2 implementation preserves hazard history from **executed transitions**, not from paths that were merely planned. This distinction is part of the core semantics of DynNav.

## Quick start

### Python

```bash
git clone https://github.com/panagiotagrosdouli/DynNav.git
cd DynNav
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev,researcher,dashboard]"

dynnav-demo
```

Run the regression suite:

```bash
python -m pytest -q
ruff check dynnav ros2_ws/src/dynnav_nav2_benchmark
```

### ROS 2 Jazzy / Nav2

```bash
source /opt/ros/jazzy/setup.bash
rosdep install --from-paths ros2_ws/src --ignore-src --rosdistro jazzy -r -y
colcon build --base-paths ros2_ws/src --packages-select dynnav_nav2_cpp dynnav_nav2_benchmark
source install/setup.bash
colcon test --packages-select dynnav_nav2_cpp dynnav_nav2_benchmark
```

> **Research status:** DynNav is an active research prototype. It does not claim safety certification, arbitrary-map generalization, calibrated real-world hazard probabilities, universal planner superiority, or demonstrated physical-robot efficacy.

---

## Core model

### Action-triggered topology hazards

The reference semantics are implemented in [`dynnav/commitment_hazard.py`](dynnav/commitment_hazard.py). A directed transition can activate a stochastic future closure elsewhere in the environment:

```text
(source -> target)  =>  activate hazard h
```

The semantics deliberately separate planning, execution, activation, and realization:

```text
transition planned
      |
transition executed
      |
hazard activated
      |
closure may or may not realize
```

**Planned paths never activate hazards.** Persistent hazard history changes only when the corresponding transition is actually executed.

### Exact safe-return probability

For bounded hazard sets, DynNav enumerates possible future closure realizations and checks connectivity to a designated safe region. The reference implementation is primarily in:

- [`dynnav/recoverability_belief.py`](dynnav/recoverability_belief.py)
- [`dynnav/recoverability_estimation.py`](dynnav/recoverability_estimation.py)
- [`dynnav/recoverability_cut.py`](dynnav/recoverability_cut.py)

The target quantity is

```text
R(x, H) = P(safe return | x, H)
```

rather than a generic local risk score.

### History-aware planning

The exact reference planner is [`dynnav/planners/commitment_aware_astar.py`](dynnav/planners/commitment_aware_astar.py). Its search state is

```text
(GridCell, frozenset[activated hazard indices])
```

and its soft objective augments nominal transition cost with a recoverability term based on

```text
1 - P(safe return | next state, activated history)
```

The main planner families are:

| Planner | Role |
|---|---|
| Shortest path | geometric baseline |
| State-only hazard/reliability planner | marginal future-risk baseline |
| Exact history-aware planner | augmented-state reference method |
| Critical-cut planner | faster approximation |
| Hard safe-return planner | probability-threshold baseline |

The soft history-aware objective is **not** assumed to dominate every alternative. Hard safe-return constraints can match or outperform it in some tested environments.

---

## Main contributions

DynNav provides:

1. an action-triggered topology-hazard model in which executed robot transitions can change the distribution of future connectivity;
2. a constructive same-state/different-history example showing that equal geometric states can have different exact safe-return probabilities;
3. an augmented-state history-aware planner;
4. an exact future-connectivity oracle for bounded hazard sets;
5. critical-cut and related online approximations;
6. adversarial counterexamples that expose approximation failure boundaries;
7. paired stochastic evaluation using common random numbers (CRN);
8. held-out horizon/probability and hand-authored geometric evaluations;
9. a C++ ROS 2 Jazzy/Nav2 implementation with persistent executed-history state;
10. a frozen action-triggered Gazebo protocol and explicit validity rules;
11. a claim-evidence/falsification pipeline linking publication-facing claims to retained artifacts and limitations.

---

## Key retained evidence

| Study | State-only / shortest | Exact history-aware | Scope |
|---|---:|---:|---|
| 3-module execution, `p=0.8` | 0.992 failure | 0.000 | controlled mechanism |
| Held-out 6 modules | 0.992 | 0.000 | repeated-module horizon extension |
| Held-out 7 modules | 0.998 | 0.000 | repeated-module horizon extension |
| Held-out 8 modules | 1.000 | 0.000 | repeated-module horizon extension |
| Fork | 0.810 | 0.000 | frozen hand-authored topology |
| L-room | 0.756 | 0.000 | frozen hand-authored topology |
| Chamber | 0.890 | 0.000 | frozen hand-authored topology |

The larger-module and geometric studies use 500 paired CRN seeds per reported scenario. These results are evidence for the mechanism **within the tested constructed families**; they are not evidence of universal or arbitrary-map generalization.

### Important negative result

The geometric Pareto study showed that hard safe-return constraints can also select zero-hazard routes and can have lower single-run planning latency in some cases. The supported contribution is therefore about **history-conditioned state representation and action-triggered return-connectivity**, not universal superiority of the soft objective.

The critical-cut approximation also has an explicit joint-failure counterexample: with two parallel return corridors and independent closure probability `p`, exact return probability can be `1 - p^2` while a single-critical-cut approximation remains optimistic. This failure case is intentionally retained.

Authoritative paper-facing values and provenance live in [`paper/dynnav_r/evidence_manifest.json`](paper/dynnav_r/evidence_manifest.json).

---

## Experimental methodology

The evaluation stack is designed around matched comparisons and retained evidence rather than isolated demo runs. It includes:

- paired common-random-number comparisons;
- deterministic seed policies;
- exact McNemar tests for paired binary outcomes;
- paired bootstrap confidence intervals;
- equivalence/non-inferiority utilities where appropriate;
- operational mission/recovery/failure labels;
- path-length, latency, replanning and risk measurements;
- frozen configurations and machine-readable artifacts;
- provenance manifests tying reported values to retained outputs.

When planners share a generated world or latent event realization, analysis uses the paired denominator rather than treating rows as independent observations.

The current experiment contract is [`EXPERIMENT_PROTOCOL_V3.md`](EXPERIMENT_PROTOCOL_V3.md). The historical J0-J3 protocol is retained under [`docs/archive/EXPERIMENT_PROTOCOL_V2_J0J3.md`](docs/archive/EXPERIMENT_PROTOCOL_V2_J0J3.md) as research history rather than as the current paper claim.

### Main experiment families

The publication-facing evaluation includes:

- same-state/different-history information-gap construction;
- analytic commitment phase-boundary tests;
- stochastic commitment execution;
- critical-cut scaling;
- held-out probability/horizon generalization;
- geometric held-out topologies (`fork`, `l_room`, `chamber_two_trigger`);
- joint-cut adversarial counterexample;
- soft-history versus hard-safe-return Pareto sweeps.

Experiment implementations live primarily in [`dynnav/experiments/`](dynnav/experiments/) and reproducible runners in [`scripts/`](scripts/).

---

## ROS 2 / Nav2 implementation

The publication-facing C++ package is [`ros2_ws/src/dynnav_nav2_cpp`](ros2_ws/src/dynnav_nav2_cpp).

The C++ core includes:

- augmented `(costmap cell, activated-hazard bitmask)` search state;
- exact small-hazard return-connectivity enumeration;
- `initial_active_mask` support for replanning after previous triggers;
- soft history-aware transition cost;
- proactive trigger-avoidance tests;
- same-cell/different-history reliability tests;
- retained-history online replanning tests.

The Nav2 plugin implements `nav2_core::GlobalPlanner` and exposes shortest/history modes through the same implementation for controlled comparisons.

### Executed-history semantics

Persistent state is updated from actual execution rather than planned geometry. The plugin subscribes to

```text
dynnav/executed_transition
```

with transitions encoded as

```text
sx:sy>tx:ty
```

This prevents a planned-but-never-executed path from incorrectly modifying the future environment state.

---

## Action-triggered Gazebo protocol

The benchmark package is [`ros2_ws/src/dynnav_nav2_benchmark`](ros2_ws/src/dynnav_nav2_benchmark). It supports Gazebo blocker injection, Nav2 execution, planner-path observation, global-costmap snapshots, blocker-observation validation, independent recovery-reachability checks, validity/exclusion labels, retained traces, and balanced planner ordering.

The frozen action-triggered scenario is defined in [`sandbox_history_triggered_events.yaml`](ros2_ws/src/dynnav_nav2_benchmark/config/sandbox_history_triggered_events.yaml) and documented in [`ACTION_TRIGGER_PROTOCOL.md`](ros2_ws/src/dynnav_nav2_benchmark/ACTION_TRIGGER_PROTOCOL.md).

The first frozen trigger is

```text
(174,189) -> (175,189)
```

with closure cell `(181,191)` and declared closure probability `p = 0.8`.

Protocol rules include:

- trigger credit only from observed consecutive states quantizing to the configured directed adjacent cells;
- same-cell samples are ignored;
- observation gaps are reported and never interpolated;
- the latent closure draw is paired across planners;
- the physical blocker moves only when the trigger is observed and the paired latent closure realizes;
- trigger avoidance is a valid planner outcome;
- planned geometry never activates the hazard.

The frozen protocol should not be confused with a claim of completed physical-robot or broad real-world efficacy.

---

## Repository structure

```text
dynnav/                             Python research core
  planners/                         exact/approximate/baseline planners
  experiments/                      controlled and held-out studies
  evaluation/                       statistics and outcome metrics

ros2_ws/src/dynnav_nav2_cpp/        C++ Nav2 history-aware planner
ros2_ws/src/dynnav_nav2_benchmark/  ROS/Gazebo validation infrastructure
paper/dynnav_r/                      IEEE manuscript + evidence manifest
results/                             retained experiment outputs
scripts/                             reproducible runners and audits
tests/                               regression/research-contract tests
configs/                             experiment configuration
docs/                                scientific + engineering documentation
docs/archive/                        historical protocols/audits
app/                                 Streamlit research lab
apps/api/ + apps/web/                research API/workspace
contributions/                       exploratory programme; not paper evidence
```

The repository contains historical prototypes and exploratory modules in addition to the canonical publication path. Their presence does **not** imply equal validation maturity or support for the current paper claims. See [`docs/REPOSITORY_GUIDE.md`](docs/REPOSITORY_GUIDE.md) for the authoritative code/evidence map.

---

## Evidence hierarchy and reproducibility

DynNav distinguishes implementation from empirical evidence:

| Level | Meaning |
|---|---|
| A | deterministic implementation/unit-test evidence |
| B | controlled mechanism evidence |
| C | retained comparative stochastic/geometric evidence |
| D | ROS 2/Nav2 integration evidence |
| E | execution-level validation under frozen protocol contracts |

A publication-facing claim is expected to have implementation, regression coverage, frozen configuration/seed policy, retained machine-readable output, provenance, appropriate paired/statistical analysis, and an explicit limitation or failure boundary.

Key evidence documents are:

- [`paper/dynnav_r/evidence_manifest.json`](paper/dynnav_r/evidence_manifest.json) — authoritative numerical provenance;
- [`CLAIM_EVIDENCE_MATRIX.md`](CLAIM_EVIDENCE_MATRIX.md) — supported, partial and unsupported claims;
- [`EXPERIMENT_PROTOCOL_V3.md`](EXPERIMENT_PROTOCOL_V3.md) — current experiment semantics;
- [`FAILURE_CASES.md`](FAILURE_CASES.md) — falsification and negative cases.

The manuscript and evidence pipeline are CI-checked so publication-facing numerical claims remain tied to retained artifacts.

---

## Failure cases and limitations

DynNav intentionally retains tests that weaken or delimit the preferred method. The falsification suite includes same-state/same-history controls, reverse-direction trigger controls, sampling gaps, unrealized events, false conservatism, hard-constraint equivalence, critical-cut joint failures, probability miscalibration, correlated closures, delayed revelation, kinodynamic mismatch, and geometric-generalization limits.

DynNav does **not** currently establish:

- formal safety guarantees or safety certification;
- universal planner superiority;
- calibrated real-world closure probabilities;
- arbitrary-map or broad real-world generalization;
- collision-avoidance or kinodynamic completeness of the grid model;
- physical-robot efficacy or hardware reliability;
- exactness of the critical-cut approximation;
- dominance of the soft objective over hard safe-return constraints.

The strongest current empirical evidence is controlled synthetic/geometric simulation, complemented by software and ROS integration evidence.

---

## Research evolution

DynNav began with a broader J0-J3 risk/recoverability-aware replanning framework and progressively narrowed its publication-facing question. Early work established deterministic replanning, dynamic route invalidation, risk-aware scoring, operational recovery definitions, paired evaluation, artifact retention, and failure taxonomies.

The project then replaced vague structural recoverability with explicit future-connectivity probability, introduced action-triggered hazards, demonstrated same-state/different-history aliasing, implemented augmented-state planning, added approximation counterexamples and held-out evaluations, and transferred the mechanism into ROS 2/Nav2.

Historical protocols and audits remain under [`docs/archive/`](docs/archive/) for provenance. They should not be interpreted as the current paper claim.

---

## Reviewer path

For a fast technical review, read in this order:

1. [`paper/dynnav_r/main.tex`](paper/dynnav_r/main.tex) — scientific argument and results.
2. [`paper/dynnav_r/evidence_manifest.json`](paper/dynnav_r/evidence_manifest.json) — artifact/run provenance.
3. [`CLAIM_EVIDENCE_MATRIX.md`](CLAIM_EVIDENCE_MATRIX.md) — supported vs. unsupported claims.
4. [`EXPERIMENT_PROTOCOL_V3.md`](EXPERIMENT_PROTOCOL_V3.md) — current experiment semantics.
5. [`FAILURE_CASES.md`](FAILURE_CASES.md) — falsification and negative cases.
6. [`dynnav/commitment_hazard.py`](dynnav/commitment_hazard.py) — action-trigger model.
7. [`dynnav/planners/commitment_aware_astar.py`](dynnav/planners/commitment_aware_astar.py) — exact reference planner.
8. [`ros2_ws/src/dynnav_nav2_cpp`](ros2_ws/src/dynnav_nav2_cpp) — C++ Nav2 implementation.
9. [`ros2_ws/src/dynnav_nav2_benchmark`](ros2_ws/src/dynnav_nav2_benchmark) — ROS/Gazebo benchmark.
10. [`docs/REPOSITORY_GUIDE.md`](docs/REPOSITORY_GUIDE.md) — canonical repository map.

---

## Paper and citation

The current manuscript is [`paper/dynnav_r/main.tex`](paper/dynnav_r/main.tex):

> **When the Same Place Is Not the Same State: History-Conditioned Safe-Return Planning under Action-Triggered Topology Hazards**

Citation metadata is provided in [`CITATION.cff`](CITATION.cff). Please use that file for the repository's current citation metadata rather than copying author/version information from secondary documentation.

---

## Policies and supporting documents

[Repository guide](docs/REPOSITORY_GUIDE.md) · [Real-data validation](docs/REAL_DATA_VALIDATION.md) · [Claims](CLAIM_EVIDENCE_MATRIX.md) · [Current protocol](EXPERIMENT_PROTOCOL_V3.md) · [Failure cases](FAILURE_CASES.md) · [Research archive](docs/archive/README.md) · [Contributing](CONTRIBUTING.md) · [Citation](CITATION.cff) · [Security](SECURITY.md) · [License](LICENSE)

## Recorded-data integration and DynNav 2.0 development — 2026-12-09

The typed Dingo observation adapter, causal LiDAR–odometry pairing, ROS 2 recorded scan replay and exploratory occupancy-grid mapping/planning have been merged. The recorded-map history-planner experiment retained five equal-length routes under one synthetic closure per query; no comparative advantage was established. See the [integration ledger](docs/REAL_INTEGRATION_LEDGER.md) and [recorded-map experiment evidence](evidence/recorded_dingo_history_planner_2026-12-09.json).

The correlated closure extension adds a finite joint-distribution oracle and Python augmented-state planner integration. The [frozen synthetic benchmark v1.1](experiments/protocols/correlated_hazard_benchmark_v1_1.yaml) was executed with 6,000 paired latent outcomes and 36,000 method evaluations; see its [retained evidence](evidence/correlated_monte_carlo_v1_1_2026-12-09/manifest.json). The two maps share a topology family; correlated and independent history-aware success tied, with shorter correlated routes under negative dependence. The current manuscript and independent-only consumers, including the cut planner and existing execution simulator, must not be interpreted as supporting correlated hazards. The Python hard-return planner now accepts explicit finite joint distributions and retains prior executed activation indices at replanning; this is a model-conditional constraint, not a physical safety guarantee. No physical-robot efficacy is claimed.

The C++ Nav2 history search now accepts explicit joint distributions and a hard return floor. [Cross-language parity evidence](evidence/correlated_cpp_parity_2026-12-09/manifest.json) records 992 passing fixed-model comparisons and a successful Jazzy build/plugin discovery. [Live Nav2 action evidence](evidence/live_correlated_nav2_2026-12-09.json) records 11 expected actual Jazzy planner-server responses (nine successful paths, two expected NO_VALID_PATH rejections) on a synthetic fixed costmap and injected transition-message stimuli. Correlated closed-loop Gazebo execution and physical validation remain separate milestones.


## Historical introductory context


## ROS 2 Jazzy / Gazebo Harmonic — recorded demonstrations

| Atlas (LiDAR) | Iris (RGB) | Splat (RGB-D) |
|:---:|:---:|:---:|
| ![Actual Atlas simulation frames](contributions/01_learned_astar/robot/rendered.gif) | ![Actual Iris simulation frames](contributions/11_vlm_navigation_agent/robot/rendered.gif) | ![Actual Splat simulation frames](contributions/23_gaussian_splatting_mapper/robot/rendered.gif) |

These animations use original Gazebo observer-camera frames from [run 49300308130](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130), not illustrative renders. [All 26 robots](robots/README.md) · [SHA-256 and ROS bag verification](robots/rendered_verification_49300308130.json).

**Live SLAM Toolbox / Nav2 / RViz recording:** [video capture workflow](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/slam-video.yml). A completed capture publishes the MP4, GIF, live map and navigation report in its `slam-rviz-gazebo-video` artifact. [Earlier live SLAM map and readiness evidence](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49317505964/artifacts/16769377139) (navigation gate failed on that run). [RGB-D and 3D reconstruction results](robots/rgbd/README.md) · [LiDAR point cloud](robots/lidar/map.pcd).

The fleet clips are motion/sensor commissioning, not a live SLAM demonstration or physical-robot video. The live video is not yet a verified artifact; its navigation outcome must be read from the recorded report.

[Phase 2 Gazebo missions, mapping and training results](docs/PHASE2_RESULTS.md)

[December 14 research status](docs/MASTER_RESEARCH_STATUS.md) · [Measured offline comparisons](docs/SCIENTIFIC_GAPS.md) · [C01–C26 tracker](docs/RESEARCH_PROGRESS_MATRIX.md)
## 26-robot fleet — measured Gazebo execution

**26/26 PASS for motion and communications commissioning**, using ROS 2 Jazzy / Gazebo Harmonic: 2,626 world pose samples, 2,626 wheel odometry messages and 2,799 IMU messages. These are measurements from executed simulation, not physical robot observations. Contribution-specific mission validation remains separate.

[Robot catalogue and measured trajectories](robots/README.md) · [Results JSON](robots/MEASURED_COMMISSIONING_2026-12-14.json) · [GitHub Actions run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965)


## DynNav research robot fleet — C01–C26

[Explore all 26 dedicated robot models, missions and ROS 2/Gazebo experiments](robots/README.md). Each contribution includes a robot schematic, SDF, sensor configuration and evidence links. Commissioning verifies motion and simulator telemetry, not all intended research algorithms or physical deployment.


[Latest repository-wide authentic-data audit / Νεότερος συνολικός έλεγχος](docs/AUTHENTIC_DATA_REPO_AUDIT_2026-12-10.md) — new recorded-data evidence and unresolved acquisition gates; original evidence history below is preserved.

## Authentic-data research programme (2026-12-10)

Every C01–C26 track now has an English and Greek README with its current evidence, negative outcomes and next data requirements. The [bilingual evidence index](docs/AUTHENTIC_CONTRIBUTION_INDEX.md) distinguishes verified offline experiments, recorded-data prerequisites, pending PRs and acquisitions still needed. [Transition policy](docs/AUTHENTIC_DATA_TRANSITION.md). The registered smoke suite remains a separate synthetic software control; no maturity or hardware claim is upgraded by this documentation.


**Author:** Panagiota Grosdouli

**Integrated Research Framework for Autonomous, Adaptive, Risk-Aware and Recoverability-Aware Robotics**

DynNav is an active robotics research programme investigating how autonomous systems can perceive, reason, plan, learn, act and recover in dynamic, uncertain and partially observed environments. Its canonical publication focuses on history-conditioned safe-return planning; its broader programme comprises 26 registered research directions at different levels of maturity.

> Plan with uncertainty. Act with awareness. Preserve the ability to recover.

### Research-to-Reality programme

The goal is to connect real recorded observations, calibrated perception, planning, learned models, runtime supervision and distributed robotics through reproducible experiments. This is a development objective, not a claim that every component is already integrated or physically validated.

| Research area | Registered directions |
|---|---|
| Planning and resources | C01 Learned A*; C03 Belief and Risk Planning; C04 Irreversibility and Returnability; C06 Energy and Connectivity |
| Perception and mapping | C02 Uncertainty Calibration; C07 Next-Best View; C12 Diffusion Occupancy; C15 Neuromorphic Sensing; C17 Topological Semantic Maps; C23 Gaussian Splatting Mapper; C24 NeRF Uncertainty |
| Learning and reasoning | C11 VLM Navigation Agent; C13 Latent World Model; C14 Causal Risk Attribution; C19 LLM Mission Planner; C20 Multimodal Failure Explainer; C21 PPO Navigation Agent; C22 Curriculum RL |
| Safety and human interaction | C05 Safe-Mode Navigation; C08 Security IDS; C10 Human, Language, and Ethics; C18 Formal Safety Shields; C25 Adversarial Attack Simulator |
| Distributed robotics | C09 Multi-Robot Navigation; C16 Federated Navigation Learning; C26 Swarm Consensus |

See the [canonical contribution registry](configs/contributions/registry.yaml), [execution matrix](docs/C02_C26_EXECUTION_MATRIX_2026-11-09.md), and [integration ledger](docs/REAL_INTEGRATION_LEDGER.md). The existing Python navigation core, ROS 2 packages, Streamlit laboratory, FastAPI service and Next.js workspace are the starting point for this programme.

```mermaid
flowchart TD
    A[Recorded or live observations] --> B[Provenance and calibration]
    B --> C[Localization, mapping and belief]
    C --> D[Risk, resources and recoverability]
    E[Validated mission proposal] --> F[Path planning]
    D --> F
    F --> G[Runtime safety supervision]
    G --> H[Authorized controller or simulation]
    H --> I[Executed transition observations]
    I --> D
    I --> J[Evidence and experiment artifacts]
```

This diagram describes the target integration architecture, not an assertion of complete end-to-end implementation. Real recorded-data analysis, genuine model training, ROS software integration, physics simulation and physical robot execution are distinct forms of evidence. Synthetic fixtures remain useful for verification but must never be presented as physical measurements. The project does not claim safety certification or physical-robot efficacy.

