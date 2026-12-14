# C17 — Cartographer research robot

![Cartographer model and intended architecture](overview.svg)

**Intended contribution-specific mission:** Build a semantic topological map. Δημιουργεί τοπολογικό και σημασιολογικό χάρτη.

**Model:** [SDF](model.sdf). Differential-drive chassis 0.46 × 0.30 m, sensors imu, lidar, rgb, depth. Separate ROS 2 / Gazebo topics under `/model/c17/` (cmd_vel, odometry, ground_truth, imu and configured rendering sensors).

**Commissioning:** isolated velocity/turn profile with independent simulator world-pose measurements; the original contribution algorithm is not yet connected to this commissioning driver. The intended mission is not the commissioning pass criterion.

**Authentic dataset candidates:** Matterport3D. See the parent contribution for retained evidence; this robot directory does not assert acquisition or physical deployment.

**Research gate:** Evaluate graph connectivity and independent semantic labels.

Run from the repository root using the [fleet guide](../../../robots/README.md). [Fleet CI and visual trace artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml). A schematic is not a simulator screenshot; the workflow retains actual odometry/world-pose traces separately.
