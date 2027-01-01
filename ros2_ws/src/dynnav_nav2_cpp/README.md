# DynNav Nav2 planners

| Plugin | Use |
|---|---|
| `dynnav_nav2_cpp::DoorAwarePlanner` | Buildings where using a door may shut one. Start with the [guide](../../../docs/DOORS.md) |
| `dynnav_nav2_cpp::DynNavGlobalPlanner` | Cost- and history-aware A* on map cells, described below |
| `dynnav_nav2_cpp::C01ErgoPlanner` | A* with learned tie-breaking for robot C01 |

## DynNav Nav2 Global Planner

`dynnav_nav2_cpp` is a ROS 2 Jazzy/Nav2 global-planner plugin backed by a
deterministic, costmap-aware A* search.

## Implemented behavior

- implements the Jazzy `nav2_core::GlobalPlanner` lifecycle and cancellation API;
- snapshots the Nav2 global costmap under its mutex;
- validates frames and start/goal map bounds;
- rejects lethal goals and never expands lethal cells;
- handles unknown cells according to `allow_unknown`;
- returns a stamped `nav_msgs/msg/Path` in the global costmap frame;
- exposes risk and local-irreversibility weights as plugin parameters;
- raises the standard Nav2 planner exceptions for invalid requests;
- includes deterministic grid-search tests and a pluginlib discovery test.

For a transition into cell `s`, the current implementation minimizes

```text
c(s) = neutral_cost
     + risk_weight * normalized_costmap_cost(s)
     + irreversibility_weight * local_irreversibility(s)
```

`local_irreversibility` combines the deficit in traversable four-connected
escape options with a bottleneck penalty. It is a structural heuristic in
`[0, 1]`; it is not a calibrated probability or a formal viability guarantee.

## Supported platform

- Ubuntu 24.04
- ROS 2 Jazzy
- Nav2 Jazzy
- C++17

The repository CI builds this package in `ros:jazzy-ros-base-noble`, runs the
known-answer search tests, and verifies pluginlib discovery. Gazebo and robot
validation are separate evidence milestones.

## Build and test

```bash
source /opt/ros/jazzy/setup.bash
rosdep install \
  --from-paths ros2_ws/src/dynnav_nav2_cpp \
  --ignore-src --rosdistro jazzy -r -y

colcon build \
  --base-paths ros2_ws/src/dynnav_nav2_cpp \
  --packages-select dynnav_nav2_cpp
source install/setup.bash

colcon test --packages-select dynnav_nav2_cpp
colcon test-result --verbose
```

## Nav2 configuration

Merge [`config/nav2_params.yaml`](config/nav2_params.yaml) into the robot's Nav2
parameters. The required planner-server fragment is:

```yaml
planner_server:
  ros__parameters:
    planner_plugins: ["DynNav"]
    DynNav:
      plugin: "dynnav_nav2_cpp::DynNavGlobalPlanner"
      allow_unknown: true
      lethal_cost_threshold: 253
      neutral_cost: 1.0
      risk_weight: 4.0
      irreversibility_weight: 4.0
      unknown_risk: 0.5
      max_iterations: 0
```

`max_iterations: 0` means unlimited. The Manhattan heuristic remains
admissible because every transition costs at least `neutral_cost`.

## Evidence boundary

This plugin uses one costmap snapshot per planning request. Replanning is
triggered by Nav2, not by an internal background loop. The present
irreversibility term is local, and the plugin does not yet ingest learned
uncertainty, predicted obstacle trajectories, or a robot-specific dynamics
model. Those capabilities require their own interfaces, ablations, and tests.

## Explicit joint history model (experimental)

The existing independent mode remains the default. In a fixed global costmap
with the 5-by-3 corridor geometry, a two-event common-cause model is configured
as follows (coordinates are **map cell indices**, not metres):

```yaml
DynNav:
  history_aware: true
  history_safe_cells: "0:0"
  history_hazards: "1:0>2:0@2:0@0.5;2:0>3:0@2:2@0.5"
  history_joint_outcomes: "none@0.5;2:0,2:2@0.5"
  history_recoverability_weight: 8.0
  history_minimum_return_probability: -1.0
```

Each semicolon-separated outcome declares its complete closed-cell set and
probability mass. The full law is checked for duplicate outcomes/cells,
undeclared cells, normalization and agreement with declared marginals.
An empty string selects the existing independent model. A floor of -1 uses
the soft additive history objective; a floor in [0,1] selects a hard
per-state model-conditional constraint and shortest geometric search.
Executed-transition observations retain activation bits across planning calls.
Projected planned transitions do not modify that persistent mask.
The current cell is conditioned open only for activated events; a zero-mass
conditioning event fails explicitly. No observation of other realized closure
events updates the joint law. A joint model requires unchanged costmap
geometry; the plugin rejects geometry changes instead of remapping indices.
This is a fixed-model grid connectivity calculation, not calibrated field
risk, collision avoidance, a full belief-state controller or certified safety.

---

## Navigation

- [DynNav project root](../../../README.md)
