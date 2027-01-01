<h1 align="center">Atlas · C01</h1>
<p align="center">Differential-drive research platform · ROS 2 / Gazebo</p>

<p align="center"><img src="overview.svg" width="640" alt="Atlas engineering schematic"></p>

Atlas is a **simulated differential-drive research platform** for C01 ERGO
(learned tie-breaking in optimal A*). It is not a fabricated physical robot.
The current SDF is a primitive-geometry engineering prototype, not a finished
mechanical design.

[Contribution](../README.md) · [Ελληνικά](../README_GR.md) · [Native Nav2 integration](../NATIVE_NAV2_COMMISSIONING.md) · [Physical validation protocol](../PHYSICAL_ROBOT_PROTOCOL.md)

<!-- closed-loop:start -->

## What its algorithm does in Gazebo

- **ROS 2 mission:** its learned A* plans the route as a Nav2 plugin, and the robot drives it. Finished in [10 of 10 repetitions](../../../results/mission_repeats/RESULTS.md).

Simulation only; no physical robot.

<!-- closed-loop:end -->

## System architecture and validation status

| Component | Current evidence |
|---|---|
| Dedicated Atlas body, wheels, LiDAR and IMU | Implemented in [model.sdf](model.sdf); sensor and motion checks in Gazebo |
| Learned ERGO on Atlas | PASS on a known synthetic grid, using ROS 2 wheel/IMU feedback and a dedicated waypoint tracker |
| Native C++ Nav2 GlobalPlanner | PASS in isolated ROS 2 Jazzy planner-server tests; independent of the Atlas chassis |
| Live SLAM + Nav2 integration | Tested separately on **TurtleBot3**, not the Atlas SDF; C01 closed-loop success not yet verified |
| Full Atlas SLAM + Nav2 + learned ERGO | Preliminary short dedicated mission succeeded; incomplete CI recording, independent scoring pending |
| Fabricated physical Atlas | No hardware connected; zero physical trials |

## Mechanical and sensor specification

[Open SDF](model.sdf) · [Design schematic](overview.svg)

| Parameter | SDF value |
|---|---|
| Chassis box | 0.44 × 0.30 × 0.10 m |
| Chassis mass | 3 kg (excluding wheels and caster) |
| Drive | Two independently driven wheels, passive rear caster |
| Wheel radius / track | 0.085 m / 0.365 m |
| 2D LiDAR | 180 samples, 5 Hz, 0.08–8 m |
| IMU | 20 Hz |
| Wheel odometry | 20 Hz |

Gazebo topics are namespaced under `/model/c01/`: `cmd_vel`, `odometry`,
`wheel_tf`, `scan`, `imu`, `ground_truth` and `truth_tf`.
World-pose ground truth is for independent simulator scoring, not a
physical sensor or the intended navigation input.

## Experimental evidence — known-map Atlas mission

The trained seed-11 LILocBench MLP was used only for tie-breaking in ERGO.
A ROS 2 wheel/IMU waypoint tracker executed the path in Gazebo.
The independent simulator world-pose acceptance gate passed.

| Metric | Result |
|---|---:|
| Waypoints reached | 8/8 |
| Independent final position error | 0.057413 m |
| Dijkstra optimal cost | 8 unit edges |
| ERGO expansions | 12 |
| Neural inference batches | 1 |
| Physical trials | 0 |

[Measured report](../../../robots/atlas_run_49312365680.json) · [Exact run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49312365680) · [Checkpoint integration](../../../scripts/research_missions/atlas_checkpoint.py)

This is a dedicated Atlas known-map mission, **not** SLAM-based autonomous
Nav2 navigation. The report does not establish a timing advantage or
generalization to real environments.

## Separate integration track — TurtleBot3

The native [C01 C++ search](../../../ros2_ws/src/dynnav_nav2_cpp/include/dynnav_nav2_cpp/c01_ergo_search.hpp)
and [Nav2 plugin](../../../ros2_ws/src/dynnav_nav2_cpp/src/c01_ergo_planner.cpp)
passed 30 native tests, 10 action checks, three costmap tests and the
planning-only shadow probe on a fixed synthetic grid.
[Verified Jazzy run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49344765007).

