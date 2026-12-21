# DynNav — History-Aware Autonomous Navigation

**Research software for safe-return planning under action-triggered stochastic topology changes.**

[Ελληνικά](README_GR.md) · [Project website](https://dyn-nav.vercel.app) · [Research manuscript](paper/dynnav_r/README.md) · [Evidence matrix](CLAIM_EVIDENCE_MATRIX.md) · [Repository guide](docs/REPOSITORY_GUIDE.md)

## Abstract

A robot can reach the same geometric position through different routes, yet have different probabilities of returning to safety because its executed actions activate different future closure hazards. DynNav studies this distinction using an augmented state, probabilistic graph connectivity and risk-aware planning.

The research question is not whether state augmentation or A* is novel, but when action-triggered topology changes make position-only returnability estimates inadequate, and how to plan efficiently under that model.

## Research question and mathematical formulation

Let $x$ denote the robot position, $H$ the activated closure history, $S$ a designated safe set and $G_\\omega$ a future graph realization. The model-based returnability is

$$R(x,H)=\\Pr(x\\leadsto S\\text{ in }G_\\omega\\mid H).$$

A soft-cost planner minimizes the sum of step costs and return fragility penalties:

$$c(z,z')=d+\\lambda(1-R(z')),\\qquad z=(x,H).$$

For positive step cost, nonnegative risk weight, valid probabilities and a four-connected grid, Manhattan distance scaled by step cost is an admissible and consistent heuristic. The exact A* optimality claim applies to heuristic weights in [0,1], not arbitrary weighted A* configurations. This objective is not a physical safety guarantee or a mission-level chance constraint.

## Methods and system architecture

```mermaid
flowchart TD
    A[Executed transition] --> B[Persistent activated hazard history]
    B --> C[Independent or joint closure model]
    C --> D[Graph returnability oracle]
    D --> E[History-aware planner]
    E --> F[ROS 2 / Nav2 execution]
    F --> A
```

| Method | Implementation | Scope |
|---|---|---|
| Hazard model | [commitment_hazard.py](dynnav/commitment_hazard.py) | Directed triggers and shared closure events |
| Exact history-aware A* | [commitment_aware_astar.py](dynnav/planners/commitment_aware_astar.py) | Augmented-state search |
| Critical-cut approximation | [commitment_cut_astar.py](dynnav/planners/commitment_cut_astar.py) | Scalable approximation with known failure boundaries |
| Hard returnability threshold | [commitment_safe_return_astar.py](dynnav/planners/commitment_safe_return_astar.py) | Model-based threshold planning |
| Closure-event quotient | [compressed_commitment_astar.py](dynnav/planners/compressed_commitment_astar.py) | Exact reduction under stated independent shared-event semantics |
| Robust planning | [robust_commitment_astar.py](dynnav/planners/robust_commitment_astar.py) | Dependence-aware uncertainty |
| Belief planning | [belief_commitment_astar.py](dynnav/planners/belief_commitment_astar.py) | Belief-conditioned predictive planning |
| Scenario planning | [scenario_commitment_astar.py](dynnav/planners/scenario_commitment_astar.py) | Scenario-based evaluation |

## Quick start

