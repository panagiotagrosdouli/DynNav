<h1 align="center">Iris · C11</h1>
<p align="center"><strong>Vision-Language Navigation and Goal Validation</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README_GR.md">Ελληνικά</a> · <a href="robot/README.md">Iris</a> · <a href="RESEARCH_DOSSIER_EN.md">Research dossier</a></p>

<p align="center"><img src="robot/research_video.gif" width="720" alt="Iris simulation recording"></p>

*Recorded simulation, not physical validation.* [Provenance](robot/research_video.json)

## Research question

Can visual-language observations support reliable goal validation during robot navigation?

## Method and evidence

The scoped pilot fits a logistic head on frozen CLIP ViT-B/32 image/prompt features and yaw/speed. A conceptual binary scoring head is $p=\sigma(w^Tz+b)$, where $z$ denotes the feature vector; this is not a full navigation policy.

| Evidence | Outcome |
|---|---|
| Held-out marker appearances | 16/16 classified |
| Scoped Gazebo motion | Terminal error 0.04390 m |
| R2R annotations | Recorded language context only |
| Open-world visual goal grounding | Not validated |

Correlated frames prevent interpreting the marker result as independent scene-level generalization. Licensed paired imagery, scene-disjoint evaluation and visual goal ground truth are required.

[Visual probe code](../../scripts/rendered_fleet/visual_probe.py) · [Measured report](../../scripts/rendered_fleet/visual_probe.json) · [R2R evidence](../../evidence/c11_r2r_annotation_context_2026-12-10.json)



## Robotic platform

| Engineering schematic | Measured simulated motion |
|:---:|:---:|
| ![Iris](robot/overview.svg) | ![Trajectory](robot/measured_commissioning.svg) |

## Reproducibility

[Full research record](RESEARCH_DOSSIER_EN.md) · [Experiments](experiments/) · [Tests](tests/) · [Fleet guide](../../robots/README.md).

## Dataset programme — retained audit

- official source: https://bringmeaspoon.org/
- remaining gate: R2R text is not VLM input; licensed paired images and visual goal truth required.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C11 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16934918474) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Historical audit — 2026-12-10

Ground vision-language goals in safe navigable observations.

Interface/goal checks are not proof of actual model inference on real images.

Acquire licensed RGB and goal labels; run identified VLM and report grounding and rejection accuracy.
