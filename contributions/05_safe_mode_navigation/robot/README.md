<h1 align="center">Sentinel · C05</h1>
<p align="center">Runtime supervision research platform · ROS 2 / Gazebo</p>

<p align="center"><img src="overview.svg" width="640" alt="Sentinel engineering schematic"></p>

*Simulated platform schematic, not physical hardware.*

<!-- closed-loop:start -->

## What its algorithm does in Gazebo

- **ROS 2 mission:** the robot stands still while C05 watches the live lidar, also when the scans stop. Finished in [10 of 10 repetitions](../../../results/mission_repeats/RESULTS.md).
- **Drive of its own:** the robot must pass a crossing person without touching. C05 decides: speed, from the risk that the lidar sees. Done in 18 of 20 scenes; the plain alternative (full speed) in 0. [All robots](../../../results/closed_loop/RESULTS.md) · [run it](../../../scripts/closed_loop/README.md)
- **Against a stronger simple method** (stop while anything in front is nearer than 1 m): 47 of 50 new scenes, the simple method 50. No advantage in finishing the job was shown. [Third series](../../../results/closed_loop_strong/README.md)

Simulation only; no physical robot.

<!-- closed-loop:end -->

## Evaluation overview

```mermaid
flowchart LR
 A[Sensor observations] --> B[Supervisor]
 B --> C[Velocity command]
 C --> D[Robot dynamics]
 D --> E[Independent stop measurement]
```

Conceptual validation chain. Commanded stop and measured stop are separate outcomes.

Sentinel is a simulated differential-drive platform for supervisory control and fallback-state experiments.

[Research contribution](../README.md) · [Ελληνικά](../README_GR.md) · [SDF model](model.sdf)

## Experimental scope

| Experiment | Reported outcome |
|---|---|
| Synthetic-risk commissioning | Three controller states exercised |
| Gazebo static-wall approach | 167 scans; minimum conservative clearance 0.3172 m |
| Physical stopping response | Not established |

Distinguish commanded velocity from measured motion. The static-wall experiment does not establish collision avoidance across environments.

## Recorded Gazebo motion · C05

![C05 Gazebo](rendered.gif)

Five observed camera frames. Motion commissioning recorded scan × 27. The shared batch MCAP contains 4096 messages. This simulation checks motion and sensors only.

[Frame](rendered.png) · [Trajectory](rendered.csv) · [Metadata](rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16757482660)

### Actual Gazebo Harmonic rendering and ROS bag — 2026-12-14

![Sentinel actual Gazebo overhead camera frame](gazebo_scene.png)

**PASS — rendered sensor commissioning.** Sensor counts during the motion check: scan: 27. MCAP bag: 2739 messages for the batch. The PNG is from an independent simulator observer camera, with SHA-256 verified on decoded bytes. Not a physical robot photograph or validation of the full autonomous mission.

[Image and sensor provenance](gazebo_rendered_evidence.json) · [ROS bag and full artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299634657/artifacts/16759785742)

## Platform architecture

![Sentinel model and intended architecture](overview.svg)

**Intended contribution-specific mission:** Switch speed and stop under risk. Μειώνει ταχύτητα και σταματά σε κρίσιμο κίνδυνο.

**Model:** [SDF](model.sdf). Differential-drive chassis 0.52 × 0.30 m, sensors imu, lidar. Separate ROS 2 / Gazebo topics under `/model/c05/` (cmd_vel, odometry, ground_truth, imu and configured rendering sensors).

**Commissioning:** isolated velocity/turn profile with independent simulator world-pose measurements; the original C05 controller receives a declared synthetic risk sequence during commissioning. The intended mission is not the commissioning pass criterion.

**Authentic dataset candidates:** Dingo; commissioned stop trials. See the parent contribution for retained evidence; this robot directory does not assert acquisition or physical deployment.

**Research gate:** Measure actual stop response and clearance.

Run from the repository root using the [fleet guide](../../../robots/README.md). [Fleet CI and visual trace artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml). A schematic is not a simulator screenshot; the workflow retains actual odometry/world-pose traces separately.

## Observed ROS 2 / Gazebo commissioning — 2026-12-14

![Measured Sentinel trajectory and speed from Gazebo](measured_commissioning.svg)

**PASS** — displacement 0.3020 m, yaw change 0.1150 rad, 101 world-pose samples, 101 wheel odometry messages, 108 IMU messages. Original C05 state machine exercised all three states under declared synthetic risk; not a LiDAR-triggered obstacle trial. The plot is derived from the downsampled actual Gazebo world poses logged by CI; no artificial replacement trajectory.

[Observed trace and report](measured_commissioning.json) · [Exact CI job](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/job/151662471262) · [Raw artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16753839005). Source revision: `f7f8b4ec4c8e1d27caa84d7075e6b39c2fb7da7a`. These are simulated sensor measurements, not physical robot data.

## Executed contribution mission — 2026-12-14

![Observed actual simulated mission](lidar_safety_mission.svg)

**PASS** — 167 actual Gazebo LiDAR scans; conservative minimum body clearance 0.3172 m; final command 0.000 m/s. All three original states, measured stopped speed below 0.04 m/s.

[Observed evidence](lidar_safety_mission.json) · [Successful run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300150589) · [Raw artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300150589/artifacts/16759771206). Simulated robot experiment, not physical data or cross-world efficacy.

## Dedicated ROS 2 navigation candidate

[Shared dedicated robot bringup](../../../scripts/dedicated_robot/README.md) generates the C05 Sentinel SDF/URDF, sensor bridge, TF, SLAM and Nav2 configuration from this robot's own model. Baseline Nav2 is for common-stack commissioning only; it does not replace or validate this contribution's research algorithm. No physical robot is claimed.

## Dedicated live C05 diagnostics — verified

[Actual Sentinel Gazebo/ROS2 run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49367171221/artifacts/16798103638) passed nine diagnostic checks, forwarded 24 actual simulated LiDAR scans, observed all three controller states, and detected the deliberate diagnostic relay dropout in 2.012266 s. No velocity output or measured physical braking. [Evidence details](../../../scripts/dedicated_robot/README.md#c05-dedicated-live-diagnostic-candidate).

---

## Navigation

- [DynNav project root](../../../README.md)
- [Parent directory guide](../README.md)
