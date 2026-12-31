# Gazebo evidence

[Phase 2 Gazebo missions, mapping and training results](../PHASE2_RESULTS.md)

## Phase 1 snapshot

The [fleet snapshot](https://github.com/panagiotagrosdouli/DynNav/tree/23ca631ebf945f6232655a64dc305258106602c0) contains 26 measured commissioning JSON files, four rendered sensor reports (C01/C05/C11/C23), planner reports for C01/C03/C04/C07 and LiDAR safety reports for C05/C18. Earlier planner reports and revised wheel/IMU runs are separate observations. See the [per-track paths](../research_tasks.json).

Atlas reached 8/8 waypoints with a reported 0.061 m final error in the wheel/IMU record. The earlier mission used classical planning. The new checkpoint has not controlled that robot. C07 view scoring and the safety wall trials are bounded proxies. Artifact downloads and bag integrity need independent verification.

This Debian 13 host lacks ros2, gz, colcon, /opt/ros and Docker. No new simulation, sensor capture or reconstruction was executed here.
