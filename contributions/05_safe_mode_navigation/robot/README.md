# C05 — Sentinel research robot

![Sentinel model and intended architecture](overview.svg)

**Intended contribution-specific mission:** Switch speed and stop under risk. Μειώνει ταχύτητα και σταματά σε κρίσιμο κίνδυνο.

**Model:** [SDF](model.sdf). Differential-drive chassis 0.52 × 0.30 m, sensors imu, lidar. Separate ROS 2 / Gazebo topics under `/model/c05/` (cmd_vel, odometry, ground_truth, imu and configured rendering sensors).

**Commissioning:** isolated velocity/turn profile with independent simulator world-pose measurements; the original C05 controller receives a declared synthetic risk sequence during commissioning. The intended mission is not the commissioning pass criterion.

**Authentic dataset candidates:** Dingo; commissioned stop trials. See the parent contribution for retained evidence; this robot directory does not assert acquisition or physical deployment.

**Research gate:** Measure actual stop response and clearance.

Run from the repository root using the [fleet guide](../../../robots/README.md). [Fleet CI and visual trace artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml). A schematic is not a simulator screenshot; the workflow retains actual odometry/world-pose traces separately.
