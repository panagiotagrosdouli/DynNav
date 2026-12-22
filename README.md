<h1 align="center">DynNav</h1>
<p align="center"><strong>History-Aware Autonomous Robotic Navigation</strong></p>
<p align="center">Panagiota Grosdouli</p>
<p align="center">
<a href="https://dyn-nav.vercel.app">Project Page</a> ·
<a href="paper/dynnav_r/README.md">Manuscript</a> ·
<a href="contributions/README.md">Research</a> ·
<a href="docs/REPOSITORY_GUIDE.md">Documentation</a> ·
<a href="README_GR.md">Ελληνικά</a>
</p>
<p align="center">
<a href="https://github.com/panagiotagrosdouli/DynNav/actions/workflows/ci.yml"><img src="https://github.com/panagiotagrosdouli/DynNav/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
<img src="https://img.shields.io/badge/ROS_2-Jazzy-22314E" alt="ROS 2 Jazzy">
<img src="https://img.shields.io/badge/License-Apache--2.0-blue" alt="Apache 2.0">
</p>

## Research at a glance

**Can a robot reach its goal without losing the ability to return?**

DynNav-R studies navigation when executed actions change the future connectivity of the environment. The broader DynNav programme connects this problem with robotic planning, perception and control.

| Synthetic benchmark | Recorded result |
|---|---:|
| Scenario configurations | 96 |
| Trials per planner | 24,000 |
| Position-only baseline failures | 17,862 |
| History-aware planner failures | 15,985 |
| Relative reduction in failures | 10.51% |

The [manuscript and benchmark record](paper/dynnav_r/README.md) describe the restricted position-only comparison and its assumptions. These are reported synthetic results, not independent reruns or hardware measurements.

## Robots in Gazebo

| Atlas · C01 | Odysseus · C04 | Sentinel · C05 |
|:---:|:---:|:---:|
| ![Atlas Gazebo](contributions/01_learned_astar/robot/rendered.gif) | ![Odysseus Gazebo](contributions/04_irreversibility_returnability/robot/rendered.gif) | ![Sentinel Gazebo](contributions/05_safe_mode_navigation/robot/rendered.gif) |
| [Planning](contributions/01_learned_astar/) | [Returnability](contributions/04_irreversibility_returnability/) | [Supervision](contributions/05_safe_mode_navigation/) |

*Recorded Gazebo motion-commissioning frames, not physical trials or complete algorithm-specific missions.*

## Scientific motivation

Autonomous navigation becomes a different planning problem when a robot's actions alter the future availability of its return routes. Two trajectories reaching the same position may leave different probabilities of reaching a designated safe region. DynNav investigates this history dependence through stochastic graph connectivity, augmented-state search and returnability-aware decision making.

The focused DynNav-R research track is supported by a broader robotics programme covering perception, learning, control and multi-agent systems.

## 1. Research problem

Let the robot state be $z=(x,H)$, where $x$ is position and $H$ records activated closure hazards. For safe set $S$ and future graph realization $G_\omega$, define

$$R(x,H)=\Pr(x\leadsto S\text{ in }G_\omega\mid H).$$

The planner evaluates transitions using

$$c(z,z')=d+\lambda(1-R(z')).$$

The scientific question is when position-only planning loses decision-relevant information and how to recover it efficiently. State augmentation and A* themselves are not novelty claims. Model-based returnability is not a physical safety guarantee.

## 2. System architecture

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
| Exact search | [History-aware A*](dynnav/planners/commitment_aware_astar.py) |
| Approximation | [Critical-cut planner](dynnav/planners/commitment_cut_astar.py) |
| State reduction | [Closure-event quotient](dynnav/planners/compressed_commitment_astar.py) |
| Robustness | [Robust planner](dynnav/planners/robust_commitment_astar.py) |
| Execution | [ROS 2 workspace](ros2_ws/) |

Exact A* claims require the stated cost and heuristic assumptions; arbitrary weighted A* is not covered. See the [formal research scope](CORE_CONTRIBUTION.md).

## 3. Robotics research programme

Explore the [26 registered contributions and C27 theory proposal](contributions/README.md) and the [simulated robot fleet](robots/README.md). These tracks have different evidence levels.

## 4. Experimental evidence

| Experiment | Recorded outcome |
|---|---|
| [Odysseus · C04](contributions/04_irreversibility_returnability/) | 10 waypoints, terminal error 0.0543 m |
| [Sentinel · C05](contributions/05_safe_mode_navigation/) | 167 scans, minimum conservative clearance 0.3172 m |

| Odysseus | Sentinel |
|:---:|:---:|
| ![Odysseus measured trajectory](contributions/04_irreversibility_returnability/robot/native_mission_wheel_imu.svg) | ![Sentinel LiDAR mission](contributions/05_safe_mode_navigation/robot/lidar_safety_mission.svg) |

Measurements from scoped simulation scenarios.


| Evidence class | What it establishes |
|---|---|
| Mathematical analysis | Properties under explicit model assumptions |
| Synthetic experiments | Algorithmic behaviour in controlled instances |
| Recorded sensor replay | Offline performance on specified recordings |
| Gazebo / ROS 2 | Scoped simulated execution |
| Physical deployment | Requires separate hardware trials |

The [claim–evidence matrix](CLAIM_EVIDENCE_MATRIX.md) is the starting point for scientific review. Detailed measurements, negative outcomes and historical experiment links are retained in the [research record](RESEARCH_RECORD_EN.md). No blanket physical validation is claimed.

## 5. Reproduce

From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev,researcher,dashboard]"
pytest -q
streamlit run app/dashboard.py
```

For ROS 2 Jazzy, see the [research record](RESEARCH_RECORD_EN.md#ros-2--nav2) and [repository guide](docs/REPOSITORY_GUIDE.md).

## 6. Repository guide

| Directory | Purpose |
|---|---|
| [dynnav/](dynnav/) | Canonical navigation engine |
| [contributions/](contributions/) | Research modules |
| [robots/](robots/) | Robot models and execution evidence |
| [paper/](paper/) | Manuscript and scientific reporting |
| [evidence/](evidence/) | Retained experiment records |
| [docs/](docs/) | Technical documentation |
| [tests/](tests/) | Software verification |

## License

Apache-2.0. See [LICENSE](LICENSE).

## Citation

For citation details, consult the [DynNav-R manuscript](paper/dynnav_r/README.md). Full research record: [evidence](RESEARCH_RECORD_EN.md).
