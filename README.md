<h1 align="center">DynNav</h1>
<p align="center"><strong>History-Aware Autonomous Robotic Navigation</strong></p>
<p align="center">Panagiota Grosdouli · Democritus University of Thrace</p>

<p align="center">
  <a href="https://dyn-nav.vercel.app">Project Page</a> ·
  <a href="paper/hazard_interaction/README.md">Manuscript</a> ·
  <a href="contributions/README.md">27 Research Tracks</a> ·
  <a href="robots/README.md">Robot Fleet</a> ·
  <a href="docs/REPOSITORY_GUIDE.md">Documentation</a> ·
  <a href="README_GR.md">Ελληνικά</a>
</p>

<p align="center">
  <a href="https://github.com/panagiotagrosdouli/DynNav/actions/workflows/ci.yml">
    <img src="https://github.com/panagiotagrosdouli/DynNav/actions/workflows/ci.yml/badge.svg" alt="CI">
  </a>
  <img src="https://img.shields.io/badge/ROS_2-Jazzy-22314E" alt="ROS 2 Jazzy">
  <img src="https://img.shields.io/badge/Python-3.10_%7C_3.11_%7C_3.12-3776AB" alt="Python">
  <img src="https://img.shields.io/badge/License-Apache--2.0-blue" alt="Apache 2.0">
  <img src="https://img.shields.io/badge/status-active_research-brightgreen" alt="Active research">
</p>

---

## Start here

| I want to… | Start with |
|---|---|
| Run the Python research suite | [Reproduction commands](docs/REPOSITORY_GUIDE.md) |
| Explore the interactive lab | [Streamlit dashboard](app/README.md) |
| Understand the central contribution | [CORE_CONTRIBUTION.md](CORE_CONTRIBUTION.md) |
| Audit reported evidence | [Claim–evidence matrix](CLAIM_EVIDENCE_MATRIX.md) |
| See what does not hold or was not tested | [Known limitations](docs/KNOWN_LIMITATIONS.md) |
| Use the Nav2 planner for doors that shut | [Doors guide](docs/DOORS.md) |
| Run ROS 2 / Nav2 experiments | [ROS 2 documentation](docs/RESEARCH_RECORD_EN.md#ros-2--nav2) |
| Browse every README | [README index](docs/README_INDEX.md) |

## The core question

**Can a robot reach its goal without losing the ability to return?**

Two trajectories may arrive at the same position yet leave entirely different probabilities of reaching a safe region. DynNav investigates this *history dependence*: when executed actions alter the future connectivity of the environment, position alone no longer tells the chance of return. The [current study](paper/hazard_interaction/README.md) asks when the planner must therefore remember its history. Its answer: rarely.

---

## Research at a glance

| Question (simulation, protocol fixed in advance) | Result |
|---|---|
| Is a planner without history ever exactly optimal? | Yes: whenever no group of individually harmless closures can cut the way back together (proved) |
| Does pricing the trigger steps beat the shortest path? | Yes: +0.041 return probability in 800 buildings |
| Does remembering them add more? | +0.011: real, but below the 0.02 fixed as useful |
| On five published maps? | No difference in 1,000 tasks |
| Does the model predict the physical outcome in Gazebo? | Yes: 300 of 300 episodes (96 different drives) |

[Paper](paper/hazard_interaction/README.md) · [experiments and limits](research_experiments/interaction/README.md). This corrects our [earlier manuscript](paper/dynnav_r/README.md), which read a 10.5% drop in failures on 96 scenarios as evidence for carrying history. A planner without history is optimal on all 96. The catalogue below contains 27 registered tracks: 26 computational modules and the theory-only C27 proposal. These are reported synthetic results, not independent reruns or hardware measurements.

---

## Research map

![DynNav research landscape](assets/readme/dynnav_living_map.svg)

---

## Robot fleet

26 Gazebo simulation platforms; C27 is theory-only and has no robot platform.

| Atlas · C01 | Odysseus · C04 | Sentinel · C05 |
|:---:|:---:|:---:|
| ![Atlas](contributions/01_learned_astar/robot/rendered.gif) | ![Odysseus](contributions/04_irreversibility_returnability/robot/rendered.gif) | ![Sentinel](contributions/05_safe_mode_navigation/robot/rendered.gif) |
| [Learned A\*](contributions/01_learned_astar/) | [Returnability](contributions/04_irreversibility_returnability/) | [Safe-mode](contributions/05_safe_mode_navigation/) |

| Scout · C07 | Guardian · C08 | Convoy · C09 |
|:---:|:---:|:---:|
| ![Scout](contributions/07_next_best_view/robot/rendered.gif) | ![Guardian](contributions/08_security_ids/robot/rendered.gif) | ![Convoy](contributions/09_multi_robot/robot/rendered.gif) |
| [Next-best-view](contributions/07_next_best_view/) | [Intrusion detection](contributions/08_security_ids/) | [Multi-robot](contributions/09_multi_robot/) |

| Pioneer · C21 | Mentor · C22 | Harmonia · C26 |
|:---:|:---:|:---:|
| ![Pioneer](contributions/21_ppo_navigation_agent/robot/rendered.gif) | ![Mentor](contributions/22_curriculum_rl/robot/rendered.gif) | ![Harmonia](contributions/26_swarm_consensus/robot/rendered.gif) |
| [PPO navigation](contributions/21_ppo_navigation_agent/) | [Curriculum RL](contributions/22_curriculum_rl/) | [Swarm consensus](contributions/26_swarm_consensus/) |

*Recorded Gazebo motion-commissioning frames, not physical trials or complete algorithm-specific missions. Full fleet: [robots/](robots/)*

---

## Scientific motivation

Autonomous navigation becomes a different planning problem when a robot's actions alter the future availability of its return routes.

Let the robot state be $z=(x,H)$, where $x$ is position and $H$ records activated closure hazards. For safe set $S$ and future graph realization $G_\omega$, define

$$R(x,H)=\Pr(x\leadsto S\text{ in }G_\omega\mid H).$$

The planner evaluates transitions using

$$c(z,z')=d+\lambda(1-R(z')).$$

