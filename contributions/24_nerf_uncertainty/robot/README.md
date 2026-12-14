# C24 — Radiance research robot

![Radiance model and intended architecture](overview.svg)

**Intended contribution-specific mission:** Estimate neural-map uncertainty. Εκτιμά αβεβαιότητα νευρωνικού τρισδιάστατου χάρτη.

**Model:** [SDF](model.sdf). Differential-drive chassis 0.50 × 0.32 m, sensors imu, rgb, depth. Separate ROS 2 / Gazebo topics under `/model/c24/` (cmd_vel, odometry, ground_truth, imu and configured rendering sensors).

**Commissioning:** isolated velocity/turn profile with independent simulator world-pose measurements; the original contribution algorithm is not yet connected to this commissioning driver. The intended mission is not the commissioning pass criterion.

**Authentic dataset candidates:** Matterport3D calibrated images subject to terms. See the parent contribution for retained evidence; this robot directory does not assert acquisition or physical deployment.

**Research gate:** Train identified NeRF models and evaluate calibration.

Run from the repository root using the [fleet guide](../../../robots/README.md). [Fleet CI and visual trace artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml). A schematic is not a simulator screenshot; the workflow retains actual odometry/world-pose traces separately.
