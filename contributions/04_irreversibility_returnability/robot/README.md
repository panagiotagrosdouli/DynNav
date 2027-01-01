<h1 align="center">Odysseus · C04</h1>
<p align="center">Returnability research platform · ROS 2 / Gazebo</p>

<p align="center"><img src="overview.svg" width="640" alt="Odysseus engineering schematic"></p>

*Simulated platform schematic, not physical hardware.*

<!-- closed-loop:start -->

## What its algorithm does in Gazebo

- **ROS 2 mission:** the robot drives a route that C04 planned on the live map. Finished in [10 of 10 repetitions](../../../results/mission_repeats/RESULTS.md).

Simulation only; no physical robot.

<!-- closed-loop:end -->

## Evaluation overview

| Configuration | Independent terminal error |
|---|---:|
| Wheel-only mission (failed) | 0.6162 m |
| Revised wheel/IMU mission (passed) | 0.0535 m |

Both use the same 0.250 m acceptance threshold. The revised tracker and feedback changed together; the comparison does not isolate a causal effect of either.

Odysseus is a simulated differential-drive platform for outbound and return navigation experiments.

[Research contribution](../README.md) · [Ελληνικά](../README_GR.md) · [SDF model](model.sdf)

## Experimental scope

Evaluate return feasibility and independently measured terminal position. Successful return on a static map does not establish robustness to action-triggered topology changes. Motion commissioning is distinct from algorithm-specific evaluation.

## Recorded Gazebo motion · C04

![C04 Gazebo](rendered.gif)

Five observed camera frames. Motion commissioning recorded scan × 28. The shared batch MCAP contains 4015 messages. This simulation checks motion and sensors only.

[Frame](rendered.png) · [Trajectory](rendered.csv) · [Metadata](rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16759591702)

## Platform architecture

![Odysseus model and intended architecture](overview.svg)

**Intended contribution-specific mission:** Preserve a route back to base. Διατηρεί εφικτή διαδρομή επιστροφής.

**Model:** [SDF](model.sdf). Differential-drive chassis 0.50 × 0.30 m, sensors imu, lidar. Separate ROS 2 / Gazebo topics under `/model/c04/` (cmd_vel, odometry, ground_truth, imu and configured rendering sensors).

**Commissioning:** isolated velocity/turn profile with independent simulator world-pose measurements; this first short drive does not use the contribution's algorithm; the missions at the top of this page do. The intended mission is not the commissioning pass criterion.

**Authentic dataset candidates:** Dingo map changes; new physical intervention logs. See the parent contribution for retained evidence; this robot directory does not assert acquisition or physical deployment.

**Research gate:** Compare activated closure and safe-return outcomes.

Run from the repository root using the [fleet guide](../../../robots/README.md). [Fleet CI and visual trace artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml). A schematic is not a simulator screenshot; the workflow retains actual odometry/world-pose traces separately.

## Observed ROS 2 / Gazebo commissioning — 2026-12-14

![Measured Odysseus trajectory and speed from Gazebo](measured_commissioning.svg)

**PASS** — displacement 0.5960 m, yaw change 0.6647 rad, 101 world-pose samples, 101 wheel odometry messages, 108 IMU messages. Bounded commissioning profile, not execution of the original contribution-specific algorithm. The plot is derived from the downsampled actual Gazebo world poses logged by CI; no artificial replacement trajectory.

[Observed trace and report](measured_commissioning.json) · [Exact CI job](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/job/151662471262) · [Raw artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16753839005). Source revision: `f7f8b4ec4c8e1d27caa84d7075e6b39c2fb7da7a`. These are simulated sensor measurements, not physical robot data.

## Experimental evidence — failed return mission

![Native route versus observed Gazebo trajectory](native_mission_observed.svg)

**FAIL at the original 0.25 m independent world-position acceptance threshold.** The controller's wheel-odometry waypoints reached 10/10, but the actual simulated final position error was 0.6162 m. Outward error 0.2246 m; return failed the threshold. original hard-capped returnability map and soft I/R A*. This is a genuine executed negative result, not a successful mission or physical robot test. The gap indicates a tracking/odometry discrepancy; its cause has not yet been isolated.

[Observed mission trace](native_mission_observed.json) · [Exact run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49293212402)

## Executed contribution mission — 2026-12-14

![Observed actual simulated mission](native_mission_wheel_imu.svg)

**PASS** — 10/10 waypoints; independent final error 0.0535 m below the unchanged 0.250 m criterion. Wheel/IMU feedback and revised bounded tracker; earlier wheel-only negative result retained. original hard-capped returnability map and soft I/R A*.

[Observed evidence](native_mission_wheel_imu.json) · [Successful run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299735764) · [Raw artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299735764/artifacts/16757706878). Simulated robot experiment, not physical data or cross-world efficacy.

## Dedicated ROS 2 navigation candidate

[Shared dedicated robot bringup](../../../scripts/dedicated_robot/README.md) generates the C04 Odysseus SDF/URDF, sensor bridge, TF, SLAM and Nav2 configuration from this robot's own model. Baseline Nav2 is for common-stack commissioning only; it does not replace or validate this contribution's research algorithm. No physical robot is claimed.

## Dedicated 1080-ray mission evidence

Dedicated Odysseus outward leg passed; return failed progress (status 6/error 105, terminal map error 0.175206 m). The overall mission failed, and the bag was incomplete. No changed-topology or hardware result is claimed.

[Verified artifact inspection and limits](../../../scripts/dedicated_robot/README.md#observed-dedicated-closed-loop-missions-with-1080-ray-lidar).

---

## Navigation

- [DynNav project root](../../../README.md)
- [Parent directory guide](../README.md)
