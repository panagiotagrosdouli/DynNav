<h1 align="center">Convoy · C09</h1>
<p align="center"><strong>Multi-Robot Coordination under Uncertainty</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README_GR.md">Ελληνικά</a> · <a href="robot/README.md">Convoy</a> · <a href="RESEARCH_DOSSIER_EN.md">Research dossier</a></p>

<p align="center"><img src="robot/research_video.gif" width="720" alt="Convoy recorded simulation"></p>

*Recorded simulation, not physical validation.* [Provenance](robot/research_video.json)

## Research question

How can independently controlled mobile agents coordinate under uncertain observations?

## Evaluation framework

For robot positions $p_i(t)$, minimum center separation is

$$d_{\min}=\min_{t,i<j}\|p_i(t)-p_j(t)\|_2.$$

Body geometry, synchronization, completion rates, deadlocks and communication assumptions must also be evaluated. These are proposed metrics, not new experimental results.

| Evidence | Interpretation |
|---|---|
| MR.CLAM | Five robots, ten pairs; offline evaluation |
| Gazebo with virtual peer | Six waypoints; terminal error 0.0585 m |
| Independent interacting robots | Coordination validation pending |

[Recorded ranges](../../evidence/c09_mrclam_recorded_ranges_2026-12-10.json) · [Proximity forecast](../../evidence/c09_mrclam_proximity_forecast_2026-12-10.json) · [Mission report](../../robots/nine_run_49313398996.json)

## Robotic platform

| Engineering schematic | Measured simulated motion |
|:---:|:---:|
| ![Convoy](robot/overview.svg) | ![Trajectory](robot/measured_commissioning.svg) |

## Reproducibility and limitations

Physical DynNav validation is not established. [Full research record](RESEARCH_DOSSIER_EN.md) · [Code](code/) · [Experiments](experiments/) · [Tests](tests/) · [Fleet guide](../../robots/README.md).

## Dataset programme — retained audit

- official source: https://asrl.utias.utoronto.ca/datasets/mrclam/
- remaining gate: No deployed multi-robot coordination or collision ground truth.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C09 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16934996570) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Historical audit — 2026-12-10

Coordinate paths and avoid conflicts among robots.

Real multi-robot trajectories and transport evidence not established by this audit; software collision checks are separate.

Acquire synchronized multi-robot poses and messages; evaluate collisions, deadlocks and coordination latency.
