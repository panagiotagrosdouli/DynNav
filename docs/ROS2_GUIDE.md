# ROS 2, Nav2 and Gazebo

Built and tested with **Ubuntu 24.04, ROS 2 Jazzy and Gazebo Harmonic**. Everything here is simulation.

## Install and build

```bash
bash scripts/setup_ros2_gazebo.sh      # once; uses sudo
source /opt/ros/jazzy/setup.bash
rosdep install --from-paths ros2_ws/src --ignore-src -y
colcon build --base-paths ros2_ws/src
source install/setup.bash
```

## Drive

```bash
# Terminal 1: TurtleBot3, Gazebo and Nav2 with the DynNav planner
ros2 launch dynnav_bringup dynnav_turtlebot3.launch.py headless:=True use_rviz:=False slam:=False planner:=dynnav

# Terminal 2: one goal
python3 scripts/ros2_first_goal.py
```

The second command prints the length of the plan and `SUCCEEDED`. Use `planner:=baseline` for Nav2's own planner. To watch, use `headless:=False use_rviz:=True`.

## Packages

| Package | Purpose | Start it with |
|---|---|---|
| `dynnav_bringup` | Gazebo, Nav2 and a choice of planner | `ros2 launch dynnav_bringup dynnav_turtlebot3.launch.py` |
| `dynnav_nav2_cpp` | Nav2 planner plugins, one of them for [doors that shut](DOORS.md) | Name the plugin in the Nav2 parameters |
| `dynnav_nav2` | Bridge to the Python planners | `ros2 launch dynnav_nav2 dynnav_planner_bridge.launch.py` |
| `dynnav_nav2_benchmark` | Benchmarks of planners and hazards | `ros2 launch dynnav_nav2_benchmark tb3_static_planner_benchmark.launch.py` |
| `dynnav_turtlebot3` | TurtleBot3 in its own worlds. Needs `ros-jazzy-turtlebot3-gazebo` | `ros2 launch dynnav_turtlebot3 turtlebot3_dynnav_gazebo.launch.py` |
| `dynnav_c06_resources` | Battery and resource limits (C06) | `ros2 launch dynnav_c06_resources resources.launch.py` |
| `dynnav_c07_next_best_view` | Exploration (C07) | `ros2 launch dynnav_c07_next_best_view next_best_view.launch.py` |
| `dynnav_c09_multi_robot` | Several robots (C09) | `ros2 launch dynnav_c09_multi_robot multi_robot.launch.py` |
| `dynnav_research_interfaces` | Messages and services | – |

Add `--show-args` to a launch command to see its options. `turtlebot3_dynnav_hardware.launch.py` is for a real robot and has **never been run on one**.

## More

- One robot for each contribution: [scripts/dedicated_robot](../scripts/dedicated_robot/README.md)
- Something does not start: [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