The scientific question is **when position-only planning loses decision-relevant information** and how to recover it efficiently. State augmentation and A\* themselves are not novelty claims. Model-based returnability is not a physical safety guarantee.

---

## System architecture

```mermaid
flowchart LR
    A[Executed action] --> B[Hazard history]
    B --> C[Stochastic graph]
    C --> D[Returnability oracle]
    D --> E[Augmented-state planner]
    E --> F[ROS 2 / Nav2 execution]
    F --> A
```

| Research layer | Implementation |
|---|---|
| Hazard semantics | [Commitment hazard model](dynnav/commitment_hazard.py) |
| Exact search | [History-aware A\*](dynnav/planners/commitment_aware_astar.py) |
| Memoryless planner, certificate, exact history search | [Hazard interaction](dynnav/hazard_interaction.py) |
| Approximation | [Critical-cut planner](dynnav/planners/commitment_cut_astar.py) |
| State reduction | [Closure-event quotient](dynnav/planners/compressed_commitment_astar.py) |
| Robustness | [Robust planner](dynnav/planners/robust_commitment_astar.py) |
| Execution | [ROS 2 workspace](ros2_ws/) |

Exact A\* claims require the stated cost and heuristic assumptions; arbitrary weighted A\* is not covered. See the [formal research scope](CORE_CONTRIBUTION.md).

---

## Research programme · 27 registered tracks

### Search, uncertainty and mission safety

| ID | Robot | Method |
|---|---|---|
| C01 | Atlas | [Learned A\*](contributions/01_learned_astar/README.md) |
| C02 | Sigma | [Uncertainty calibration](contributions/02_uncertainty_calibration/README.md) |
| C03 | Aegis | [Belief-space risk planning](contributions/03_belief_risk_planning/README.md) |
| C04 | Odysseus | [Irreversibility and returnability](contributions/04_irreversibility_returnability/README.md) |
| C05 | Sentinel | [Safe-mode navigation](contributions/05_safe_mode_navigation/README.md) |
| C06 | Relay | [Energy and connectivity](contributions/06_energy_connectivity/README.md) |
| C07 | Scout | [Next-best-view exploration](contributions/07_next_best_view/README.md) |

### Secure, cooperative and human-aware autonomy

| ID | Robot | Method |
|---|---|---|
| C08 | Guardian | [Intrusion detection](contributions/08_security_ids/README.md) |
| C09 | Convoy | [Multi-robot coordination](contributions/09_multi_robot/README.md) |
| C10 | Agora | [Human-aware navigation](contributions/10_human_language_ethics/README.md) |
| C11 | Iris | [Vision-language navigation](contributions/11_vlm_navigation_agent/README.md) |

### Learning, perception and representation

| ID | Robot | Method |
|---|---|---|
| C12 | Nimbus | [Diffusion occupancy](contributions/12_diffusion_occupancy/README.md) |
| C13 | Orion | [Latent world models](contributions/13_latent_world_model/README.md) |
| C14 | Socrates | [Causal risk attribution](contributions/14_causal_risk_attribution/README.md) |
| C15 | Pulse | [Neuromorphic sensing](contributions/15_neuromorphic_sensing/README.md) |
| C16 | Federator | [Federated learning](contributions/16_federated_nav_learning/README.md) |
| C17 | Cartographer | [Topological semantic maps](contributions/17_topological_semantic_maps/README.md) |

### Safety, reasoning and reinforcement learning

| ID | Robot | Method |
|---|---|---|
| C18 | Shield | [Formal safety shields](contributions/18_formal_safety_shields/README.md) |
| C19 | Hermes | [LLM mission planning](contributions/19_llm_mission_planner/README.md) |
| C20 | Clarity | [Multimodal failure explanation](contributions/20_multimodal_failure_explainer/README.md) |
| C21 | Pioneer | [PPO navigation agent](contributions/21_ppo_navigation_agent/README.md) |
| C22 | Mentor | [Curriculum reinforcement learning](contributions/22_curriculum_rl/README.md) |

