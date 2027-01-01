# dynnav_turtlebot3

DynNav integration package for TurtleBot3 with ROS 2 Jazzy, Nav2, and Gazebo Harmonic.

Provides launch files, world configurations, and Nav2 parameter files for running DynNav planners on a simulated or physical TurtleBot3.

## Package structure

```text
dynnav_turtlebot3/
├── launch/         # Bringup launch files for Gazebo + Nav2
├── config/         # Nav2 and robot parameter YAML files
├── worlds/         # Gazebo world SDF files with action-trigger hazards
├── CMakeLists.txt
└── package.xml
```

## Building

```bash
cd ros2_ws
colcon build --packages-select dynnav_turtlebot3
source install/setup.bash
```

## Running

```bash
# Launch TurtleBot3 in Gazebo with Nav2 and DynNav planners
ros2 launch dynnav_turtlebot3 dynnav_tb3_sim.launch.py

# Run with a custom world
ros2 launch dynnav_turtlebot3 dynnav_tb3_sim.launch.py world:=<world.sdf>
```

## Related

- Full bringup: `ros2_ws/src/dynnav_bringup/`
- Nav2 plugin: `ros2_ws/src/dynnav_nav2/`
- Benchmark package: `ros2_ws/src/dynnav_nav2_benchmark/`
- Scripts: `scripts/run_ros2_gazebo_smoke_test.sh`

---

## Navigation

- [DynNav project root](../../../README.md)
