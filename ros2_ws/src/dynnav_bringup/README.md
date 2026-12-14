# Unified simulation entry point (development candidate)

This replaces the RViz-only placeholder with the upstream Jazzy TurtleBot3 Gazebo launch, optional live SLAM Toolbox, Nav2 and an optional existing DynNav C++ global planner. The default is the unmodified upstream planner; the DynNav mode replaces the planner under the default behavior-tree ID GridBased. This is not a C01 learned-A* integration, and does not automatically activate C02–C26. Existing benchmark protocols are unchanged.

```bash
source /opt/ros/jazzy/setup.bash
rosdep install --from-paths ros2_ws/src/dynnav_bringup ros2_ws/src/dynnav_nav2_cpp --ignore-src --rosdistro jazzy -r -y
colcon build --base-paths ros2_ws/src/dynnav_bringup ros2_ws/src/dynnav_nav2_cpp --packages-select dynnav_bringup dynnav_nav2_cpp
source install/setup.bash
ros2 launch dynnav_bringup dynnav_turtlebot3.launch.py slam:=True planner:=baseline
# In another sourced terminal after mapping:
ros2 run nav2_map_server map_saver_cli -f /tmp/dynnav_map
# Alternative invocation in a separate run:
ros2 launch dynnav_bringup dynnav_turtlebot3.launch.py slam:=True planner:=dynnav
```

Headless: pass `headless:=True use_rviz:=False`. For localization on a saved map, pass `slam:=False map:=/tmp/dynnav_map.yaml` and initialize the pose. Use RViz navigation goals for a visual test, and inspect `/clock`, `/scan`, `/odom`, `/map`, TF map→odom→base_link and Nav2 lifecycle states before sending goals. Keep simulation isolated from hardware networks. Generated complete Nav2 parameters are printed and retained under a unique temporary directory.

Acceptance remains open until native Jazzy build, SLAM map generation, transforms, goal execution, saved map reload and planner comparison have actually run. This change adds a launch/configuration candidate and a unit test; no native ROS run is claimed.
