<h1 align="center">Guardian · C08</h1>
<p align="center"><strong>Intrusion Detection and Trust-Aware Response</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README_GR.md">Ελληνικά</a> · <a href="robot/README.md">Guardian</a> · <a href="RESEARCH_DOSSIER_EN.md">Research dossier</a></p>

<p align="center"><img src="robot/research_video.gif" width="720" alt="Guardian recorded simulation"></p>

*Recorded simulation, not physical validation.* [Provenance](robot/research_video.json)

## Research question

How can anomalous robot telemetry be detected and defensive responses evaluated independently?

## Evaluation framework

Detection metrics include recall $TP/(TP+FN)$, false-positive rate $FP/(FP+TN)$ and detection delay. Response evaluation requires independent recovery measurements. These metrics define an evaluation protocol, not new results.

| Evidence | Interpretation |
|---|---|
| NAVBOT25 | Labeled flows; offline evaluation |
| Dingo | Recorded telemetry and separately declared counterfactual faults |
| Gazebo | 131 nonzero linear commands modified |
| Live recovery | Independent validation pending |

Route success does not establish detection efficacy. Authorized capture-disjoint evaluation remains necessary.

[NAVBOT25 evidence](../../evidence/c08_c25_real_navbot25_2026-12-14.json) · [Mission report](../../robots/fourteen_run_49315459750.json)

## Robotic platform

| Engineering schematic | Measured simulated motion |
|:---:|:---:|
| ![Guardian](robot/overview.svg) | ![Trajectory](robot/measured_commissioning.svg) |

## Reproducibility and limitations

Physical DynNav validation is not established. [Full research record](RESEARCH_DOSSIER_EN.md) · [Code](code/) · [Experiments](experiments/) · [Tests](tests/) · [Fleet guide](../../robots/README.md).

## Dataset programme — retained audit

- official source: https://zenodo.org/records/18210878
- remaining gate: Capture/session-disjoint labels and live defensive recovery missing.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C08 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16932339901) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Historical audit — 2026-12-10

Detect anomalous observations and evaluate defensive responses.

Recorded Dingo IDS workflow exists; normal recordings or injected test faults do not establish detection of actual attacks.

Acquire authorized isolated labeled fault traces; measure false alarms, detection delay and recovery.
