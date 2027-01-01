<h1 align="center">Scout · C07</h1>
<p align="center">Active exploration · ROS 2 / Gazebo</p>

<p align="center"><img src="overview.svg" width="640" alt="Scout engineering schematic"></p>

*Simulated platform schematic, not physical hardware.*

<!-- closed-loop:start -->

## What its algorithm does in Gazebo

- **ROS 2 mission:** the robot drives to a view that C07 chose on the live map. Finished in [10 of 10 repetitions](../../../results/mission_repeats/RESULTS.md).

Simulation only; no physical robot.

<!-- closed-loop:end -->

## Research architecture

```mermaid
flowchart LR
 A[LiDAR and RGB observations] --> B[Candidate viewpoints]
 B --> C[Gain and return feasibility scoring]
 C --> D[Route execution]
 D --> E[Coverage and return evaluation]
```

Conceptual research architecture, not evidence of integrated unknown-map exploration.

Scout is a simulated differential-drive platform equipped with LiDAR, IMU and RGB sensing.

[Research contribution](../README.md) · [Ελληνικά](../README_GR.md) · [SDF model](model.sdf)

## Experimental scope

| Known-map mission | Independent terminal error |
|---|---:|
| Earlier wheel-only run (failed) | 0.2806 m |
| Revised wheel/IMU run (passed) | 0.0610 m |
| Acceptance threshold | 0.250 m |

These results assess route execution, not measured information gain. Future exploration evaluation should report map coverage, observation gain, travel cost and return outcomes under matched conditions.

## Recorded Gazebo motion · C07

![C07 Gazebo](rendered.gif)

Five observed camera frames. Motion commissioning recorded scan × 27, rgb × 16. The shared batch MCAP contains 4096 messages. This simulation checks motion and sensors only.

[Frame](rendered.png) · [Trajectory](rendered.csv) · [Metadata](rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16757482660)

## Platform architecture

![Scout model and intended architecture](overview.svg)

**Intended contribution-specific mission:** Explore informative viewpoints. Εξερευνά θέσεις με υψηλό πληροφοριακό κέρδος.

**Model:** [SDF](model.sdf). Differential-drive chassis 0.46 × 0.32 m, sensors imu, lidar, rgb. Separate ROS 2 / Gazebo topics under `/model/c07/` (cmd_vel, odometry, ground_truth, imu and configured rendering sensors).

**Commissioning:** isolated velocity/turn profile with independent simulator world-pose measurements; this first short drive does not use the contribution's algorithm; the missions at the top of this page do. The intended mission is not the commissioning pass criterion.

**Authentic dataset candidates:** Dingo; Matterport3D. See the parent contribution for retained evidence; this robot directory does not assert acquisition or physical deployment.

**Research gate:** Compare coverage, gain and returnability.

Run from the repository root using the [fleet guide](../../../robots/README.md). [Fleet CI and visual trace artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml). A schematic is not a simulator screenshot; the workflow retains actual odometry/world-pose traces separately.

## Observed ROS 2 / Gazebo commissioning — 2026-12-14

![Measured Scout trajectory and speed from Gazebo](measured_commissioning.svg)

**PASS** — displacement 0.4698 m, yaw change 0.5480 rad, 101 world-pose samples, 101 wheel odometry messages, 107 IMU messages. Bounded commissioning profile, not execution of the original contribution-specific algorithm. The plot is derived from the downsampled actual Gazebo world poses logged by CI; no artificial replacement trajectory.

[Observed trace and report](measured_commissioning.json) · [Exact CI job](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/job/151662471262) · [Raw artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16753839005). Source revision: `f7f8b4ec4c8e1d27caa84d7075e6b39c2fb7da7a`. These are simulated sensor measurements, not physical robot data.

## Native contribution mission: observed negative result

![Native route versus observed Gazebo trajectory](native_mission_observed.svg)

**FAIL at the original 0.25 m independent world-position acceptance threshold.** The controller's wheel-odometry waypoints reached 2/2, but the actual simulated final position error was 0.2806 m. original safe NBV scoring; known-map view proxy, not measured information gain. This is a genuine executed negative result, not a successful mission or physical robot test. The gap indicates a tracking/odometry discrepancy; its cause has not yet been isolated.

[Observed mission trace](native_mission_observed.json) · [Exact run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49293212402)

## Executed contribution mission — 2026-12-14

![Observed actual simulated mission](native_mission_wheel_imu.svg)

**PASS** — 2/2 waypoints; independent final error 0.0610 m below the unchanged 0.250 m criterion. Wheel/IMU feedback and revised bounded tracker; earlier wheel-only negative result retained. original safe NBV scoring; known-map view proxy, not measured information gain.

[Observed evidence](native_mission_wheel_imu.json) · [Successful run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299735764) · [Raw artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299735764/artifacts/16757706878). Simulated robot experiment, not physical data or cross-world efficacy.

## Dedicated ROS 2 navigation candidate

[Shared dedicated robot bringup](../../../scripts/dedicated_robot/README.md) generates the C07 Scout SDF/URDF, sensor bridge, TF, SLAM and Nav2 configuration from this robot's own model. Baseline Nav2 is for common-stack commissioning only; it does not replace or validate this contribution's research algorithm. No physical robot is claimed.

---

## Navigation

- [DynNav project root](../../../README.md)
- [Parent directory guide](../README.md)
