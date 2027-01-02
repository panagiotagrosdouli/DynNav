<h1 align="center">Convoy · C09</h1>
<p align="center">Mobile robotics research platform · ROS 2 / Gazebo</p>

<p align="center"><img src="overview.svg" width="640" alt="Convoy engineering schematic"></p>

[Research contribution](../README.md) · [Ελληνικά](../README_GR.md)

<!-- closed-loop:start -->

## What its algorithm does in Gazebo

- **ROS 2 mission:** two robots stand still while C09 forecasts their distance. Finished in [10 of 10 repetitions](../../../results/mission_repeats/RESULTS.md).
- **Drive of its own:** the robot must four robots cross one room without touching. C09 decides: who goes first. Done in 20 of 20 scenes; the plain alternative (everybody takes the shortest route) in 2. [All robots](../../../results/closed_loop/RESULTS.md) · [run it](../../../scripts/closed_loop/README.md)
- **Against a stronger simple method** (one robot crosses at a time): 50 of 50 new scenes, the simple method 50. No advantage in finishing the job was shown. [Third series](../../../results/closed_loop_strong/README.md)

Simulation only; no physical robot.

<!-- closed-loop:end -->

## Target evaluation architecture

```mermaid
flowchart LR
 A[Agent 1 state] --> C[Coordination policy]
 B[Agent 2 state] --> C
 C --> D[Independent controllers]
 D --> E[Clearance and deadlock evaluation]
```

Conceptual target architecture, not evidence of integrated deployment. Existing commissioning is evaluated separately.

[Research contribution](../README.md) · [Ελληνικά](../README_GR.md) · [SDF model](model.sdf)

## Experimental scope

Convoy is a simulated differential-drive platform for cooperative navigation research. Its motion commissioning uses an isolated robot; the parent contribution separately reports a six-waypoint route with a virtual peer.

A joint coordination experiment must include independently controlled agents, synchronized observations, minimum inter-robot clearance and explicit deadlock criteria. Neither isolated motion nor offline range replay establishes those outcomes.

## Recorded Gazebo motion · C09

![C09 Gazebo](rendered.gif)

Five observed camera frames. Motion commissioning recorded scan × 28. The shared batch MCAP contains 4147 messages. This simulation checks motion and sensors only.

[Frame](rendered.png) · [Trajectory](rendered.csv) · [Metadata](rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16757622792)

## Platform architecture

![Convoy model and intended architecture](overview.svg)

**Intended contribution-specific mission:** Coordinate with a second mobile robot. Συντονίζεται με δεύτερο κινητό ρομπότ.

**Model:** [SDF](model.sdf). Differential-drive chassis 0.50 × 0.32 m, sensors imu, lidar. Separate ROS 2 / Gazebo topics under `/model/c09/` (cmd_vel, odometry, ground_truth, imu and configured rendering sensors).

**Commissioning:** isolated velocity/turn profile with independent simulator world-pose measurements; this first short drive does not use the contribution's algorithm; the missions at the top of this page do. The intended mission is not the commissioning pass criterion.

**Authentic dataset candidates:** UTIAS MR.CLAM; Kimera-Multi. See the parent contribution for retained evidence; this robot directory does not assert acquisition or physical deployment.

**Research gate:** Independent agents, clearance and deadlocks.

Run from the repository root using the [fleet guide](../../../robots/README.md). [Fleet CI and visual trace artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml). A schematic is not a simulator screenshot; the workflow retains actual odometry/world-pose traces separately.

## Observed ROS 2 / Gazebo commissioning — 2026-12-14

![Measured Convoy trajectory and speed from Gazebo](measured_commissioning.svg)

**PASS** — displacement 0.5536 m, yaw change 0.6597 rad, 101 world-pose samples, 101 wheel odometry messages, 107 IMU messages. Bounded commissioning profile, not execution of the original contribution-specific algorithm. The plot is derived from the downsampled actual Gazebo world poses logged by CI; no artificial replacement trajectory.

[Observed trace and report](measured_commissioning.json) · [Exact CI job](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/job/151662472071) · [Raw artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16753534888). Source revision: `f7f8b4ec4c8e1d27caa84d7075e6b39c2fb7da7a`. These are simulated sensor measurements, not physical robot data.

## Dedicated ROS 2 navigation candidate

[Shared dedicated robot bringup](../../../scripts/dedicated_robot/README.md) generates the C09 Convoy SDF/URDF, sensor bridge, TF, SLAM and Nav2 configuration from this robot's own model. Baseline Nav2 is for common-stack commissioning only; it does not replace or validate this contribution's research algorithm. No physical robot is claimed.

---

## Navigation

- [DynNav project root](../../../README.md)
- [Parent directory guide](../README.md)
