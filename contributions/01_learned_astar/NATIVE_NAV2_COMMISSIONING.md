# C01 native Nav2 candidate: physical commissioning preparation

Status: implementation candidate, not hardware evidence. No physical robot was connected.
The C01 plugin is independent of the C00 history-aware planner. It uses the seed-11
LILocBench Atlas MLP from experiments/recorded_pilots/atlas.json (Git blob 1c2ed10296f3aff8eb09341e5682998a66e4b6f6),
the same feature scaling and secondary priority as atlas_checkpoint.py. The model
is compiled into the plugin; no PyTorch dependency and no fallback. Inference is
lazy per insertion rather than the previous eager vectorized batch. Numerical
tie ordering can differ across floating-point implementations. No runtime benefit
or cross-site efficacy is claimed. The primary f=g+Manhattan and four-connected
unit edges preserve grid shortest-path cost; they do not prove physical safety.

Build (Ubuntu 24.04 / Jazzy):
```bash
source /opt/ros/jazzy/setup.bash
rosdep install --from-paths ros2_ws/src/dynnav_nav2_cpp --ignore-src --rosdistro jazzy -r -y
colcon build --base-paths ros2_ws/src/dynnav_nav2_cpp --packages-select dynnav_nav2_cpp
source install/setup.bash
colcon test --packages-select dynnav_nav2_cpp
colcon test-result --verbose
```

Merge the following into a reviewed complete Nav2 parameter file, not a standalone
bringup configuration. Keep the existing default planner and BT unchanged.
Explicitly select C01 or C01Manhattan in planning-only ComputePathToPose tests.

```yaml
planner_server:
  ros__parameters:
    planner_plugins: ["GridBased", "C01", "C01Manhattan"]
    GridBased:
      plugin: "nav2_navfn_planner::NavfnPlanner"
    C01:
      plugin: "dynnav_nav2_cpp::C01ErgoPlanner"
      learned: true
    C01Manhattan:
      plugin: "dynnav_nav2_cpp::C01ErgoPlanner"
      learned: false
```

Both modes reject all nonzero costmap values, including unknown and inflation.
This is intentionally conservative and may refuse reachable routes; footprint,
localization and costmap settings must be reviewed on the named platform. Search
runs on a locked snapshot, checks cancellation, rejects changed geometry and
rechecks route cells. It does not ensure the future costmap is unchanged,
kinodynamic feasibility, physical stopping, or real-time scheduling.

Before hardware: native Jazzy plugin load and tests; actual planner-server
ComputePathToPose parity; isolated Gazebo Nav2 closed-loop; authorized onsite
shadow mode (no controller goals); independent safety review; then supervised
physical trials following PHYSICAL_ROBOT_PROTOCOL.md. Do not send velocity or
navigation commands from CI. Record actual failures and preserve original bags.
Hardware platform/firmware, measured footprint, limits, independent emergency
stop, map calibration and operator approval remain missing.
