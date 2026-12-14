# C08 — Guardian research robot

![Guardian model and intended architecture](overview.svg)

**Intended contribution-specific mission:** Detect anomalous robot telemetry offline. Ανιχνεύει ανωμαλίες τηλεμετρίας σε απομονωμένο έλεγχο.

**Model:** [SDF](model.sdf). Differential-drive chassis 0.48 × 0.32 m, sensors imu, lidar. Separate ROS 2 / Gazebo topics under `/model/c08/` (cmd_vel, odometry, ground_truth, imu and configured rendering sensors).

**Commissioning:** isolated velocity/turn profile with independent simulator world-pose measurements; the original contribution algorithm is not yet connected to this commissioning driver. The intended mission is not the commissioning pass criterion.

**Authentic dataset candidates:** ROSPaCe. See the parent contribution for retained evidence; this robot directory does not assert acquisition or physical deployment.

**Research gate:** Authorized recorded labels and defensive detection metrics.

Run from the repository root using the [fleet guide](../../../robots/README.md). [Fleet CI and visual trace artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml). A schematic is not a simulator screenshot; the workflow retains actual odometry/world-pose traces separately.
