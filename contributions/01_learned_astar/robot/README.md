# C01 — Atlas research robot

## Recorded Gazebo motion · C01

![C01 Gazebo](rendered.gif)

Five observed camera frames. Motion commissioning recorded scan × 28. The shared batch MCAP contains 4015 messages. This simulation checks motion and sensors only.

[Frame](rendered.png) · [Trajectory](rendered.csv) · [Metadata](rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16759591702)

[Neural ERGO reached 8/8 waypoints with 0.0574 m final error](../../../robots/atlas_run_49312365680.json) · [Run 49312365680](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49312365680)

### Actual Gazebo Harmonic rendering and ROS bag — 2026-12-14

![Atlas actual Gazebo overhead camera frame](gazebo_scene.png)

**PASS — rendered sensor commissioning.** Sensor counts during the motion check: scan: 27. MCAP bag: 2739 messages for the batch. The PNG is from an independent simulator observer camera, with SHA-256 verified on decoded bytes. Not a physical robot photograph or validation of the full autonomous mission.

[Image and sensor provenance](gazebo_rendered_evidence.json) · [ROS bag and full artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299634657/artifacts/16759785742)


![Atlas model and intended architecture](overview.svg)

**Intended contribution-specific mission:** A* route selection in a maze. Επιλέγει διαδρομή με learned A* σε λαβύρινθο.

**Model:** [SDF](model.sdf). Differential-drive chassis 0.44 × 0.30 m, sensors imu, lidar. Separate ROS 2 / Gazebo topics under `/model/c01/` (cmd_vel, odometry, ground_truth, imu and configured rendering sensors).

**Commissioning:** isolated velocity/turn profile with independent simulator world-pose measurements; the original contribution algorithm is not yet connected to this commissioning driver. The intended mission is not the commissioning pass criterion.

**Authentic dataset candidates:** LILocBench; independent recorded LiDAR maps. See the parent contribution for retained evidence; this robot directory does not assert acquisition or physical deployment.

**Research gate:** Compare cost and expansions to Dijkstra.

Run from the repository root using the [fleet guide](../../../robots/README.md). [Fleet CI and visual trace artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml). A schematic is not a simulator screenshot; the workflow retains actual odometry/world-pose traces separately.

## Observed ROS 2 / Gazebo commissioning — 2026-12-14

![Measured Atlas trajectory and speed from Gazebo](measured_commissioning.svg)

**PASS** — displacement 0.4701 m, yaw change 0.4959 rad, 101 world-pose samples, 101 wheel odometry messages, 107 IMU messages. Bounded commissioning profile, not execution of the original contribution-specific algorithm. The plot is derived from the downsampled actual Gazebo world poses logged by CI; no artificial replacement trajectory.

[Observed trace and report](measured_commissioning.json) · [Exact CI job](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/job/151662471262) · [Raw artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16753839005). Source revision: `f7f8b4ec4c8e1d27caa84d7075e6b39c2fb7da7a`. These are simulated sensor measurements, not physical robot data.

## Native contribution mission: observed negative result

![Native route versus observed Gazebo trajectory](native_mission_observed.svg)

**FAIL at the original 0.25 m independent world-position acceptance threshold.** The controller's wheel-odometry waypoints reached 8/8, but the actual simulated final position error was 0.2671 m. original ERGO exact A* with no neural checkpoint. This is a genuine executed negative result, not a successful mission or physical robot test. The gap indicates a tracking/odometry discrepancy; its cause has not yet been isolated.

[Observed mission trace](native_mission_observed.json) · [Exact run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49293212402)

## Executed contribution mission — 2026-12-14

![Observed actual simulated mission](native_mission_wheel_imu.svg)

**PASS** — 8/8 waypoints; independent final error 0.0611 m below the unchanged 0.250 m criterion. Wheel/IMU feedback and revised bounded tracker; earlier wheel-only negative result retained. original ERGO exact A* with no neural checkpoint.

[Observed evidence](native_mission_wheel_imu.json) · [Successful run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299735764) · [Raw artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299735764/artifacts/16757706878). Simulated robot experiment, not physical data or cross-world efficacy.
