<h1 align="center">Relay · C06</h1>
<p align="center"><strong>Energy and Connectivity-Aware Planning</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README_GR.md">Ελληνικά</a> · <a href="robot/README.md">Relay</a> · <a href="RESEARCH_DOSSIER_EN.md">Research dossier</a></p>

<p align="center"><img src="robot/research_video.gif" width="720" alt="Relay recorded simulation"></p>

*Recorded simulation, not physical validation.* [Provenance](robot/research_video.json)

## Research question

How can a robot select feasible missions under resource and communication constraints?

## Mathematical framework

A conceptual constrained planning problem minimizes route cost subject to an energy budget and a modeled communication constraint. Electrical energy requires synchronized measurements:

$$E=\int_{t_0}^{t_1}V(t)I(t)\,dt.$$

Motion-derived resource proxies are not electrical energy measurements. Received-packet RSSI is not packet delivery probability.

## Experimental evidence

| Evaluation | Outcome |
|---|---|
| MiR100 received RSSI | 69,138 accepted packets; ten files |
| Forward-date evaluation | Four radio-date test groups |
| Spatial prediction | Improved MAE; weak-signal recall remains poor |
| Relay Gazebo mission | Three waypoints; terminal error 0.0714 m |
| Joint electrical/radio telemetry | Not validated |

[Chronological evaluation](CHRONOLOGICAL_RSSI_EVIDENCE_2026-12-11.md) · [RSSI report](../../evidence/c06_mir100_rssi_holdout_2026-12-10.json) · [Mission report](../../robots/nine_run_49313398996.json)

## Robotic platform

![Relay engineering schematic](robot/overview.svg)

## Limitations

Synchronized current, voltage and radio telemetry, including transmission attempts and losses, are required for joint physical validation. No new physical DynNav trial is established.

## Reproducibility

[Full protocols and evidence](RESEARCH_DOSSIER_EN.md) · [Code](code/) · [Experiments](experiments/) · [Results](results/) · [Fleet guide](../../robots/README.md).

## Dataset programme — retained audit

- official source: https://github.com/GiovanniPettorru/multimodal-RSSI-localization-dataset
- remaining gate: Energy and radio are not jointly measured; synchronized current/voltage needed.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C06 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16934846962) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Historical audit — 2026-12-10

Plan under energy and communication constraints.

Recorded Dingo odometry evaluation exists; motion-derived resource proxies are not measured energy or radio performance.

Acquire synchronized current, voltage and wireless telemetry; compare joules and link availability.
