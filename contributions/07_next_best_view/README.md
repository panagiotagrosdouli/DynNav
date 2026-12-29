<h1 align="center">Scout · C07</h1>
<p align="center"><strong>Returnability-Aware Next-Best-View Exploration</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README_GR.md">Ελληνικά</a> · <a href="robot/README.md">Scout</a> · <a href="RESEARCH_DOSSIER_EN.md">Research dossier</a></p>

<p align="center"><img src="robot/research_video.gif" width="720" alt="Scout recorded simulation"></p>

*Recorded simulation, not physical validation.* [Provenance](robot/research_video.json)

## Research question

How can a robot select informative viewpoints while preserving feasible return?

## Mathematical framework

A conceptual objective balances expected information gain and travel cost over return-feasible viewpoints. This expresses the research goal, not an exact transcription of the implementation.

$$q^*=\arg\max_{q\in\mathcal Q_{\mathrm{return}}}\left[\mathbb E[\Delta I(q)]-\lambda C(q)\right].$$

## Experimental evidence

| Configuration | Outcome |
|---|---|
| Two-site recorded LiDAR | Offline novelty evaluation |
| Scout, earlier tracker | Fail; 0.2806 m |
| Scout, revised tracker and IMU | 2/2 waypoints; 0.0610 m |
| Shared TurtleBot3 live experiment | Outcome unverified |

Common terminal-error threshold: 0.250 m. Known-map visibility is a proxy, not measured information gain.

[Recorded LiDAR](../../evidence/c07_two_site_recorded_novelty_2026-12-10.json) · [Failed mission](robot/native_mission_observed.json) · [Successful mission](robot/native_mission_wheel_imu.json)

## Limitations

Closed-loop unknown-map exploration requires matched coverage, information gain, travel cost and return outcomes. Physical validation is not established.

## Robotic platform

| Engineering schematic | Measured simulated trajectory |
|:---:|:---:|
| ![Scout](robot/overview.svg) | ![Trajectory](robot/native_mission_wheel_imu.svg) |

## Reproducibility

[Full protocols and evidence](RESEARCH_DOSSIER_EN.md) · [Code](code/) · [Experiments](experiments/) · [Results](results/) · [Fleet guide](../../robots/README.md).

## Dataset programme — retained audit

- official source: https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/
- remaining gate: Executed NBV on live unknown map with return not established.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C07 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16933978007) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Historical audit — 2026-12-10

Choose informative observations while maintaining returnability.

Real-office map workflow exists; generated viewpoints are not executed sensor acquisitions.

Replay real partial scans and held-out observations; measure information gain, coverage and executed return.
