# C21 — Pioneer research robot

<!-- closed-loop:start -->

## What its algorithm does in Gazebo

- **ROS 2 mission:** the robot learns to drive to a point with PPO, on the spot. Finished in [10 of 10 repetitions](../../../results/mission_repeats/RESULTS.md).

Simulation only; no physical robot.

<!-- closed-loop:end -->

## Recorded Gazebo motion · C21

![C21 Gazebo](rendered.gif)

Five observed camera frames. Motion commissioning recorded scan × 27. The shared batch MCAP contains 4000 messages. This simulation checks motion and sensors only.

[Frame](rendered.png) · [Trajectory](rendered.csv) · [Metadata](rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16759992743)

![Pioneer model and intended architecture](overview.svg)

**Intended contribution-specific mission:** Learn a navigation policy with PPO. Μαθαίνει πολιτική πλοήγησης με PPO.

**Model:** [SDF](model.sdf). Differential-drive chassis 0.44 × 0.32 m, sensors imu, lidar. Separate ROS 2 / Gazebo topics under `/model/c21/` (cmd_vel, odometry, ground_truth, imu and configured rendering sensors).

**Commissioning:** isolated velocity/turn profile with independent simulator world-pose measurements; this first short drive does not use the contribution's algorithm; the missions at the top of this page do. The intended mission is not the commissioning pass criterion.

**Authentic dataset candidates:** RECON; SCAND action trajectories if verified. See the parent contribution for retained evidence; this robot directory does not assert acquisition or physical deployment.

**Research gate:** Actual trained policy on held-out worlds; real trajectories separate.

Run from the repository root using the [fleet guide](../../../robots/README.md). [Fleet CI and visual trace artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml). A schematic is not a simulator screenshot; the workflow retains actual odometry/world-pose traces separately.

## Observed ROS 2 / Gazebo commissioning — 2026-12-14

![Measured Pioneer trajectory and speed from Gazebo](measured_commissioning.svg)

**PASS** — displacement 0.5560 m, yaw change 0.4927 rad, 101 world-pose samples, 101 wheel odometry messages, 107 IMU messages. Bounded commissioning profile, not execution of the original contribution-specific algorithm. The plot is derived from the downsampled actual Gazebo world poses logged by CI; no artificial replacement trajectory.

[Observed trace and report](measured_commissioning.json) · [Exact CI job](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/job/151662471917) · [Raw artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16754710237). Source revision: `f7f8b4ec4c8e1d27caa84d7075e6b39c2fb7da7a`. These are simulated sensor measurements, not physical robot data.

## Dedicated ROS 2 navigation candidate

[Shared dedicated robot bringup](../../../scripts/dedicated_robot/README.md) generates the C21 Pioneer SDF/URDF, sensor bridge, TF, SLAM and Nav2 configuration from this robot's own model. Baseline Nav2 is for common-stack commissioning only; it does not replace or validate this contribution's research algorithm. No physical robot is claimed.

---

## Navigation

- [DynNav project root](../../../README.md)
- [Parent directory guide](../README.md)