From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev,researcher,dashboard]"
pytest -q
```

Run the interactive dashboard:

```bash
streamlit run app/dashboard.py
```

## ROS 2 / Nav2

ROS 2 Jazzy is optional. If it is installed:

```bash
source /opt/ros/jazzy/setup.bash
rosdep install --from-paths ros2_ws/src --ignore-src --rosdistro jazzy -r -y
colcon build --base-paths ros2_ws/src
source install/setup.bash
colcon test
```

## Recorded-data experiments and robotics execution

The experimental highlights below are restricted to repository-documented recorded sensor data and actual simulator execution. Recorded-data replay is not a new physical robot trial; Gazebo execution is simulation, not hardware evidence.

| Track | Recorded-data source / evaluation | Open validation boundary |
|---|---|---|
| C02 | MR.CLAM and LILocBench/Dingo pose and odometry calibration | Independent covariance labels and alignment |
| C03 | LILocBench/Dingo recorded LiDAR risk planning | Turning-route execution |
| C04 | LILocBench and IntelX recorded scene changes | Controlled action-triggered closure labels |
| C05 | LILocBench Dingo: 2,400 recorded LiDAR scans | Physical stopping latency |
| C06 | MiR100 recorded RSSI and separate Dingo motion data | Joint energy/radio measurements |
| C07 | LILocBench and IntelX recorded scan novelty | Executed exploration and return |
| C08 | NAVBOT25 labeled flows | Session-disjoint evaluation and live defensive recovery |
| C09 | MR.CLAM recorded inter-robot ranges | Deployed coordination |
| C10 | EWAP recorded pedestrian trajectories | Independent human-interaction policy evaluation |
| C13 | Dingo and MR.CLAM recorded dynamics | Independent long-horizon validation |

Sources and per-track reports: [authentic-data evidence index](docs/AUTHENTIC_CONTRIBUTION_INDEX.md) and [contribution documentation](contributions/README.md).

### Evidence coverage across all research tracks

The following status is a conservative summary of the [dated repository-wide audit](docs/AUTHENTIC_DATA_REPO_AUDIT_2026-12-10.md), [bilingual evidence index](docs/AUTHENTIC_CONTRIBUTION_INDEX.md) and documented later C01–C14 updates. A recorded-data diagnostic does not establish the full research claim.

| Track | Authentic evidence or outstanding requirement |
|---|---|
| C00 | Recorded-data and ROS integration evidence must be distinguished from physical safe-return validation. |
| C01 | Real-map offline diagnostic and recorded Dingo replay; generated queries on a real map are not physical missions. |
| C02 | 2,328 matched pose pairs, 699 held out; nominal 95% coverage was 39.77%, RMSE 0.535 m in the dated audit. |
| C03 | 119 mapped scans, 9,672 beams; reported Brier 0.1130 vs 0.25, no established planner advantage. |
| C04 | 934 recorded scans, 76,025 beams; 245 prior-free cells later labeled occupied; no causal closure proof. |
| C05 | Recorded LiDAR replay; physical braking remains unmeasured. |
| C06 | Recorded RSSI and motion; synchronized electrical energy measurements required. |
| C07 | Recorded scan novelty; executed exploration and return required. |
| C08 | Recorded labeled network flows; independent sessions and live defensive recovery required. |
| C09 | Recorded inter-robot ranges; deployed coordination remains unvalidated. |
| C10 | Recorded pedestrian trajectories; independent human-interaction validation required. |
| C11 | Recorded language annotations; paired licensed images and visual goal truth required. |
| C12 | Recorded geometry/scan diagnostics; independent temporal occupancy targets required. |
| C13 | Recorded dynamics diagnostics; independent long-horizon validation required. |
| C14 | Recorded motion context; hypothetical causal contrasts are excluded as empirical results. |
| C15 | Recorded-data diagnostic reported in dated audit; native event-sensor validation gate remains. |
| C16 | Recorded-data diagnostic reported; independent physical clients required. |
| C17 | Recorded geometry diagnostic reported; calibrated semantic mapping validation required. |
| C18 | Claim-specific measured dynamics and actuator validation not established by dated audit. |
| C19 | Claim-specific operator-grounded LLM evaluation not established by dated audit. |
| C20 | Independently labeled recorded failure evaluation not established by dated audit. |
| C21 | Real observation/action/reward trajectories required by dated audit. |
| C22 | Real trajectories and difficulty labels required by dated audit. |
| C23 | Real calibrated multiview training validation not established by dated audit. |
| C24 | Real calibrated multiview uncertainty validation not established by dated audit. |
| C25 | Authorized recorded security evaluation and recovery evidence required by dated audit. |
| C26 | Physical distributed-agent and communication validation not established by dated audit. |
| C27 | Theory proposal; no independent empirical contribution claimed. |

Negative findings and missing validation are retained. The dated audit is not a claim that later evidence does not exist; consult each linked module for subsequent updates.

### Executed simulation evidence (not physical hardware)

The repository documents native ROS 2/Nav2 and Gazebo runs, including both successful and failed missions. The C01 controller repeat failed its action-success gate; the C03 repeat succeeded on a straight route only. See the [C01 report](contributions/01_learned_astar/README.md) and [C03 report](contributions/03_belief_risk_planning/README.md).

Synthetic benchmark results are intentionally excluded from this README's experimental highlights. Selected generated datasets and legacy evaluation artifacts have been withdrawn from the active tree (PRs #694 and #695). Remaining synthetic controls are software checks, not empirical evidence. No new experiments were run for this documentation update.

## Scientific boundaries

- History augmentation, graph reliability, Bayesian estimation and robust optimization are established methods; global novelty is not established by this repository alone.
- Critical-cut approximations can be optimistic for joint parallel cuts.
- Exact enumeration and augmented-state search can scale exponentially.
- The belief planner is not a general optimal POMDP solver.
- Finite-sample certificates depend on their sampling and model assumptions.
- Simulator and synthetic evidence do not establish physical-robot safety or field calibration.

## Open research and validation tasks

The following items are open engineering and validation tasks, not completed fixes:

- [ ] Clarify exact versus weighted A* configuration guarantees.
- [ ] Align empty safe-set contracts across exact and compressed planners.
- [ ] Validate the implemented compressed-planner cache with regression tests and report preprocessing and end-to-end latency.
- [ ] Index directed triggers and verify semantic equivalence with regression tests.
- [ ] Cross-check small instances against independent exhaustive or Dijkstra references.
- [ ] Strengthen comparisons against full-state and safe-return policy baselines.
- [ ] Complete literature, bibliography, provenance and held-out validation checks.
- [ ] Evaluate localization uncertainty and physical-robot transfer.

## Software implementation

- History-conditioned safe-return planning over `(position, activated-hazard history)`.
- Exact and scalable critical-cut planning methods with explicit failure boundaries.
- Risk, recoverability and safe-return metrics with classical baselines.
- Python research code and reproducible experiment scripts.
- Native ROS 2 Jazzy/Nav2 planner integration in C++.
- Gazebo Harmonic/TurtleBot3 simulation missions with recorded trajectories and reports.
- Automated tests, evidence manifests, a Streamlit research dashboard and a project website.

## Research programme (C00–C27)

C00 is the core platform; C01–C26 are registered tracks of mixed maturity, and C27 is a theory proposal outside the executable registry. The two C07 directories represent one track. See the [registry](configs/contributions/registry.yaml), [maturity matrix](docs/CONTRIBUTION_MATURITY_MATRIX.md) and [authentic-data index](docs/AUTHENTIC_CONTRIBUTION_INDEX.md).

| ID | Research module |
|---|---|
| C01 | [learned astar](contributions/01_learned_astar/) |
| C02 | [uncertainty calibration](contributions/02_uncertainty_calibration/) |
| C03 | [belief risk planning](contributions/03_belief_risk_planning/) |
| C04 | [irreversibility returnability](contributions/04_irreversibility_returnability/) |
| C05 | [safe mode navigation](contributions/05_safe_mode_navigation/) |
| C06 | [energy connectivity](contributions/06_energy_connectivity/) |
| C07 | [nbv exploration](contributions/07_nbv_exploration/) · [next best view](contributions/07_next_best_view/) |
| C08 | [security ids](contributions/08_security_ids/) |
| C09 | [multi robot](contributions/09_multi_robot/) |
| C10 | [human language ethics](contributions/10_human_language_ethics/) |
| C11 | [vlm navigation agent](contributions/11_vlm_navigation_agent/) |
| C12 | [diffusion occupancy](contributions/12_diffusion_occupancy/) |
| C13 | [latent world model](contributions/13_latent_world_model/) |
| C14 | [causal risk attribution](contributions/14_causal_risk_attribution/) |
| C15 | [neuromorphic sensing](contributions/15_neuromorphic_sensing/) |
| C16 | [federated nav learning](contributions/16_federated_nav_learning/) |
| C17 | [topological semantic maps](contributions/17_topological_semantic_maps/) |
| C18 | [formal safety shields](contributions/18_formal_safety_shields/) |
| C19 | [llm mission planner](contributions/19_llm_mission_planner/) |
| C20 | [multimodal failure explainer](contributions/20_multimodal_failure_explainer/) |
| C21 | [ppo navigation agent](contributions/21_ppo_navigation_agent/) |
| C22 | [curriculum rl](contributions/22_curriculum_rl/) |
| C23 | [gaussian splatting mapper](contributions/23_gaussian_splatting_mapper/) |
| C24 | [nerf uncertainty](contributions/24_nerf_uncertainty/) |
| C25 | [adversarial attack simulator](contributions/25_adversarial_attack_simulator/) |
| C26 | [swarm consensus](contributions/26_swarm_consensus/) |
| C27 | [Recoverability Theory](contributions/27_Recoverability_Theory/) |

<details>
<summary>Complete repository directory index</summary>


The following index covers every top-level directory at the inspected revision. Directory presence is not evidence of scientific validation. See the [repository guide](docs/REPOSITORY_GUIDE.md) for canonical and historical boundaries.

[.github](.github/) · [.streamlit](.streamlit/) · [.v4](.v4/) · [_misc](_misc/) · [analysis](analysis/) · [app](app/)

[apps](apps/) · [assets](assets/) · [benchmarks](benchmarks/) · [code_scripts](code_scripts/) · [configs](configs/) · [contributions](contributions/)

[core](core/) · [cpp_extension](cpp_extension/) · [cybersecurity_ros2](cybersecurity_ros2/) · [data](data/) · [datasets](datasets/)

[debug](debug/) · [docs](docs/) · [dynnav](dynnav/) · [evidence](evidence/) · [experiments](experiments/) · [figures](figures/)

[generators](generators/) · [ig_explorer](ig_explorer/) · [launch](launch/) · [logs_ablation](logs_ablation/) · [logs_benchmark](logs_benchmark/) · [logs_calibration](logs_calibration/)

[logs_calibration_ensemble](logs_calibration_ensemble/) · [logs_ood](logs_ood/) · [modules](modules/) · [nav_research](nav_research/) · [neural_uncertainty](neural_uncertainty/)

[orchestrator](orchestrator/) · [paper](paper/) · [pdfs](pdfs/) · [photogrammetry_module](photogrammetry_module/) · [research_experiments](research_experiments/) · [research_results](research_results/)

[resource](resource/) · [results](results/) · [robots](robots/) · [ros2](ros2/) · [ros2_ws](ros2_ws/) · [scripts](scripts/)

[src](src/) · [test](test/) · [tests](tests/) · [tools](tools/) · [utils](utils/) · [vercel_app](vercel_app/)

[website](website/)

### Whole-tree static audit (Python 3.11+ and PyYAML)

```bash
python scripts/audit_all_folders.py
```

This is a documented static-audit command, not a newly executed validation result. Synthetic controls, recorded-data replay, simulation and physical deployment are distinct evidence levels.

</details>

## Robot simulation gallery

These are real Gazebo/RViz2 simulation recordings from the repository. They are simulation evidence, not physical-robot videos or safety certification. Click a preview to open the corresponding recorded run.

### C01 — Atlas: learned A* / Nav2

[![C01 Atlas Gazebo simulation](contributions/01_learned_astar/robot/research_video.gif)](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16932339002)

[C01 details and provenance](contributions/01_learned_astar/README.md) · [video metadata](contributions/01_learned_astar/robot/research_video.json)

### C03 — Aegis: belief and risk planning

[![C03 Aegis Gazebo simulation](contributions/03_belief_risk_planning/robot/research_video.gif)](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16933522956)

[C03 details and provenance](contributions/03_belief_risk_planning/README.md) · [video metadata](contributions/03_belief_risk_planning/robot/research_video.json)

### C04 — Odysseus: returnability and irreversibility

[![C04 Odysseus Gazebo simulation](contributions/04_irreversibility_returnability/robot/research_video.gif)](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16932713677)

[C04 details and provenance](contributions/04_irreversibility_returnability/README.md) · [video metadata](contributions/04_irreversibility_returnability/robot/research_video.json)

### C07 — Scout: next-best-view exploration

[![C07 Scout Gazebo simulation](contributions/07_next_best_view/robot/research_video.gif)](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16933978007)

[C07 details and provenance](contributions/07_next_best_view/README.md) · [video metadata](contributions/07_next_best_view/robot/research_video.json)

## Project map

| Goal | Start here |
|---|---|
| Understand the research question | [`CORE_CONTRIBUTION.md`](CORE_CONTRIBUTION.md) |
| Find the code and experiments | [`docs/START_HERE.md`](docs/START_HERE.md) |
| Read the implementation map | [`docs/REPOSITORY_GUIDE.md`](docs/REPOSITORY_GUIDE.md) |
| Explore the contributions | [`contributions/README.md`](contributions/README.md) |
| Run tests | [`tests/README.md`](tests/README.md) |
| Read the paper | [`paper/dynnav_r/README.md`](paper/dynnav_r/README.md) |
| Open the website | [dyn-nav.vercel.app](https://dyn-nav.vercel.app) |

## Evidence boundary

The repository distinguishes unit tests, synthetic experiments, recorded data, simulator runs and physical-robot trials. Current videos are Gazebo/RViz2 simulation recordings. No physical-robot efficacy, general safety guarantee or universal planner superiority is claimed.

## License

Apache License 2.0. See [`LICENSE`](LICENSE).
