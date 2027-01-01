# Unified simulation entry point (development candidate)

This replaces the RViz-only placeholder with the upstream Jazzy TurtleBot3 Gazebo launch, optional live SLAM Toolbox, Nav2 and an optional existing DynNav C++ global planner. The default is the unmodified upstream planner; the DynNav mode replaces the planner under the default behavior-tree ID GridBased. The native C01 ERGO and matched Manhattan modes are also available; this does not automatically activate C02–C26. Existing benchmark protocols are unchanged.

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

C01 simulation-only modes: `planner:=c01_ergo` or `planner:=c01_manhattan`. The `c01_shadow` mode preserves the baseline BT planner and adds explicit planning-only C01 IDs. The [native C01 CI](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670615) passed the Jazzy build, 30 tests and 10 action checks on a synthetic costmap. The [full SLAM/Nav2 Gazebo run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670692) remains a separate commissioning gate. See the [C01 guide](../../../contributions/01_learned_astar/NATIVE_NAV2_COMMISSIONING.md). No physical motion is claimed.

## Staged startup candidate (simulation only)

The first C01 native Gazebo run loaded the ERGO plugin but the lifecycle manager aborted during controller activation. The [retained failure](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670692/artifacts/16786421757) is not a planning or motion success. The unified CI now tests `autostart:=False` followed by explicit startup after valid clock, scan, odometry and odom TF, then SLAM map/TF and navigation lifecycle. The simulation-only startup helper records each completed stage and fails on rejected transitions; the original strict readiness/navigation gates are unchanged. The ordinary launch default remains autostart True. This is a proposed remedy, not a confirmed fix or physical-robot procedure.

For the two C01 modes the commissioning goal selector also reads the actual raw master costmap and requires an independent four-connected zero-cost route before choosing an otherwise eligible SLAM corridor. The original clearance, action result, displacement and terminal-error gates are unchanged. The external readback is retained with geometry and SHA-256; it is not proof of internal snapshot identity. The baseline and C00 modes retain their existing goal selection, so these runs are commissioning checks, not matched comparative efficacy trials.

### Staged startup follow-up

[First staged baseline attempt](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49345743853/artifacts/16786138285) reached clock/scan/odom/TF and SLAM map readiness but timed out during the map-saver manager startup request; navigation remained unconfigured. The independent occupancy exporter does not require the map saver service, so the revised candidate omits that nonessential lifecycle dependency and names the timed-out service in its evidence. This does not bypass the navigation manager or relax the full navigation gate. [Earlier native Manhattan run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670692/artifacts/16786013257) passed readiness, but navigation aborted with error 208; displacement 0.330300 m, terminal map error 0.616343 m. These failures are retained; no success claim.

---

## Navigation

- [DynNav project root](../../../README.md)
