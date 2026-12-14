# C06 — Relay research robot

![Relay model and intended architecture](overview.svg)

**Intended contribution-specific mission:** Balance energy and link availability. Διαχειρίζεται ενέργεια και συνδεσιμότητα.

**Model:** [SDF](model.sdf). Differential-drive chassis 0.44 × 0.32 m, sensors imu, lidar. Separate ROS 2 / Gazebo topics under `/model/c06/` (cmd_vel, odometry, ground_truth, imu and configured rendering sensors).

**Commissioning:** isolated velocity/turn profile with independent simulator world-pose measurements; the original contribution algorithm is not yet connected to this commissioning driver. The intended mission is not the commissioning pass criterion.

**Authentic dataset candidates:** new synchronized battery and wireless logs. See the parent contribution for retained evidence; this robot directory does not assert acquisition or physical deployment.

**Research gate:** Measure electrical and radio telemetry; no modeled proxy as real.

Run from the repository root using the [fleet guide](../../../robots/README.md). [Fleet CI and visual trace artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml). A schematic is not a simulator screenshot; the workflow retains actual odometry/world-pose traces separately.
