# C14 — Socrates research robot

<!-- closed-loop:start -->

## What its algorithm does in Gazebo

- **ROS 2 mission:** the robot stands still while C14 works on its live sensor data. Finished in [10 of 10 repetitions](../../../results/mission_repeats/RESULTS.md).
- **Drive of its own:** the robot must drive a corridor with one faulty part. C14 decides: which faulty part to correct. Done in 20 of 20 scenes; the plain alternative (the part with the largest change) in 8. [All robots](../../../results/closed_loop/RESULTS.md) · [run it](../../../scripts/closed_loop/README.md)
- **Against a stronger simple method** (blame a slow wheel, otherwise the gyro): 50 of 50 new scenes, the simple method 50. No advantage in finishing the job was shown. [Third series](../../../results/closed_loop_strong/README.md)

Simulation only; no physical robot.

<!-- closed-loop:end -->

## Recorded Gazebo motion · C14

![C14 Gazebo](rendered.gif)

Five observed camera frames. Motion commissioning recorded scan × 28, rgb × 16. The shared batch MCAP contains 3961 messages. This simulation checks motion and sensors only.

[Frame](rendered.png) · [Trajectory](rendered.csv) · [Metadata](rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16759252324)

![Socrates model and intended architecture](overview.svg)

**Intended contribution-specific mission:** Attribute failure causes. Διερευνά αιτίες αποτυχίας με ελεγχόμενες παρεμβάσεις.

**Model:** [SDF](model.sdf). Differential-drive chassis 0.50 × 0.34 m, sensors imu, lidar, rgb. Separate ROS 2 / Gazebo topics under `/model/c14/` (cmd_vel, odometry, ground_truth, imu and configured rendering sensors).

**Commissioning:** isolated velocity/turn profile with independent simulator world-pose measurements; this first short drive does not use the contribution's algorithm; the missions at the top of this page do. The intended mission is not the commissioning pass criterion.

**Authentic dataset candidates:** new controlled physical interventions; recorded logs as descriptive context. See the parent contribution for retained evidence; this robot directory does not assert acquisition or physical deployment.

**Research gate:** Require paired interventions for causal claims.

Run from the repository root using the [fleet guide](../../../robots/README.md). [Fleet CI and visual trace artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml). A schematic is not a simulator screenshot; the workflow retains actual odometry/world-pose traces separately.

## Observed ROS 2 / Gazebo commissioning — 2026-12-14

![Measured Socrates trajectory and speed from Gazebo](measured_commissioning.svg)

**PASS** — displacement 0.5112 m, yaw change 0.6556 rad, 101 world-pose samples, 101 wheel odometry messages, 106 IMU messages. Bounded commissioning profile, not execution of the original contribution-specific algorithm. The plot is derived from the downsampled actual Gazebo world poses logged by CI; no artificial replacement trajectory.

[Observed trace and report](measured_commissioning.json) · [Exact CI job](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/job/151662472071) · [Raw artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16753534888). Source revision: `f7f8b4ec4c8e1d27caa84d7075e6b39c2fb7da7a`. These are simulated sensor measurements, not physical robot data.

## Dedicated ROS 2 navigation candidate

[Shared dedicated robot bringup](../../../scripts/dedicated_robot/README.md) generates the C14 Socrates SDF/URDF, sensor bridge, TF, SLAM and Nav2 configuration from this robot's own model. Baseline Nav2 is for common-stack commissioning only; it does not replace or validate this contribution's research algorithm. No physical robot is claimed.

---

## Navigation

- [DynNav project root](../../../README.md)
- [Parent directory guide](../README.md)
