<h1 align="center">Sigma · C02</h1>
<p align="center">Differential-drive platform for localization uncertainty research</p>

<p align="center"><img src="overview.svg" width="640" alt="Sigma engineering schematic"></p>

Sigma is a simulated differential-drive platform for uncertainty-calibration research, not a validated physical robot.

[Research contribution](../README.md) · [Ελληνικά](../README_GR.md) · [SDF model](model.sdf)

<!-- closed-loop:start -->

## What its algorithm does in Gazebo

- **ROS 2 mission:** Nav2 drives the robot, and C02 checks its error intervals against the true position. Finished in [10 of 10 repetitions](../../../results/mission_repeats/RESULTS.md).

Simulation only; no physical robot.

<!-- closed-loop:end -->

## Research objective

Evaluate predicted localization intervals against independent pose references. Motion commissioning and uncertainty calibration are distinct experiments; successful motion does not imply calibrated uncertainty.

## Recorded Gazebo motion · C02

![C02 Gazebo](rendered.gif)

Five observed camera frames. Motion commissioning recorded scan × 28. The shared batch MCAP contains 4015 messages. This simulation checks motion and sensors only.

[Frame](rendered.png) · [Trajectory](rendered.csv) · [Metadata](rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16759591702)

## Platform architecture

```mermaid
flowchart LR
 A[Wheel odometry] --> C[Localization estimate]
 B[IMU and LiDAR] --> C
 C --> D[Uncertainty model]
 D --> E[Coverage and sharpness evaluation]
 F[Independent reference] --> E
```

*Conceptual evaluation architecture; not a claim of fully integrated deployment.*

**Intended contribution-specific mission:** Calibrate localization uncertainty. Βαθμονομεί την αβεβαιότητα της εκτίμησης θέσης.

**Model:** [SDF](model.sdf). Differential-drive chassis 0.46 × 0.30 m, sensors imu, lidar. Separate ROS 2 / Gazebo topics under `/model/c02/` (cmd_vel, odometry, ground_truth, imu and configured rendering sensors).

**Commissioning:** isolated velocity/turn profile with independent simulator world-pose measurements; this first short drive does not use the contribution's algorithm; the missions at the top of this page do. The intended mission is not the commissioning pass criterion.

**Authentic dataset candidates:** Dingo; independent calibrated sequences. See the parent contribution for retained evidence; this robot directory does not assert acquisition or physical deployment.

**Research gate:** Compare predicted intervals with independent pose truth, reporting coverage and interval width by robot and horizon. The [separate algorithm-specific experiment](../README.md) reports worsening NLL and coverage; commissioning success does not supersede that negative result.

Run from the repository root using the [fleet guide](../../../robots/README.md). [Fleet CI and visual trace artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml). A schematic is not a simulator screenshot; the workflow retains actual odometry/world-pose traces separately.

## Observed ROS 2 / Gazebo commissioning — 2026-12-14

![Measured Sigma trajectory and speed from Gazebo](measured_commissioning.svg)

**PASS** — displacement 0.5124 m, yaw change 0.5523 rad, 101 world-pose samples, 101 wheel odometry messages, 108 IMU messages. Bounded commissioning profile, not execution of the original contribution-specific algorithm. The plot is derived from the downsampled actual Gazebo world poses logged by CI; no artificial replacement trajectory.

[Observed trace and report](measured_commissioning.json) · [Exact CI job](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/job/151662471262) · [Raw artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16753839005). Source revision: `f7f8b4ec4c8e1d27caa84d7075e6b39c2fb7da7a`. These are simulated sensor measurements, not physical robot data.

## Dedicated ROS 2 navigation candidate

[Shared dedicated robot bringup](../../../scripts/dedicated_robot/README.md) generates the C02 Sigma SDF/URDF, sensor bridge, TF, SLAM and Nav2 configuration from this robot's own model. Baseline Nav2 is for common-stack commissioning only; it does not replace or validate this contribution's research algorithm. No physical robot is claimed.

---

## Navigation

- [DynNav project root](../../../README.md)
- [Parent directory guide](../README.md)
