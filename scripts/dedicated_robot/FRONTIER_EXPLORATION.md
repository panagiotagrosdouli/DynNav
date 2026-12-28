# Live SLAM frontier exploration

The controller in `frontier_explorer_node.py` connects the existing DynNav SLAM/Nav2
stack to a conservative frontier baseline. It subscribes to the live `/map`,
looks up `map -> base_link`, selects a reachable known-free approach cell next
to unknown space, and sends a `nav2_msgs/action/NavigateToPose` goal.

It never publishes `/cmd_vel`, never uses Gazebo/world ground truth, and never
treats unknown cells as free. A goal is accepted only when the complete
configured square clearance neighbourhood is known free.

## Run in the isolated simulation

Start the dedicated robot and staged SLAM/Nav2 readiness process as described in
the parent README, then run:

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
export ROS_DOMAIN_ID=76 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
python3 ros2_ws/src/dynnav_bringup/scripts/frontier_explorer_node.py \
  --clearance 0.25 --max-goals 5 --timeout 300 --out /tmp/dynnav-frontier.json
```

For a single goal, add `--once`. The JSON report records every selected cell,
world-frame target, Nav2 status, and any bounded failure. A successful report
means that Nav2 accepted and completed the requested goals in that running
simulation; it is not a physical-robot trial or a safety certification.

The node is intentionally robot-agnostic. For a robot whose base frame is
different, pass `--base-frame base_footprint` (or the frame exposed by its TF
tree). The same controller can be used with a real robot only after the
operator has independently validated TF, map resolution, footprint/clearance,
localization, obstacle layers, emergency stop, and velocity limits.
