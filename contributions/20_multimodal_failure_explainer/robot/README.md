# C20 — Clarity research robot

<!-- closed-loop:start -->

## What its algorithm does in Gazebo

- **ROS 2 mission:** the robot stands still while C20 works on its live sensor data. Finished in [10 of 10 repetitions](../../../results/mission_repeats/RESULTS.md).
- **Drive of its own:** the robot must recover from one of three failures. C20 decides: recovery, from the failure report. Done in 20 of 20 scenes; the plain alternative (always drives around) in 13. [All robots](../../../results/closed_loop/RESULTS.md) · [run it](../../../scripts/closed_loop/README.md)
- No difference between the two was shown.

Simulation only; no physical robot.

<!-- closed-loop:end -->

## Recorded Gazebo motion · C20

![C20 Gazebo](rendered.gif)

Five observed camera frames. Motion commissioning recorded scan × 27, rgb × 16. The shared batch MCAP contains 4015 messages. This simulation checks motion and sensors only.

[Frame](rendered.png) · [Trajectory](rendered.csv) · [Metadata](rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16759187229)

![Clarity model and intended architecture](overview.svg)

**Intended contribution-specific mission:** Explain an observed failure. Εξηγεί καταγεγραμμένες αποτυχίες με τεκμήρια.

**Model:** [SDF](model.sdf). Differential-drive chassis 0.52 × 0.30 m, sensors imu, lidar, rgb. Separate ROS 2 / Gazebo topics under `/model/c20/` (cmd_vel, odometry, ground_truth, imu and configured rendering sensors).

**Commissioning:** isolated velocity/turn profile with independent simulator world-pose measurements; this first short drive does not use the contribution's algorithm; the missions at the top of this page do. The intended mission is not the commissioning pass criterion.

**Authentic dataset candidates:** RoboCup 2023-2024 ROSbag; new independently labeled navigation failures. See the parent contribution for retained evidence; this robot directory does not assert acquisition or physical deployment.

**Research gate:** Independently reviewed cause labels and abstention.

Run from the repository root using the [fleet guide](../../../robots/README.md). [Fleet CI and visual trace artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml). A schematic is not a simulator screenshot; the workflow retains actual odometry/world-pose traces separately.

## Observed ROS 2 / Gazebo commissioning — 2026-12-14

![Measured Clarity trajectory and speed from Gazebo](measured_commissioning.svg)

**PASS** — displacement 0.5096 m, yaw change 0.7201 rad, 101 world-pose samples, 101 wheel odometry messages, 107 IMU messages. Bounded commissioning profile, not execution of the original contribution-specific algorithm. The plot is derived from the downsampled actual Gazebo world poses logged by CI; no artificial replacement trajectory.

[Observed trace and report](measured_commissioning.json) · [Exact CI job](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/job/151662471772) · [Raw artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16752659194). Source revision: `f7f8b4ec4c8e1d27caa84d7075e6b39c2fb7da7a`. These are simulated sensor measurements, not physical robot data.

## Dedicated ROS 2 navigation candidate

[Shared dedicated robot bringup](../../../scripts/dedicated_robot/README.md) generates the C20 Clarity SDF/URDF, sensor bridge, TF, SLAM and Nav2 configuration from this robot's own model. Baseline Nav2 is for common-stack commissioning only; it does not replace or validate this contribution's research algorithm. No physical robot is claimed.

---

## Navigation

- [DynNav project root](../../../README.md)
- [Parent directory guide](../README.md)
