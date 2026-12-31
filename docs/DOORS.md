# Doors that shut behind the robot

A Nav2 planner for buildings where going through a door may shut that door, or another one. It weighs the travel distance against the chance of getting home.

## Try it

Ubuntu 24.04 with ROS 2 Jazzy, Nav2, SLAM Toolbox, `ros_gz` and Cyclone DDS:

```bash
source /opt/ros/jazzy/setup.bash
rosdep install --from-paths ros2_ws/src/dynnav_nav2_cpp --ignore-src --rosdistro jazzy -r -y
colcon build --base-paths ros2_ws/src/dynnav_nav2_cpp --packages-select dynnav_nav2_cpp
source install/setup.bash

scripts/doors/run.sh history 1        # door-aware planner: gets home
scripts/doors/run.sh navfn 1          # Nav2's default planner: locked out
GUI=1 scripts/doors/run.sh history 1  # watch it in Gazebo
```

The robot (C04 Odysseus) drives to the goal. Then the doors that it set off are drawn, and shut. It is not told: it sees the shut door with its lidar and plans again.

## Describe your building

Doors are given in map metres, wall to wall. This is a planner entry of the Nav2 `planner_server`:

```yaml
planner_server:
  ros__parameters:
    planner_plugins: ["GridBased"]
    GridBased:
      plugin: "dynnav_nav2_cpp::DoorAwarePlanner"
      mode: history                 # history | memoryless | shortest
      safe_point: [0.0, 0.0]        # where the robot must be able to return
      reliability_weight_m: 6.0     # metres of detour worth one factor e of reliability
      doors: ["north", "south"]
      north: {from: [2.0, -0.7], to: [2.0, 0.7], closes: "south", probability: 0.9}
      south: {from: [2.0, -3.3], to: [2.0, -1.9], closes: "", probability: 0.0}
```

| Parameter | Default | Meaning |
|---|---|---|
| `mode` | `history` | Exact plan. `memoryless` prices each door on its own; `shortest` ignores the doors' behaviour |
| `reliability_weight_m` | 10.0 | Higher means longer detours for a safer way home |
| `risk_weight` | 5.0 | How strongly to stay away from walls |
| `extend_to_wall_m` | 0.3 | How far a door line may be lengthened to meet the walls |
| `escape_radius_m` | 0.4 | Near the robot, tight cells without an obstacle count as free, so it can plan its way out |
| `allow_unknown` | `false` | Whether unknown cells may be crossed |

At most 64 doors. `probability` must be below 1.

## What it reports

Topic `/planner_server/GridBased/report`, JSON text for each plan:

| Field | Meaning |
|---|---|
| `return_probability` | Chance of getting home after this plan |
| `return_probability_now` | Chance of getting home from here |
| `regret_bound_m` | Largest possible gain, in metres, of a better plan (0 when proved optimal) |
| `doors`, `doors_used_before` | Doors in this plan; doors used since the last reset |
| `doors_shut` | Doors that the map shows as blocked |

The planner notices by itself when the robot goes through a door. After a door has been checked or reopened by hand, publish `std_msgs/Empty` on `/planner_server/GridBased/reset_doors`.

## How it was tested

| Test | Result |
|---|---|
| Exact plan against every possible set of doors, 60 random buildings | same optimum in all ([C++ test](../ros2_ws/src/dynnav_nav2_cpp/test/test_door_graph.cpp)) |
| Return probability against a flood fill of every open/shut state | equal |
| Round trips with Nav2, lidar and AMCL in Gazebo | table below, [protocol](../scripts/doors/protocol.yaml) |

| Robot came home | Door-aware planner | Nav2's default planner |
|---|---:|---:|
| [Series 1](../results/door_trips/series_1/summary.json) | 14 of 15 | 6 of 15 |
| [Series 2](../results/door_trips/series_2/summary.json), after two repairs of the test set-up | 15 of 15 | 1 of 15 |

Both planners got the same door draws. The default planner takes the short way, which can shut both ways home; it does not know what the doors do. In series 1, Nav2 itself gave up two trips on a busy computer, one for each planner, and the recorder missed one door. The [protocol](../scripts/doors/protocol.yaml) describes both repairs.

## Limits

- Simulation only. No physical robot has used it, and it is not a safety device.
- You must know which door affects which, and how often. A wrong entry gives a wrong plan.
- Each door acts independently, and a door that shut counts as shut until the map shows it open.
- The round trips use one building that was drawn to contain the problem. They show that the system works, not how often such a building occurs. In [random buildings](../research_experiments/interaction/README.md) the exact mode rarely beat the memoryless one.
