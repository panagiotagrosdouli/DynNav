# DynNav — Autonomous Robotics & Recoverability Research

**Panagiota Grosdouli · Autonomous navigation, motion planning and safe autonomy under uncertainty**

[Ελληνικά](README_GR.md) · [Project website](https://dyn-nav.vercel.app) · [Start here](docs/START_HERE.md) · [Research manuscript](paper/dynnav_r/main.tex)

DynNav is an independent robotics research project exploring how autonomous mobile robots can plan and replan in partially observed, dynamically changing environments. It combines algorithmic research with ROS 2 / Nav2 integration, simulation and reproducible experiments.

## Research focus

The central research question is whether a robot should distinguish visits to the same geometric position when its previous actions have activated different future route-closure hazards. The publication track investigates history-conditioned safe-return reliability: predicted connectivity to a designated safe set under future closures, rather than a guarantee of physical return or collision avoidance.

- **Motion planning:** classical and learning-augmented search, belief-space planning and risk-aware replanning.
- **Recoverability:** history-dependent topology changes and safe-return reliability.
- **Robotics engineering:** ROS 2 Jazzy, native C++ Nav2 plugins, Python, Gazebo Harmonic and TurtleBot3.
- **Experimental validation:** baseline comparisons, automated tests, simulator recordings and documented failure cases.

## Explore the project

| Resource | Scope |
|---|---|
| [Five-minute project tour](docs/PROJECT_TOUR.md) | Quick introduction |
| [Core mathematics and algorithms](docs/REPOSITORY_GUIDE.md) | History-aware planning, exact connectivity oracles and approximations |
| [Robotics architecture](docs/SYSTEM_ARCHITECTURE.md) | Research stack and ROS 2 / Nav2 integration boundaries |
| [Contribution index](docs/CONTRIBUTION_INDEX.md) · [Research evidence](docs/AUTHENTIC_CONTRIBUTION_INDEX.md) | Contribution-specific evidence and open gates |
| [Datasets and experiments](docs/DATASET_EXECUTION_PROGRAM.md) | Recorded data, simulations and outstanding validation |
| [Reproducibility](docs/REPRODUCIBILITY.md) · [Limitations](docs/KNOWN_LIMITATIONS.md) · [Release readiness](paper/dynnav_r/RELEASE_READINESS_2026-12-19.md) | Experimental methods, evidence boundaries and publication gate |

**Research status:** ongoing. Native planner tests and selected live simulation missions are documented below, including failures and repeatability limitations. Physical robot validation and general safety or comparative superiority claims remain open.

## Evidence update — 2026-12-19

The exact-head [live mission run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/50463096310) on commit `7e8ef6c27bc6373b381b0802dc1e69e951a94b4c` completed successfully for C01, C03, C04 and C07. The first C03 attempt stopped during startup/readiness checks before planning; an isolated rerun of the same mission passed with Nav2 status 4, error code 0, terminal positioning error 0.095644 m and odometry displacement 0.445638 m. This rerun resolves that run's transient execution outcome, but it does not establish deterministic repeatability or comparative planner efficacy. The same commit also passed [CI](https://github.com/panagiotagrosdouli/DynNav/actions/runs/50463096312) and [documentation integrity](https://github.com/panagiotagrosdouli/DynNav/actions/runs/50463096334). No physical trial, general safety guarantee or comparative superiority is established.

### Historical evidence update — 2026-12-18

The [live mission repeat](https://github.com/panagiotagrosdouli/DynNav/actions/runs/50381742996) passed C03, C04 and C07; C01 failed before motion because observed start-cell center clearance (0.282843 m) was below the required 0.320711 m. C04 reported two successful legs with terminal errors 0.092644 m and 0.023489 m, identical outbound start/home coordinates and continuous inter-leg pose evidence ([artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/50381742996/artifacts/17265327461)). C07 passed on a straight route with identical classic/safe target selection. These observations are from job logs and artifact metadata, not independently downloaded archives. A subsequent [PR #603 live repeat](https://github.com/panagiotagrosdouli/DynNav/actions/runs/50383659917) passed C01 (status 4, error 0, final error 0.094375 m, odometry displacement 0.447817 m; [artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/50383659917/artifacts/17265897272)). Initial clearance was already sufficient, so a causal benefit of waiting is not established. C03 failed that repeat (status 6, error 105, final error 0.132687 m), demonstrating unresolved repeatability. No physical trial, general safety guarantee or comparative superiority is established.

## Evidence update — 2026-12-16

The [C01 controller repeat](docs/audits/C01_CONTROLLER_REPEAT_2026-12-16.md) records a failed shared-TurtleBot3 simulation mission (Nav2 status 6, error 105; final position error 0.115835 m; displacement 0.617872 m). Passing the separate 0.15 m position gate did not satisfy the active 0.10 m XY goal tolerance or the action-success gate. The conservative controller-path adaptation in PR #510 preserves the native planner result and is a candidate correction, not an accepted mission outcome. The December 16 C03 repeat passed on a straight route with identical native/controller points (0.550000 m); it does not demonstrate a causal benefit on turning routes or establish C01 success. See the [C03 evidence receipt](evidence/c03_verified_live_repeat_2026-12-16.json). No physical trial or general safety guarantee follows. [Evidence audit and scope](docs/audits/AGENT_04_INITIAL_AUDIT_2026-12-16.md).

**Whole-repository engineering validation (2026-12-15):** [audit and open acceptance gates](docs/audits/WHOLE_REPO_ROBOTICS_VALIDATION_2026-12-15.md) · [C00–C27 authentic-data registry](configs/contributions/real_data_gate.json) · [native C++/Python ROS 2 original sensor replay](.github/workflows/native-recorded-sensor-replay.yml) · [supervised physical capture protocol](scripts/real_robot/README.md). Recorded third-party data, Gazebo and physical DynNav trials remain distinct.


[Start here — project map](docs/START_HERE.md) · [Five-minute project tour](docs/PROJECT_TOUR.md) · [Contributing](CONTRIBUTING.md)

[Whole DynNav audit — C00–C27, repository inventory and completion gates](docs/audits/FULL_DYNNAV_AUDIT_2026-12-14.md)

[Dataset execution programme C01–C27 — actual sources, replay jobs, results and open gates](docs/DATASET_EXECUTION_PROGRAM.md)

**Panagiota Grosdouli** · [Ελληνικά](README_GR.md) · [IEEE manuscript](paper/dynnav_r/main.tex) · [Repository guide](docs/REPOSITORY_GUIDE.md)

[![ROS 2](https://img.shields.io/badge/ROS_2-Jazzy-22314E)](ros2_ws/src/dynnav_bringup/README.md)
[![CI](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/ci.yml/badge.svg)](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/ci.yml)
[![Documentation](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/documentation.yml/badge.svg)](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/documentation.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-4C1.svg)](LICENSE)

DynNav investigates autonomous navigation under uncertainty, dynamic topology and loss of recoverability. The research combines classical and learned planning, perception, safety supervision, mapping and distributed robotics, with 26 registered contribution tracks and one theory proposal. The central publication studies history-conditioned safe return under action-triggered topology hazards.

## C01 Atlas — native ROS 2 / Nav2 integration (2026-12-14)

[![C01 native ROS 2 evidence](https://img.shields.io/badge/C01_native_ROS_2-10%2F10_action_checks_passed-22863a)](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670615)

The C01 ERGO learned tie-break planner is now merged through [PR #424](https://github.com/panagiotagrosdouli/DynNav/pull/424) as a separate native C++ Nav2 GlobalPlanner, not a C00 substitute. It embeds the existing LILocBench Atlas MLP (seed 11), with Manhattan primary ordering, and provides a matched Manhattan baseline.

| Evidence gate | Verified result |
|---|---|
| ROS 2 Jazzy native build / plugin load / regression suite | PASS — 30 tests, zero errors, failures or skips |
| Actual planner-server ComputePathToPose on fixed 5 × 3 synthetic costmap | PASS — 10/10 checks; six successful paths, four expected NO_VALID_PATH rejections |
| Independent grid-cost reference | Both modes matched BFS costs 6, 6, 0; learned and baseline log identities present |
| Live SLAM / Gazebo / C01 FollowPath navigation | PASS in one bounded December 18 repeat; repeatability remains open |
| Physical Atlas / TurtleBot3 trials | 0 verified; no hardware efficacy or safety certification |

[Exact-head run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670615) (source `e95dcad151507ba895a094e84f5aee0394fd7b4e`) · [JSON and planner-server logs](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670615/artifacts/16784791163) · [Gazebo commissioning](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670692) · [Native implementation and commissioning](contributions/01_learned_astar/NATIVE_NAV2_COMMISSIONING.md) · [Physical protocol](contributions/01_learned_astar/PHYSICAL_ROBOT_PROTOCOL.md).

The synthetic action test starts only the planner server; no motion controller or physical robot is involved. No runtime advantage is claimed. The previous Atlas 8/8 waypoint result is a separate bounded Gazebo experiment. Full navigation and actual hardware trials remain distinct gates.

[Executed paired benchmark](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49342205127/artifacts/16783918277): 128 paired queries on two distinct grids (the archived static and dynamic TurtleBot3 rasters are identical), 1,536 timed searches; all BFS cost/path checks passed. Median learned-minus-Manhattan latency was +4.5185 µs on TurtleBot3 and +9.1795 µs on G1, with zero median expansion difference on both. No speed advantage is demonstrated.


**Native shadow update:** [Jazzy CI](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49344765007) passed 30 native tests, 10 action checks, three costmap tests and the actual shadow client on a synthetic fixed grid. [Native Gazebo ERGO readiness](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670692/artifacts/16786421757) failed before any goal: the plugin configured, but lifecycle manager failed to transition the controller and planner_server / bt_navigator remained inactive. The [separate Python FollowPath repeat](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49343704651/artifacts/16785677194) also failed (controller progress). These earlier runs did not establish successful motion; the December 18 shared-platform FollowPath pass is documented above. No physical trial is asserted.

## Real ROS 2 Jazzy / Gazebo / RViz2 experiments

**Actual simulator desktop recordings, not generated animations or overhead motion clips.** Each recording is retained with its run, algorithm report and available ROS data. A video alone does not establish successful navigation.

| Experiment | Recorded outcome | Video and evidence |
|---|---|---|
| C03 — Belief-space A* on a live SLAM map | 30 expansions, cost 12.6; 0.552 m odometry displacement, 0.113 m final map error. Nav2 aborted (status 6, error 105); strict gate failed. | [Actual Gazebo + RViz2 MP4, GIF, ROS bag and mission JSON](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49329282324/artifacts/16776837270) |
| Shared TurtleBot3 baseline SLAM | Live map 112 × 102 cells, 0.05 m resolution; all readiness checks passed. Nav2 action succeeded, but displacement 0.264 m was below the required 0.30 m. | [Actual Gazebo + RViz2 MP4, GIF, map and navigation report](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49323193286/artifacts/16772723540) |
| C01 — Atlas ERGO checkpoint / FollowPath | Cost 10, 11 expansions, 0.543135 m displacement, 0.118683 m map error; status 6, error 105, strict gate FAILED. | [Actual MP4, GIF, ROS bag, JSON](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49329282324/artifacts/16786100679) |
| C03 — repeat | PASS: cost 14.08, 35 expansions, displacement 0.446425 m, terminal error 0.099279 m; status 4, error 0. | [Verified recording and bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49343704651/artifacts/16786556195) |
| C04 — outbound and return | PASS 2/2 legs: displacement 0.449423 / 0.468676 m, terminal errors 0.089691 / 0.019024 m; both status 4, error 0. | [Verified recording and bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49343704651/artifacts/16787232764) |
| C07 — December 18 repeat | PASS: status 4, error 0; displacement 0.394265 m, final error 0.099975 m. Classic and safe frontier scoring selected the same target; no comparative advantage established. | [Run artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/50381742996/artifacts/17264839654) |

The shared TurtleBot3 integration platform is distinct from the 26 dedicated SDF robot models. [Live experiment method and scope](scripts/live_nav2/README.md) · [Actual workflow](.github/workflows/live-nav2-contributions.yml) · [Earlier lifecycle failures](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49322112535).

## Robotics architecture

The following is the implemented pilot pipeline, not a claim that all 26 tracks are fully integrated.

```mermaid
flowchart TD
    G[Gazebo Harmonic: physics and sensors] --> R[ROS 2 Jazzy: scan, odom, clock, TF]
    R --> S[SLAM Toolbox: live occupancy map]
    S --> A[Contribution-native planning C01 C03 C04 C07]
    A --> N[Nav2 FollowPath controller]
    N --> G
    S --> V[RViz2: live map and scan]
    A --> V
    R --> B[ROS bag and experiment report]
    V --> D[Actual desktop recording]
```

The native path is submitted to Nav2 FollowPath; the baseline Nav2 bringup supplies the controller infrastructure. No fallback to a baseline path is allowed if the contribution planner fails. See [source](scripts/live_nav2/mission.py), [RViz configuration](scripts/live_nav2/research.rviz) and [recorder](scripts/live_nav2/record.sh).

## Research contributions — C01–C26

Each track has its own English and Greek README with implementation, datasets, experiments, results, limitations and a dedicated robot model. The bounded mission gate and the live SLAM/Nav2 integration gate are separate.

| Track | Research direction | Documentation | Earlier scoped mission | Live SLAM + Nav2 |
|---|---|---|---|---|
| C01 · Atlas | Learned A* | [EN](contributions/01_learned_astar/README.md) · [GR](contributions/01_learned_astar/README_GR.md) | Scoped PASS | [Native planning PASS](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670615); [Gazebo gate open](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670692) |
| C02 · Sigma | Uncertainty calibration | [EN](contributions/02_uncertainty_calibration/README.md) · [GR](contributions/02_uncertainty_calibration/README_GR.md) | Scoped PASS | Not validated |
| C03 · Aegis | Belief and risk planning | [EN](contributions/03_belief_risk_planning/README.md) · [GR](contributions/03_belief_risk_planning/README_GR.md) | Scoped PASS | [Repeat PASS](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49343704651/artifacts/16786556195) |
| C04 · Odysseus | Irreversibility and returnability | [EN](contributions/04_irreversibility_returnability/README.md) · [GR](contributions/04_irreversibility_returnability/README_GR.md) | Scoped PASS | [Repeat PASS 2/2](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49343704651/artifacts/16787232764) |
| C05 · Sentinel | Safe-mode navigation | [EN](contributions/05_safe_mode_navigation/README.md) · [GR](contributions/05_safe_mode_navigation/README_GR.md) | Scoped PASS | Not validated |
| C06 · Relay | Energy and connectivity | [EN](contributions/06_energy_connectivity/README.md) · [GR](contributions/06_energy_connectivity/README_GR.md) | Scoped PASS | Not validated |
| C07 · Scout | Next-best view | [EN](contributions/07_next_best_view/README.md) · [GR](contributions/07_next_best_view/README_GR.md) | Scoped PASS | [New pilot](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49329282324) |
| C08 · Guardian | Security IDS | [EN](contributions/08_security_ids/README.md) · [GR](contributions/08_security_ids/README_GR.md) | Scoped PASS | Not validated |
| C09 · Convoy | Multi-robot navigation | [EN](contributions/09_multi_robot/README.md) · [GR](contributions/09_multi_robot/README_GR.md) | Scoped PASS | Not validated |
| C10 · Agora | Human-aware planning | [EN](contributions/10_human_language_ethics/README.md) · [GR](contributions/10_human_language_ethics/README_GR.md) | Scoped PASS | Not validated |
| C11 · Iris | Vision-language navigation | [EN](contributions/11_vlm_navigation_agent/README.md) · [GR](contributions/11_vlm_navigation_agent/README_GR.md) | Scoped PASS | Not validated |
| C12 · Nimbus | Diffusion occupancy | [EN](contributions/12_diffusion_occupancy/README.md) · [GR](contributions/12_diffusion_occupancy/README_GR.md) | Scoped PASS | Not validated |
| C13 · Orion | Latent world model | [EN](contributions/13_latent_world_model/README.md) · [GR](contributions/13_latent_world_model/README_GR.md) | Scoped PASS | Not validated |
| C14 · Socrates | Causal risk attribution | [EN](contributions/14_causal_risk_attribution/README.md) · [GR](contributions/14_causal_risk_attribution/README_GR.md) | Scoped PASS | Not validated |
| C15 · Pulse | Neuromorphic sensing | [EN](contributions/15_neuromorphic_sensing/README.md) · [GR](contributions/15_neuromorphic_sensing/README_GR.md) | Scoped PASS | Not validated |
| C16 · Federator | Federated learning | [EN](contributions/16_federated_nav_learning/README.md) · [GR](contributions/16_federated_nav_learning/README_GR.md) | Scoped PASS | Not validated |
| C17 · Cartographer | Semantic topological maps | [EN](contributions/17_topological_semantic_maps/README.md) · [GR](contributions/17_topological_semantic_maps/README_GR.md) | Scoped PASS | Not validated |
| C18 · Shield | Formal safety shields | [EN](contributions/18_formal_safety_shields/README.md) · [GR](contributions/18_formal_safety_shields/README_GR.md) | Scoped PASS | Not validated |
| C19 · Hermes | LLM mission planning | [EN](contributions/19_llm_mission_planner/README.md) · [GR](contributions/19_llm_mission_planner/README_GR.md) | Scoped PASS | Not validated |
| C20 · Clarity | Multimodal failure explanation | [EN](contributions/20_multimodal_failure_explainer/README.md) · [GR](contributions/20_multimodal_failure_explainer/README_GR.md) | Scoped PASS | Not validated |
| C21 · Pioneer | PPO navigation | [EN](contributions/21_ppo_navigation_agent/README.md) · [GR](contributions/21_ppo_navigation_agent/README_GR.md) | Evaluation failed | Not validated |
| C22 · Mentor | Curriculum RL | [EN](contributions/22_curriculum_rl/README.md) · [GR](contributions/22_curriculum_rl/README_GR.md) | Evaluation failed | Not validated |
| C23 · Splat | Gaussian splatting | [EN](contributions/23_gaussian_splatting_mapper/README.md) · [GR](contributions/23_gaussian_splatting_mapper/README_GR.md) | Scoped PASS | Not validated |
| C24 · Radiance | NeRF uncertainty | [EN](contributions/24_nerf_uncertainty/README.md) · [GR](contributions/24_nerf_uncertainty/README_GR.md) | Scoped PASS | Not validated |
| C25 · Resilient | Adversarial robustness | [EN](contributions/25_adversarial_attack_simulator/README.md) · [GR](contributions/25_adversarial_attack_simulator/README_GR.md) | Scoped PASS | Not validated |
| C26 · Harmonia | Swarm consensus | [EN](contributions/26_swarm_consensus/README.md) · [GR](contributions/26_swarm_consensus/README_GR.md) | Scoped PASS | Not validated |

[C27 — Recoverability Theory](contributions/27_Recoverability_Theory/README.md) is a theory proposal without a dedicated registered robot experiment. [Hybrid A*](contributions/hybrid_learned_astar/README.md) belongs to the C01 research line.

## Evidence and reproducibility

| Evidence level | Retained result |
|---|---|
| Dedicated robot commissioning | 26/26 passed bounded motion and telemetry checks; [measured JSON](robots/MEASURED_COMMISSIONING_2026-12-14.json) |
| Verified original observer-camera evidence | 130 original PNGs, 27,054 ROS messages across seven archives; [verification report](robots/rendered_verification_49300308130.json) |
| Separate contribution-specific bounded gates | 24 passed; C21 and C22 policy evaluation failed; [research tracker](docs/research_tasks.json) |
| Actual SLAM / Nav2 desktop experiments | See the run-specific results above; full contribution coverage is not yet demonstrated |
| Physical robot deployment | No new physical robot trials or safety certification |

Earlier motion clips are retained in the individual contributions as commissioning evidence, not presented as the main SLAM/Nav2 demonstrations. The original complete scene-camera streams are available separately in [the verified archive](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49326842119/artifacts/16774624397); that job's publication step failed, and the archive does not contain full algorithm-specific desktop sessions.

[Phase 2 results](docs/PHASE2_RESULTS.md) · [Research progress](docs/RESEARCH_PROGRESS_MATRIX.md) · [Fleet and SDF models](robots/README.md) · [RGB-D reconstruction](robots/rgbd/README.md) · [LiDAR map](robots/lidar/map.pcd) · [Reproducibility](docs/REPRODUCIBILITY.md).

## Run the robotics stack

Ubuntu 24.04 with ROS 2 Jazzy, Gazebo Harmonic and Nav2. From the repository root:

```bash
source /opt/ros/jazzy/setup.bash
rosdep install --from-paths ros2_ws/src/dynnav_bringup ros2_ws/src/dynnav_nav2_cpp --ignore-src --rosdistro jazzy -r -y
colcon build --base-paths ros2_ws/src/dynnav_bringup ros2_ws/src/dynnav_nav2_cpp --packages-select dynnav_bringup dynnav_nav2_cpp
source install/setup.bash
ros2 launch dynnav_bringup dynnav_turtlebot3.launch.py slam:=True headless:=False use_rviz:=True planner:=baseline
```

For C01 native simulation, use the same isolated Gazebo launch with `planner:=c01_ergo` or `planner:=c01_manhattan`. Keep simulation separated from physical ROS networks. See the [C01 native commissioning guide](contributions/01_learned_astar/NATIVE_NAV2_COMMISSIONING.md).

For the contribution-specific capture use the [live Nav2 workflow](.github/workflows/live-nav2-contributions.yml), which defines isolated ROS domain, dependencies, screen recording and original algorithm invocation. Do not equate the baseline launch with the native contribution experiment.

## Scientific foundation and detailed documentation

The canonical publication asks whether executed path history contains recoverability information that a state-only model discards. The augmented state is `(position, activated-hazard history)`, with history updated only from executed transitions. Controlled synthetic and geometric results establish the mechanism under stated assumptions; they do not prove universal planner superiority. The exact and approximation methods, counterexamples, ROS 2 contracts, experimental protocol and historical findings remain below.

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

## Falsification, scope, and limitations

DynNav intentionally retains tests that weaken or delimit the preferred method. The falsification suite includes:

- same-state/same-history controls;
- reverse-direction trigger controls;
- sampling and trigger-observation gaps;
- unrealized stochastic events;
- false-conservatism cases;
- hard-constraint equivalence;
- critical-cut joint failures;
- probability miscalibration;
- correlated closures;
- delayed hazard revelation;
- kinodynamic-model mismatch;
- geometric-generalization limits.

These tests distinguish cases where history conditioning is representationally necessary from cases where a simpler state representation, hard constraint, or approximation may be sufficient.

DynNav does **not** currently establish:

- formal safety guarantees or safety certification;
- universal planner superiority;
- calibrated real-world closure probabilities;
- arbitrary-map or broad real-world generalization;
- collision-avoidance or kinodynamic completeness of the grid model;
- physical-robot efficacy or hardware reliability;
- exactness of the critical-cut approximation;
- dominance of the soft objective over hard safe-return constraints.

For the canonical publication, the strongest empirical evidence remains the controlled mechanism studies. The newer robotics and dataset evidence above is reported separately with its own gates and limitations.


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




[Previous README snapshot](https://github.com/panagiotagrosdouli/DynNav/blob/cf2692c9c29716fe2b2269c34a413d9b1e8350a7/README.md).

## Independent real-world gap programme

[Public-source acquisition, independent evaluation and physical-intake protocols](docs/INDEPENDENT_REAL_WORLD_GAP_PROGRAMME.md) cover C00–C27. New experiments are pending and cannot replace physical verification.
