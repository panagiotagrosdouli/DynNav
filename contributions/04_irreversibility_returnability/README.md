<h1 align="center">Odysseus · C04</h1>
<p align="center"><strong>Irreversibility and Returnability</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README_GR.md">Ελληνικά</a> · <a href="../README.md">DynNav</a> · <a href="robot/README.md">Odysseus</a> · <a href="RESEARCH_DOSSIER_EN.md">Research dossier</a></p>

<p align="center"><img src="robot/rendered.gif" width="480" alt="Odysseus Gazebo motion commissioning"></p>

*Five Gazebo motion-commissioning frames, not a complete research mission.* [Metadata](robot/rendered.json)

## Research question

How can return feasibility be preserved when environmental connectivity changes?

## Mathematical framework

For graph $G$, current vertex $v$, base $b$ and deleted internal vertices $D$, model-level returnability requires a path from $v$ to $b$ in $G-D$. Minimum-cut analysis examines robustness of this property.

![Conceptual recoverability pipeline](assets/recoverability_pipeline.svg)

## Recorded-map evaluation

| Site | One internal deletion | Up to two deletions |
|---|---:|---:|
| Intel | 90/90 | 90/90 |
| MIT CSAIL | 48/90 | 18/90 |
| Örebro | 90/90 | 42/90 |

Protected endpoints; 270 ordered queries per study. [Single deletion](docs/CROSS_SITE_REPLACEMENT_DISTANCE_2026-12-14.md) · [Multiple deletions](docs/MULTICELL_RETURNABILITY_2026-12-14.md).

## Simulation

The known-map Odysseus mission reported 10 waypoints and 0.0543 m terminal error. A separate static-map TurtleBot3 outbound/return mission reported errors of 0.089691 / 0.019024 m. Earlier Odysseus failure: 0.616 m. These results do not establish physical return under action-triggered topology changes.

[DynNav-R core contribution](../../CORE_CONTRIBUTION.md)

## Robotic platform

| Engineering schematic | Simulated trajectory |
|:---:|:---:|
| ![Odysseus](robot/overview.svg) | ![Trajectory](robot/native_mission_wheel_imu.svg) |

## Reproducibility and limitations

Physical validation is not established. [Full protocols and retained evidence](RESEARCH_DOSSIER_EN.md) · [Code](code/) · [Experiments](experiments/) · [Results](results/) · [Fleet guide](../../robots/README.md).

## Dataset programme — retained audit

- official source: https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/
- retained report: evidence/c04_real_recorded_changes_2026-12-10.json
- remaining gate: No controlled action-triggered closure labels or actual physical return trials.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C04 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16932713677) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; failed (exit 1). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Historical audit — 2026-12-10

Assess reachability to a reference base under changing observed topology.

Verified offline: 934 scans, 76,025 beams; 245 prior-free cells later labeled occupied, 2,563 unknown/ambiguous. Independent pinned-source rerun reproduced the exact archive SHA-256; PR #287 merged. Not action-triggered causality or physical return.

Compare verified recorded changes, independent map truth and controlled physical interventions; measure actual return success.
