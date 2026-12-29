<h1 align="center">Orion · C13</h1>
<p align="center"><strong>Latent World Models and Rollout Audit</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README_GR.md">Ελληνικά</a> · <a href="robot/README.md">Orion</a> · <a href="RESEARCH_DOSSIER_EN.md">Research dossier</a></p>

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C13 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16936850195) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Research question

How reliably can learned action-conditioned dynamics predict robot motion?

## Method

The pilot uses a deterministic eight-state tanh transition, conceptually $z_{t+1}=f_\theta(z_t,a_t)$. This is not a full stochastic RSSM.

| Measurement | Outcome |
|---|---:|
| Persistence speed MSE | 0.000579 |
| Learned transition speed MSE | 0.000120 |
| Relative MSE reduction | 79.27% |
| Modified nonzero commands | 87 |

The reduction is calculated from rounded values. A shared short profile does not establish long-horizon generalization. Independent trajectories and kinematic rollout comparisons remain necessary.

[Transition code](../../scripts/research_missions/train_transition.py) · [Measured report](../../scripts/research_missions/transition.json) · [MR.CLAM evidence](../../evidence/c13_mrclam_cross_robot_rollout_2026-12-10.json)

## Robotic platform

| Engineering schematic | Measured simulated motion |
|:---:|:---:|
| ![Orion](robot/overview.svg) | ![Trajectory](robot/measured_commissioning.svg) |

## Reproducibility

[Full research record](RESEARCH_DOSSIER_EN.md) · [Experiments](experiments/) · [Tests](tests/) · [Fleet guide](../../robots/README.md).

## Registered research scope (baseline status)

Predict future states conditioned on observed actions.

Recorded Dingo dynamics workflow exists; independent sequence transfer and learned latent-model efficacy not established here.

Train on recorded command-motion pairs and evaluate held-out sequences and rollout error by horizon.

## Dataset validation gate

Official source: https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/

Retained report: [MR.CLAM rollout evidence](../../evidence/c13_mrclam_cross_robot_rollout_2026-12-10.json).

Independent longer-horizon stochastic world-model validation missing.
