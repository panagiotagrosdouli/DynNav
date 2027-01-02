# C23 — Splat research robot

<!-- closed-loop:start -->

## What its algorithm does in Gazebo

- **ROS 2 mission:** the robot stands still while C23 works on its live sensor data. Finished in [10 of 10 repetitions](../../../results/mission_repeats/RESULTS.md).
- **Drive of its own:** the robot must reach a goal behind boxes. C23 decides: route on a Gaussian map. Done in 16 of 20 scenes; the plain alternative (route on raw depth points) in 20. [All robots](../../../results/closed_loop/RESULTS.md) · [run it](../../../scripts/closed_loop/README.md)
- No difference between the two was shown.
- **After a repair:** 145 of 150 new scenes, the plain alternative 134. Counting points per cell gives 146. No benefit shown. [Second series](../../../results/closed_loop_second/README.md)

Simulation only; no physical robot.

<!-- closed-loop:end -->

## Recorded Gazebo motion · C23

![C23 Gazebo](rendered.gif)

Five observed camera frames. Motion commissioning recorded rgb × 16, depth × 16. The shared batch MCAP contains 4000 messages. This simulation checks motion and sensors only.

[Frame](rendered.png) · [Trajectory](rendered.csv) · [Metadata](rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16759992743)

[Known-pose RGB-D training](../../../robots/rgbd/README.md)

### Actual Gazebo Harmonic rendering and ROS bag — 2026-12-14

![Splat actual Gazebo overhead camera frame](gazebo_scene.png)

**PASS — rendered sensor commissioning.** Sensor counts during the motion check: rgb: 16, depth: 16. MCAP bag: 3235 messages for the batch. The PNG is from an independent simulator observer camera, with SHA-256 verified on decoded bytes. Not a physical robot photograph or validation of the full autonomous mission.

[Image and sensor provenance](gazebo_rendered_evidence.json) · [ROS bag and full artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299634657/artifacts/16757656729)

![Splat model and intended architecture](overview.svg)

**Intended contribution-specific mission:** Collect calibrated views for 3DGS. Συλλέγει βαθμονομημένες λήψεις για Gaussian Splatting.

**Model:** [SDF](model.sdf). Differential-drive chassis 0.48 × 0.32 m, sensors imu, rgb, depth. Separate ROS 2 / Gazebo topics under `/model/c23/` (cmd_vel, odometry, ground_truth, imu and configured rendering sensors).

**Commissioning:** isolated velocity/turn profile with independent simulator world-pose measurements; this first short drive does not use the contribution's algorithm; the missions at the top of this page do. The intended mission is not the commissioning pass criterion.

**Authentic dataset candidates:** Matterport3D calibrated images subject to terms. See the parent contribution for retained evidence; this robot directory does not assert acquisition or physical deployment.

**Research gate:** Train actual 3DGS and score unseen views/geometry.

Run from the repository root using the [fleet guide](../../../robots/README.md). [Fleet CI and visual trace artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml). A schematic is not a simulator screenshot; the workflow retains actual odometry/world-pose traces separately.

## Observed ROS 2 / Gazebo commissioning — 2026-12-14

![Measured Splat trajectory and speed from Gazebo](measured_commissioning.svg)

**PASS** — displacement 0.6398 m, yaw change 0.6042 rad, 101 world-pose samples, 101 wheel odometry messages, 108 IMU messages. Bounded commissioning profile, not execution of the original contribution-specific algorithm. The plot is derived from the downsampled actual Gazebo world poses logged by CI; no artificial replacement trajectory.

[Observed trace and report](measured_commissioning.json) · [Exact CI job](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/job/151662471917) · [Raw artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16754710237). Source revision: `f7f8b4ec4c8e1d27caa84d7075e6b39c2fb7da7a`. These are simulated sensor measurements, not physical robot data.

## Dedicated ROS 2 navigation candidate

[Shared dedicated robot bringup](../../../scripts/dedicated_robot/README.md) generates the C23 Splat SDF/URDF, sensor bridge, TF, SLAM and Nav2 configuration from this robot's own model. Baseline Nav2 is for common-stack commissioning only; it does not replace or validate this contribution's research algorithm. No physical robot is claimed.

---

## Navigation

- [DynNav project root](../../../README.md)
- [Parent directory guide](../README.md)
