<h1 align="center">Atlas · C01</h1>
<p align="center"><strong>Learning-Augmented Optimal A* Search</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README_GR.md">Ελληνικά</a> · <a href="../../README.md">DynNav</a> · <a href="robot/README.md">Atlas</a> · <a href="RESEARCH_RECORD_EN.md">Research record</a></p>

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C01 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18326949572) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

<!-- replicated-study:start -->
**Replicated simulation test: supported.** The learned heuristic expands fewer nodes than the exact Manhattan heuristic on unseen random maps.

Expanded nodes relative to Manhattan A* (lower is better): 0.914 against 1 for the baseline (Manhattan A*); difference -0.0859 [-0.12, -0.0535], 95% CI, 300 paired units. [Protocol, limits and all results](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

## Overview

C01 investigates whether learned ranking can improve A* search while retaining its classical optimality conditions. ERGO uses Manhattan distance for primary ordering and neural predictions to break ties.

## Method

$$f(n)=g(n)+h_{\mathrm{Manhattan}}(n)$$

The search priority is lexicographic: $(f(n),s_\theta(n))$, where $s_\theta$ is a learned ranking score used only for equal primary keys. Optimality remains conditional on the cost model, admissible heuristic and correct A* implementation.

```mermaid
flowchart LR
 A[Occupancy grid] --> B[Classical A* priority]
 A --> C[Learned score]
 B --> D[Tie-breaking]
 C --> D
 D --> E[Path]
 E --> F[ROS 2 execution]
```

## Robotic platform

| Atlas | Measured trajectory |
|:---:|:---:|
| ![Atlas schematic](robot/overview.svg) | ![Gazebo trajectory](robot/native_mission_wheel_imu.svg) |

[Platform specification](robot/README.md) · [Native Nav2 integration](NATIVE_NAV2_COMMISSIONING.md)

## Experimental results

The known-map Atlas experiment and the shared TurtleBot3 integration are distinct experimental configurations. A later dedicated Atlas live-SLAM/Nav2 short mission reported a terminal map error of 0.084577 m; the CI job was cancelled during bag shutdown, so complete bag evidence and independent world-pose scoring are unavailable. [Dedicated mission evidence](../../scripts/dedicated_robot/README.md#observed-dedicated-closed-loop-missions-with-1080-ray-lidar).

| Evaluation | Outcome |
|---|---|
| Native ROS 2 regression | 30 tests passed |
| ComputePathToPose | 10/10 action checks |
| Atlas known-map mission | 8/8 waypoints; 0.057413 m terminal error |
| Shared TurtleBot3 repeat, 16 Dec 2026 | Failed action; 0.115835 m terminal error |
| Physical C01 trials | 0 |

[Atlas report](../../robots/atlas_run_49312365680.json) · [Native CI](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670615) · [Failed repeat audit](../../docs/audits/C01_CONTROLLER_REPEAT_2026-12-16.md)

General runtime superiority and physical validation are not established.

## Data and reproducibility

[Dataset](dataset/README.md) · [LILocBench](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/) · [Recorded transfer report](../../experiments/recorded_pilots/transfer.json) · [Physical validation protocol](PHYSICAL_ROBOT_PROTOCOL.md)

Detailed commands, literature, comparisons and negative results: [Research record](RESEARCH_RECORD_EN.md).

## Dataset programme

- Official source: <https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/>
- Retained report: experiments/recorded_pilots/transfer.json
- Remaining gate: C01 cross-site training rerun in new dataset-program workflow; two known sites, no external-site confirmation.

## Historical audit — 2026-12-10

Compare neural cost-to-go with Manhattan A* and Dijkstra.

Verified offline: 36 generated-query method rows on the official real LILocBench map; checkpoint loaded; no learned efficiency advantage. Recorded Dingo ROS replay is separate.

Train on independently sourced real maps; evaluate disjoint sites, cost optimality, expansions and latency.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
