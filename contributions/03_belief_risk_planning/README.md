<h1 align="center">Aegis · C03</h1>
<p align="center"><strong>Belief-Space and Risk-Aware Planning</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README_GR.md">Ελληνικά</a> · <a href="../README.md">DynNav</a> · <a href="robot/README.md">Aegis</a> · <a href="RESEARCH_DOSSIER_EN.md">Research dossier</a></p>

<p align="center"><img src="robot/rendered.gif" width="480" alt="Aegis Gazebo motion commissioning"></p>

*Five Gazebo motion-commissioning frames, not a complete research mission.* [Metadata](robot/rendered.json)

## Research question

How should a robot select a route when occupancy and localization are uncertain?

## Method

Belief-space search combines motion cost with modeled uncertainty and risk. Spatial CVaR and minimax regret are investigated as separate decision extensions. [Mathematical formulation and proof scope](docs/GENERAL_ROBUST_CVAR_2026-12-14.md).

## Experimental results

| Configuration | Reported outcome |
|---|---|
| Aegis, known map | 7/7 waypoints; 0.0762 m error |
| TurtleBot3, 14 Dec | Pass; 0.099279 m error |
| TurtleBot3, 16 Dec | Straight-route pass; 0.088516 m error |
| Earlier wheel-only mission | Fail; 0.283 m error |
| Separate dedicated recording | Fail |

The straight-route repeat does not establish a causal benefit on turning routes. Modeled risk is not a calibrated physical hazard probability.

[Repeat evidence](../../evidence/c03_verified_live_repeat_2026-12-16.json) · [Recorded LiDAR evaluation](../../evidence/c03_two_site_lidar_risk_2026-12-10.json)

## Robotic platform

| Engineering schematic | Simulated trajectory |
|:---:|:---:|
| ![Aegis](robot/overview.svg) | ![Trajectory](robot/native_mission_wheel_imu.svg) |

## Reproducibility and limitations

Physical validation is not established. [Full protocols and retained evidence](RESEARCH_DOSSIER_EN.md) · [Code](code/) · [Experiments](experiments/) · [Results](results/) · [Fleet guide](../../robots/README.md).
