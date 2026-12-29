<h1 align="center">Sigma · C02</h1>
<p align="center"><strong>Localization Uncertainty Estimation and Calibration</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README_GR.md">Ελληνικά</a> · <a href="../README.md">Research programme</a> · <a href="robot/README.md">Sigma</a> · <a href="RESEARCH_DOSSIER_EN.md">Research dossier</a></p>

<p align="center"><img src="robot/research_video.gif" width="720" alt="Recorded Sigma simulation"></p>

*Recorded Gazebo experiment; not physical validation.* [Provenance](robot/research_video.json)

## Research question

Can predictive localization intervals achieve reliable empirical coverage without becoming excessively wide?

## Method

For position error $e_i$ and predicted radius $r_i$, empirical coverage is

$$\widehat C=\frac{1}{N}\sum_{i=1}^{N}\mathbf{1}\{\|e_i\|\le r_i\}.$$

Evaluate coverage alongside mean radius, stratified by robot and prediction horizon. Pooled coverage is not a groupwise guarantee.

## Recorded-data evaluation

| MR.CLAM method | Coverage 1 s / 3 s | Mean radius 1 s / 3 s |
|---|---:|---:|
| Conditional calibrated | 95.17% / 94.52% | 0.03890 / 0.12971 m |
| Fixed calibrated | 94.72% / 94.15% | 0.06727 / 0.19798 m |

Nominal coverage 95%; 7,351 and 2,428 held-out windows, five cyclic 3/1/1 robot folds sharing recording provenance. Independent log-linear model, not validation of the original neural model. [Protocol and evidence](MRCLAM_THREE_WAY_UNCERTAINTY_EVIDENCE.md).

Frozen robust learned calibration on Dataset9 reported only 7.82% / 7.55% coverage on an incompletely verified mirror. Adaptation and selective prediction introduce radius and acceptance trade-offs; see the [full dossier](RESEARCH_DOSSIER_EN.md).

## Robotic platform

| Engineering schematic | Measured Gazebo motion |
|:---:|:---:|
| ![Sigma](robot/overview.svg) | ![Trajectory](robot/measured_commissioning.svg) |

In a separate algorithm-specific mission, Gaussian NLL worsened from 1.076 to 1.196 and two-sigma coverage decreased from 3.09% to 2.98%. Successful motion is not evidence of successful calibration. [Measured report](../../robots/nine_run_49313398996.json).

## Limitations and reproducibility

Independent sessions, clock/extrinsic alignment and reference covariance validation remain open. No verified physical Sigma trials.

[Experiments](experiments/) · [Code](code/) · [Models](models/) · [Results](results/) · [Full protocols, historical results and references](RESEARCH_DOSSIER_EN.md) · [MR.CLAM source](https://asrl.utias.utoronto.ca/datasets/mrclam/).

## Dataset programme

- Official source: https://asrl.utias.utoronto.ca/datasets/mrclam/
- Retained report: [evidence/c02_real_dingo_intervals_2026-12-10.json](../../evidence/c02_real_dingo_intervals_2026-12-10.json)
- Remaining gate: Clock/extrinsic alignment and independent covariance labels; simulator calibration worsened.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C02 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16933847725) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Historical audit — 2026-12-10

Estimate empirical uncertainty and evaluate coverage against reference poses.

Verified offline: 2,328 matched Dingo/ground-truth pairs, 699 held out; 95% nominal interval covered 39.77%, test RMSE 0.535 m. Candidate XY alignment only.

Validate clocks and extrinsics, obtain independent sequences and covariance outputs; assess coverage and sharpness.
