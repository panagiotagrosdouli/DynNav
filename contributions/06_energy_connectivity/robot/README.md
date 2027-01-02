<h1 align="center">Relay · C06</h1>
<p align="center">Resource-constrained navigation · ROS 2 / Gazebo</p>

<p align="center"><img src="overview.svg" width="640" alt="Relay engineering schematic"></p>

*Simulated platform schematic, not physical hardware.*

<!-- closed-loop:start -->

## What its algorithm does in Gazebo

- **ROS 2 mission:** the robot stands still while C06 follows a battery model. Finished in [10 of 10 repetitions](../../../results/mission_repeats/RESULTS.md).
- **Drive of its own:** the robot must reach the goal before the battery is empty. C06 decides: route with charging stops. Done in 20 of 20 scenes; the plain alternative (shortest route) in 10. [All robots](../../../results/closed_loop/RESULTS.md) · [run it](../../../scripts/closed_loop/README.md)
- **Against a stronger simple method** (nearest useful station when the battery will not last): 50 of 50 new scenes, the simple method 50. No advantage in finishing the job was shown. [Third series](../../../results/closed_loop_strong/README.md)

Simulation only; no physical robot.

<!-- closed-loop:end -->

## Research architecture

```mermaid
flowchart LR
 A[Motion and resource model] --> C[Feasible goal selection]
 B[Radio model] --> C
 C --> D[Route execution]
 D --> E[Independent motion evaluation]
```

Conceptual architecture. Future physical evaluation must separately log synchronized electrical and radio telemetry.

Relay is a simulated differential-drive platform for mission planning under energy and communication constraints.

[Research contribution](../README.md) · [Ελληνικά](../README_GR.md) · [SDF model](model.sdf)

## Experimental scope

The known-map mission reported in the parent contribution uses modeled resource constraints. Motion commissioning verifies simulator behavior, not electrical consumption or radio performance.

For future physical validation, synchronize voltage, current, timestamps and communication observations. Electrical energy in joules is the time integral of voltage multiplied by current; received RSSI alone does not measure packet delivery reliability.

## Recorded Gazebo motion · C06

![C06 Gazebo](rendered.gif)

Five observed camera frames. Motion commissioning recorded scan × 27. The shared batch MCAP contains 4096 messages. This simulation checks motion and sensors only.

[Frame](rendered.png) · [Trajectory](rendered.csv) · [Metadata](rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16757482660)

## Platform architecture

![Relay model and intended architecture](overview.svg)

**Intended contribution-specific mission:** Balance energy and link availability. Διαχειρίζεται ενέργεια και συνδεσιμότητα.

**Model:** [SDF](model.sdf). Differential-drive chassis 0.44 × 0.32 m, sensors imu, lidar. Separate ROS 2 / Gazebo topics under `/model/c06/` (cmd_vel, odometry, ground_truth, imu and configured rendering sensors).

**Commissioning:** isolated velocity/turn profile with independent simulator world-pose measurements; this first short drive does not use the contribution's algorithm; the missions at the top of this page do. The intended mission is not the commissioning pass criterion.

**Authentic dataset candidates:** new synchronized battery and wireless logs. See the parent contribution for retained evidence; this robot directory does not assert acquisition or physical deployment.

**Research gate:** Measure electrical and radio telemetry; no modeled proxy as real.

Run from the repository root using the [fleet guide](../../../robots/README.md). [Fleet CI and visual trace artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml). A schematic is not a simulator screenshot; the workflow retains actual odometry/world-pose traces separately.

## Observed ROS 2 / Gazebo commissioning — 2026-12-14

![Measured Relay trajectory and speed from Gazebo](measured_commissioning.svg)

**PASS** — displacement 0.6847 m, yaw change 0.4923 rad, 101 world-pose samples, 101 wheel odometry messages, 107 IMU messages. Bounded commissioning profile, not execution of the original contribution-specific algorithm. The plot is derived from the downsampled actual Gazebo world poses logged by CI; no artificial replacement trajectory.

[Observed trace and report](measured_commissioning.json) · [Exact CI job](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/job/151662471262) · [Raw artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16753839005). Source revision: `f7f8b4ec4c8e1d27caa84d7075e6b39c2fb7da7a`. These are simulated sensor measurements, not physical robot data.

## Dedicated ROS 2 navigation candidate

[Shared dedicated robot bringup](../../../scripts/dedicated_robot/README.md) generates the C06 Relay SDF/URDF, sensor bridge, TF, SLAM and Nav2 configuration from this robot's own model. Baseline Nav2 is for common-stack commissioning only; it does not replace or validate this contribution's research algorithm. No physical robot is claimed.

---

## Navigation

- [DynNav project root](../../../README.md)
- [Parent directory guide](../README.md)
