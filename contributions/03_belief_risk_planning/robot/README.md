<h1 align="center">Aegis · C03</h1>
<p align="center">Differential-drive research platform · Belief-space navigation</p>

<p align="center"><img src="overview.svg" width="640" alt="Aegis engineering schematic"></p>

*Engineering schematic of the simulated platform.*

<!-- closed-loop:start -->

## What its algorithm does in Gazebo

- **ROS 2 mission:** the robot drives a route that C03 planned on the live map. Finished in [10 of 10 repetitions](../../../results/mission_repeats/RESULTS.md).

Simulation only; no physical robot.

<!-- closed-loop:end -->

## Experimental configurations

```mermaid
flowchart LR
 A[Occupancy and pose belief] --> B[Risk-aware search]
 B --> C[Path tracking]
 C --> D[Simulated motion]
 D --> E[Independent evaluation]
```

Conceptual research architecture. Dedicated Aegis known-map tests and shared TurtleBot3 live-map tests must be reported separately.

Aegis is a simulated differential-drive platform for belief-space planning. Its modeled covariance and risk scores are not calibrated physical hazard probabilities.

[Research contribution](../README.md) · [Ελληνικά](../README_GR.md) · [SDF model](model.sdf)

## Experimental scope

Distinguish motion commissioning, known-map algorithm execution and shared TurtleBot3 integration. Independent world-pose acceptance takes precedence over controller waypoint counts when assessing the specified simulator mission.

## Recorded Gazebo motion · C03

![C03 Gazebo](rendered.gif)

Five observed camera frames. Motion commissioning recorded scan × 28. The shared batch MCAP contains 4015 messages. This simulation checks motion and sensors only.

[Frame](rendered.png) · [Trajectory](rendered.csv) · [Metadata](rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16759591702)

## Platform architecture

![Aegis model and intended architecture](overview.svg)

**Intended contribution-specific mission:** Plan around uncertain obstacles. Σχεδιάζει διαδρομή λαμβάνοντας υπόψη κίνδυνο.

**Model:** [SDF](model.sdf). Differential-drive chassis 0.48 × 0.30 m, sensors imu, lidar. Separate ROS 2 / Gazebo topics under `/model/c03/` (cmd_vel, odometry, ground_truth, imu and configured rendering sensors).

**Commissioning:** isolated velocity/turn profile with independent simulator world-pose measurements; this first short drive does not use the contribution's algorithm; the missions at the top of this page do. The intended mission is not the commissioning pass criterion.

**Authentic dataset candidates:** Dingo LiDAR; SCAND. See the parent contribution for retained evidence; this robot directory does not assert acquisition or physical deployment.

**Research gate:** Evaluate belief risk and collision outcomes.

Run from the repository root using the [fleet guide](../../../robots/README.md). [Fleet CI and visual trace artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml). A schematic is not a simulator screenshot; the workflow retains actual odometry/world-pose traces separately.

## Observed ROS 2 / Gazebo commissioning — 2026-12-14

![Measured Aegis trajectory and speed from Gazebo](measured_commissioning.svg)

**PASS** — displacement 0.5544 m, yaw change 0.6086 rad, 101 world-pose samples, 101 wheel odometry messages, 108 IMU messages. Bounded commissioning profile, not execution of the original contribution-specific algorithm. The plot is derived from the downsampled actual Gazebo world poses logged by CI; no artificial replacement trajectory.

[Observed trace and report](measured_commissioning.json) · [Exact CI job](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/job/151662471262) · [Raw artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16753839005). Source revision: `f7f8b4ec4c8e1d27caa84d7075e6b39c2fb7da7a`. These are simulated sensor measurements, not physical robot data.

## Experimental evidence — failed native mission

![Native route versus observed Gazebo trajectory](native_mission_observed.svg)

**FAIL at the original 0.25 m independent world-position acceptance threshold.** The controller's wheel-odometry waypoints reached 7/7, but the actual simulated final position error was 0.2830 m. original belief-space A* with declared synthetic additive covariance. This is a genuine executed negative result, not a successful mission or physical robot test. The gap indicates a tracking/odometry discrepancy; its cause has not yet been isolated.

[Observed mission trace](native_mission_observed.json) · [Exact run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49293212402)

## Executed contribution mission — 2026-12-14

![Observed actual simulated mission](native_mission_wheel_imu.svg)

**PASS** — 7/7 waypoints; independent final error 0.0765 m below the unchanged 0.250 m criterion. Wheel/IMU feedback and revised bounded tracker; earlier wheel-only negative result retained. original belief-space A* with declared synthetic additive covariance.

[Observed evidence](native_mission_wheel_imu.json) · [Successful run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299735764) · [Raw artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299735764/artifacts/16757706878). Simulated robot experiment, not physical data or cross-world efficacy.

## Dedicated ROS 2 navigation candidate

[Shared dedicated robot bringup](../../../scripts/dedicated_robot/README.md) generates the C03 Aegis SDF/URDF, sensor bridge, TF, SLAM and Nav2 configuration from this robot's own model. Baseline Nav2 is for common-stack commissioning only; it does not replace or validate this contribution's research algorithm. No physical robot is claimed.

## Dedicated 1080-ray mission evidence

Dedicated Aegis live SLAM and native contribution belief-space planner via FollowPath passed: status 4/error 0, terminal map error 0.099479 m, odometry displacement 0.787284 m. The overall CI job was cancelled during bag shutdown; the MCAP is incomplete. Additive uncertainty is not calibrated.

[Verified artifact inspection and limits](../../../scripts/dedicated_robot/README.md#observed-dedicated-closed-loop-missions-with-1080-ray-lidar).

---

## Navigation

- [DynNav project root](../../../README.md)
- [Parent directory guide](../README.md)
