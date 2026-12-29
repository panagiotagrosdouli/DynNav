<h1 align="center">Socrates · C14</h1>
<p align="center"><strong>Causal Risk Attribution</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README_GR.md">Ελληνικά</a> · <a href="robot/README.md">Socrates</a> · <a href="RESEARCH_DOSSIER_EN.md">Research dossier</a></p>

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C14 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16935820754) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Research question

How can causal effects be distinguished from observed risk associations?

## Method

In a structural causal model, a paired counterfactual contrast can be written as $Y_x(u)-Y_{x'}(u)$ with shared exogenous state $u$. This formulation alone does not identify a physical cause.

| Evidence | Outcome |
|---|---|
| Synthetic known-root test | 40% top-1 accuracy (negative result) |
| Dingo | Recorded odometry, hypothetical SCM interventions |
| Gazebo | 107 nonzero linear commands modified |
| Physical causal identification | Not established |

[Corrected paired SCM audit](REAL_DINGO_PAIRED_SCM_AUDIT.md). Independent causal labels, controlled interventions and explicit identification assumptions remain necessary.

[Annotation audit](../../evidence/c14_robonar_annotation_audit_2026-12-10.json) · [Feedback code](../../scripts/research_missions/feedback.py) · [Route report](../../robots/fourteen_run_49315459750.json)

## Robotic platform

| Engineering schematic | Measured simulated motion |
|:---:|:---:|
| ![Socrates](robot/overview.svg) | ![Trajectory](robot/measured_commissioning.svg) |

## Reproducibility

[Full research record](RESEARCH_DOSSIER_EN.md) · [Experiments](experiments/) · [Tests](tests/) · [Fleet guide](../../robots/README.md).

## Dataset validation gate

https://huggingface.co/datasets/robonar/robonar

Real interventions and independent causal labels absent.

## Registered research scope (baseline status)

Distinguish causal intervention effects from associations.

Controlled mathematical studies are not observed physical interventions.

Acquire documented interventions and independent outcome labels; state identification assumptions and test confounding.