### 3D representation and collective robustness

| ID | Robot | Method |
|---|---|---|
| C23 | Splat | [Gaussian splatting mapper](contributions/23_gaussian_splatting_mapper/README.md) |
| C24 | Radiance | [NeRF uncertainty](contributions/24_nerf_uncertainty/README.md) |
| C25 | Resilient | [Adversarial robustness](contributions/25_adversarial_attack_simulator/README.md) |
| C26 | Harmonia | [Swarm consensus](contributions/26_swarm_consensus/README.md) |
| C27 | — | [Recoverability theory](contributions/27_Recoverability_Theory/README.md) |

---

## Experimental evidence

| Experiment | Recorded outcome |
|---|---|
| [Odysseus · C04](contributions/04_irreversibility_returnability/) | 10 waypoints, terminal error 0.0543 m |
| [Sentinel · C05](contributions/05_safe_mode_navigation/) | 167 scans, minimum conservative clearance 0.3172 m |

| Odysseus | Sentinel |
|:---:|:---:|
| ![Odysseus measured trajectory](contributions/04_irreversibility_returnability/robot/native_mission_wheel_imu.svg) | ![Sentinel LiDAR mission](contributions/05_safe_mode_navigation/robot/lidar_safety_mission.svg) |

| Evidence class | What it establishes |
|---|---|
| Mathematical analysis | Properties under explicit model assumptions |
| Synthetic experiments | Algorithmic behaviour in controlled instances |
| Recorded sensor replay | Offline performance on specified recordings |
| Gazebo / ROS 2 | Scoped simulated execution |
| Physical deployment | Requires separate hardware trials |

The [replicated study of C01–C26](research_experiments/replicated/README.md) tests one registered hypothesis per contribution over 5,922 paired simulated trials: 23 are supported and three are not shown (C04, C22, C24). A [follow-up](research_experiments/followup/README.md) tested a new idea for each of the three on unused seeds: supported for C22 and C24, and for C04 supported but too small to matter. A [second follow-up](research_experiments/followup/README.md#c11-room-check) for C11 cut accepted wrong rooms from 68% to 2%, but it also rejected more good ones, and the overall gain is too small to matter.

Each robot has one [recorded Gazebo mission](contributions/README.md). Each was then [repeated ten times](results/mission_repeats/RESULTS.md) on fresh machines, and all 270 missions finished. Every mission has one fixed scene.

In many of these missions the robot only watches. So 19 robots also [drive with their own algorithm](results/closed_loop/RESULTS.md) in 20 Gazebo scenes each, against a plain alternative. The scenes contain the problem that the algorithm is meant for. Twelve beat the plain alternative. Against [a simple method that looks at the problem](results/closed_loop_strong/README.md), only C19 still finishes more often.

The [claim–evidence matrix](CLAIM_EVIDENCE_MATRIX.md) is the starting point for scientific review.

---

## Reproduce

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev,researcher,dashboard]"
pytest -q
streamlit run app/dashboard.py
```

[Choose a planner](docs/PLANNERS.md) · [ROS 2 and Gazebo](docs/ROS2_GUIDE.md) · [Contribution catalogue](docs/CONTRIBUTION_CATALOGUE.md) · [If something does not start](docs/TROUBLESHOOTING.md)

For the robots in Gazebo, see [scripts/dedicated_robot](scripts/dedicated_robot/README.md).

---

## Repository guide

| Directory | Purpose |
|---|---|
| [dynnav/](dynnav/) | Canonical navigation engine |
| [contributions/](contributions/) | 27 registered tracks (26 computational modules + C27 theory) |
| [robots/](robots/) | Robot models and execution evidence |
| [paper/](paper/) | Manuscript and scientific reporting |
| [evidence/](evidence/) | Retained experiment records |
| [assets/](assets/) | SVG overviews and visual resources |
| [research_experiments/](research_experiments/) | Replicated and follow-up studies |
| [results/](results/) | Retained study results |
| [ros2_ws/](ros2_ws/), [scripts/dedicated_robot/](scripts/dedicated_robot/) | Nav2 plugin, simulation launch and missions |
| [docs/](docs/) | Technical documentation ([how it is organised](docs/README.md)) |
| [tests/](tests/) | Software verification |

---

## Citation

```bibtex
@software{grosdouli2026dynnav,
  author    = {Grosdouli, Panagiota},
  title     = {DynNav: History-Conditioned Safe-Return Planning under Action-Triggered Topology Hazards},
  year      = {2026},
  version   = {0.2.0},
  url       = {https://github.com/panagiotagrosdouli/DynNav},
  license   = {Apache-2.0}
}
```

For full citation details, consult the [manuscripts](paper/README.md).

---

## License

Apache-2.0 · See [LICENSE](LICENSE).

> Research and educational use only. No blanket physical validation is claimed.
