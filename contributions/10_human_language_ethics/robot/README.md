<h1 align="center">Agora · C10</h1>
<p align="center">Mobile robotics research platform · ROS 2 / Gazebo</p>

<p align="center"><img src="overview.svg" width="640" alt="Agora engineering schematic"></p>

[Research contribution](../README.md) · [Ελληνικά](../README_GR.md)

<!-- closed-loop:start -->

## What its algorithm does in Gazebo

- **ROS 2 mission:** the robot stands still while C10 judges the distance to a person-sized pillar. Finished in [10 of 10 repetitions](../../../results/mission_repeats/RESULTS.md).
- **Drive of its own:** the robot must pass two people slowly enough. C10 decides: speed near people. Done in 20 of 20 scenes; the plain alternative (full speed) in 0. [All robots](../../../results/closed_loop/RESULTS.md) · [run it](../../../scripts/closed_loop/README.md)
- **Against a stronger simple method** (a quarter of full speed within 1.6 m): 50 of 50 new scenes, the simple method 50. No advantage in finishing the job was shown. [Third series](../../../results/closed_loop_strong/README.md)

Simulation only; no physical robot.

<!-- closed-loop:end -->

## Target evaluation architecture

```mermaid
flowchart LR
 A[Human context] --> C[Policy constraints]
 B[Operator preference] --> C
 C --> D[Motion control]
 D --> E[Independent human interaction evaluation]
```

Conceptual target architecture, not evidence of integrated deployment. Existing commissioning is evaluated separately.

## Recorded Gazebo motion · C10

![C10 Gazebo](rendered.gif)

Five observed camera frames. Motion commissioning recorded scan × 28, rgb × 16. The shared batch MCAP contains 4147 messages. This simulation checks motion and sensors only.

[Frame](rendered.png) · [Trajectory](rendered.csv) · [Metadata](rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16757622792)

![Agora model and intended architecture](overview.svg)

**Intended contribution-specific mission:** Navigate around human zones. Κινείται με κοινωνικούς περιορισμούς κοντά σε ανθρώπους.

**Model:** [SDF](model.sdf). Differential-drive chassis 0.52 × 0.32 m, sensors imu, lidar, rgb. Separate ROS 2 / Gazebo topics under `/model/c10/` (cmd_vel, odometry, ground_truth, imu and configured rendering sensors).

**Commissioning:** isolated velocity/turn profile with independent simulator world-pose measurements; this first short drive does not use the contribution's algorithm; the missions at the top of this page do. The intended mission is not the commissioning pass criterion.

**Authentic dataset candidates:** SCAND; consented annotated operator instructions. See the parent contribution for retained evidence; this robot directory does not assert acquisition or physical deployment.

**Research gate:** Independent human trajectories and clearance.

Run from the repository root using the [fleet guide](../../../robots/README.md). [Fleet CI and visual trace artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml). A schematic is not a simulator screenshot; the workflow retains actual odometry/world-pose traces separately.

## Observed ROS 2 / Gazebo commissioning — 2026-12-14

![Measured Agora trajectory and speed from Gazebo](measured_commissioning.svg)

**PASS** — displacement 0.5950 m, yaw change 0.7156 rad, 101 world-pose samples, 101 wheel odometry messages, 108 IMU messages. Bounded commissioning profile, not execution of the original contribution-specific algorithm. The plot is derived from the downsampled actual Gazebo world poses logged by CI; no artificial replacement trajectory.

[Observed trace and report](measured_commissioning.json) · [Exact CI job](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/job/151662472071) · [Raw artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16753534888). Source revision: `f7f8b4ec4c8e1d27caa84d7075e6b39c2fb7da7a`. These are simulated sensor measurements, not physical robot data.

## Dedicated ROS 2 navigation candidate

[Shared dedicated robot bringup](../../../scripts/dedicated_robot/README.md) generates the C10 Agora SDF/URDF, sensor bridge, TF, SLAM and Nav2 configuration from this robot's own model. Baseline Nav2 is for common-stack commissioning only; it does not replace or validate this contribution's research algorithm. No physical robot is claimed.

---

## Navigation

- [DynNav project root](../../../README.md)
- [Parent directory guide](../README.md)
