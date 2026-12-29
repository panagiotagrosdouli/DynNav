<h1 align="center">Sentinel · C05</h1>
<p align="center"><strong>Runtime Supervision and Safe-Mode Navigation</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README_GR.md">Ελληνικά</a> · <a href="robot/README.md">Sentinel</a> · <a href="RESEARCH_DOSSIER_EN.md">Research dossier</a></p>

<p align="center"><img src="robot/research_video.gif" width="720" alt="Sentinel recorded simulation"></p>

*Recorded simulation, not physical validation.* [Provenance](robot/research_video.json)

## Research question

How should a navigation supervisor restrict motion when observations indicate degraded operation?

## Supervisory architecture

```mermaid
flowchart LR
 A[LiDAR and timestamps] --> B[Runtime supervisor]
 B --> C[State selection]
 C --> D[Velocity command]
 D --> E[Independent motion evaluation]
```

Conceptual evaluation architecture, not a certified safety system.

## Experimental evidence

| Evaluation | Outcome |
|---|---|
| Dingo recorded LiDAR | 2,400 scans |
| Timestamp watchdog | 1,316 scans; 20 variants |
| Gazebo static-wall approach | 167 scans; minimum conservative clearance 0.3172 m |
| Final commanded velocity | 0 m/s |
| Physical braking | Not validated |

Measured simulated stopped speed was below 0.04 m/s. A STOP command is not evidence of physical stopping.

[Recorded LiDAR](../../evidence/c05_recorded_lidar_verified_2026-12-10.json) · [Watchdog study](RECORDED_TIME_GAP_EVIDENCE_2026-12-11.md) · [Mission report](robot/lidar_safety_mission.json)

## Robotic platform

| Engineering schematic | Measured mission |
|:---:|:---:|
| ![Sentinel](robot/overview.svg) | ![Mission](robot/lidar_safety_mission.svg) |

## Limitations

Physical stop latency, braking distance and dynamic-environment generalization remain open.

## Reproducibility

[Full protocols and evidence](RESEARCH_DOSSIER_EN.md) · [Code](code/) · [Experiments](experiments/) · [Results](results/) · [Fleet guide](../../robots/README.md).

## Dataset programme — retained audit

- official source: https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/
- remaining gate: Physical stop latency and interventions absent.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C05 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16933802930) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Historical audit — 2026-12-10

Reject unsafe/stale observations and supervise stop decisions.

Recorded Dingo LiDAR workflow exists; earlier verified 20 tests / 480 scans (PR #280). Offline decisions are not measured braking.

Measure actual supervisor command/odometry stop latency with calibrated sensors and commissioned hardware.
