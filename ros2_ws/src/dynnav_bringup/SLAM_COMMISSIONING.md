# Live SLAM commissioning gate (prospective)

The focused workflow [unified-slam-commissioning](../../../.github/workflows/unified-slam-commissioning.yml) builds the two packages and independently launches baseline and DynNav modes in fresh headless Gazebo environments. The read-only probe checks advancing clock, recent valid laser scans and odometry, nonempty live occupancy map, TF connectivity, Nav2 lifecycle states and the navigation action server. The workflow saves and hashes the live map and parameter snapshot. It intentionally does not command a navigation goal, measure accuracy, compare planner performance, or establish safety. These require subsequent controlled paired execution and independent reference measurements.

At merged SHA `82818e9348a1930861159a8ad33daa63daf23c07`, the planner configuration test was executed locally on Python 3.13.5 / pytest 9.0.2 (1 passed), matching Git blob identities of the implementation and test. Local ROS 2, Gazebo and colcon were absent. Prior PR #378 Actions runs reported failure without recorded steps in inspected jobs; one logs request returned BlobNotFound. The new workflow is a commissioning candidate, not passed simulation evidence.

Run from repository root in an isolated ROS domain after building and sourcing the workspace:

```bash
ros2 launch dynnav_bringup dynnav_turtlebot3.launch.py slam:=True headless:=True use_rviz:=False planner:=baseline
# Separate sourced terminal, same ROS domain:
python3 ros2_ws/src/dynnav_bringup/scripts/probe_live_slam.py --out /tmp/readiness.json
ros2 run nav2_map_server map_saver_cli -f /tmp/dynnav_map --ros-args -p use_sim_time:=true
```

Repeat in a new process with planner:=dynnav. A pass is a readiness check, not a goal-execution test. Do not connect this simulation to a physical robot domain.
