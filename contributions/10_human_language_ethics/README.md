<h1 align="center">Agora · C10</h1>
<p align="center"><strong>Human-Aware and Ethics-Guided Navigation</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README_GR.md">Ελληνικά</a> · <a href="robot/README.md">Agora</a> · <a href="RESEARCH_DOSSIER_EN.md">Research dossier</a></p>

<p align="center"><img src="robot/research_video.gif" width="720" alt="Agora simulation recording"></p>

*Recorded simulation, not physical validation.* [Provenance](robot/research_video.json)

## Research question

How can human context and normative preferences inform mobile robot navigation?

## Evaluation framework

Separate perception, language grounding, policy compliance and human-interaction outcomes. Proposed measures include minimum pedestrian clearance, duration of zone violations and mission completion; none alone establishes ethical acceptability.

| Evidence | Outcome |
|---|---|
| EWAP / NavWareSet | Offline pedestrian trajectory and proximity evaluation |
| Gazebo | Fixed safer preference with live LiDAR feedback |
| Terminal error | 0.04038 m |
| Live language grounding | Not validated |

Independent consented human-interaction evaluation remains necessary. Geometric proximity is not equivalent to social acceptance.

[EWAP](../../evidence/c10_ewap_pedestrian_context_2026-12-10.json) · [NavWareSet](../../evidence/c10_navwareset_proximity_2026-12-10.json) · [Mission report](../../docs/PHASE2_RESULTS.md)

## Robotic platform

| Engineering schematic | Measured simulated motion |
|:---:|:---:|
| ![Agora](robot/overview.svg) | ![Trajectory](robot/measured_commissioning.svg) |

## Reproducibility

[Full research record](RESEARCH_DOSSIER_EN.md) · [Experiments](experiments/) · [Tests](tests/) · [Fleet guide](../../robots/README.md).

## Dataset programme — retained audit

- official source: https://anr-navware.github.io/navwareset/
- remaining gate: Independent consented human-interaction policy and ethical annotations needed.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C10 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16935210852) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Historical audit — 2026-12-10

Validate human instructions and human-aware navigation constraints.

Guard tests do not establish real human-subject validation.

Use licensed or consented human-motion/instruction data, independent annotations and appropriate approval.