The live-SLAM simulation launch currently uses TurtleBot3. Earlier C01
full-stack runs failed either lifecycle startup or navigation. See the
[commissioning evidence](../../../ros2_ws/src/dynnav_bringup/README.md)
and [latest candidate workflow](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49347247093).
Do not transfer those results to the dedicated Atlas chassis.

## Recorded Gazebo motion · C01

The earlier five-frame GIF and the overhead PNG are authentic 320 × 240
simulator camera observations of a short sensor/motion check. They are
not a continuous autonomous mission video or a physical robot photograph.

[Five-frame GIF](rendered.gif) · [Frame](rendered.png) · [Overhead image](gazebo_scene.png) · [Trajectory](rendered.csv) · [Frame provenance](rendered.json) · [Overhead provenance](gazebo_rendered_evidence.json) · [Batch ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16759591702) · [Overhead run artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299634657/artifacts/16759785742)

## Observed ROS 2 / Gazebo commissioning — 2026-12-14

Bounded motion: 0.4701 m displacement, 0.4959 rad yaw change, 101
world-pose and wheel-odometry samples, 107 IMU samples.
[Report](measured_commissioning.json) · [Plot](measured_commissioning.svg) · [Raw artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16753839005).

## Native contribution mission: observed negative result

Earlier nonlearned ERGO wheel-only run: FAIL, independent final error
0.2671 m against a 0.25 m gate.
[Trace](native_mission_observed.json) · [Plot](native_mission_observed.svg) · [Run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49293212402).

## Executed contribution mission — 2026-12-14

Earlier nonlearned ERGO wheel/IMU run: PASS 8/8, final error 0.0611 m
against the same 0.25 m gate.
[Trace](native_mission_wheel_imu.json) · [Plot](native_mission_wheel_imu.svg) · [Run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299735764) · [Raw artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299735764/artifacts/16757706878).

## Reproduce and complete the integration

Use the [fleet guide](../../../robots/README.md#run-one-or-more-robots)
to reproduce the dedicated Atlas simulation and bounded motion test.
The next engineering task is a dedicated Atlas ROS 2 bringup: model
spawn, ROS-Gazebo bridge, timestamped scan and odometry, TF tree,
SLAM Toolbox, platform-specific footprint/costmap, native C01 Nav2
planner, controller and RViz2. Validate the complete chain in an isolated
simulation and preserve failed as well as successful runs before
considering physical commissioning.

## Dedicated ROS 2 navigation candidate

[Shared dedicated robot bringup](../../../scripts/dedicated_robot/README.md) generates the C01 Atlas SDF/URDF, sensor bridge, TF, SLAM and Nav2 configuration from this robot's own model. C01 selects the native learned ERGO planner. A later short dedicated mission is documented below; complete runtime validation remains pending. No physical robot is claimed.

## Preliminary mechanical CAD

[Parametric STEP and STL generator](../../../robots/mechanical/README.md) now defines packaging CAD for Atlas and the entire C01–C26 fleet. The design is not released for fabrication: motor/caster mounts, actual component selection, structural checks, wiring and physical tests remain open. The CAD variant is separate from the current Gazebo model.

## Dedicated 1080-ray mission evidence

Dedicated Atlas live SLAM and native learned C++ Nav2 NavigateToPose passed the short mission: status 4/error 0, terminal map error 0.084577 m, wheel-odometry displacement 0.780677 m. Seven actual learned planner traces were retained. The overall CI job was cancelled during bag shutdown; no complete bag, world-pose scoring or comparative/physical result is claimed.

[Verified artifact inspection and limits](../../../scripts/dedicated_robot/README.md#observed-dedicated-closed-loop-missions-with-1080-ray-lidar).

---

## Navigation

- [DynNav project root](../../../README.md)
- [Parent directory guide](../README.md)
