# Dedicated contribution robots — ROS 2 Jazzy / Gazebo Harmonic

This source-tree launch builds on the actual C01–C26 SDF models, **not TurtleBot3**.
One model per isolated ROS graph. It generates a primitive-geometry URDF, wheel
joint state bridge, scan/IMU and wheel odometry interfaces, TF, conservative
circular footprint, SLAM and Nav2 configuration. Robot origin/odometry and
sensor frame conventions require runtime verification. Models without LiDAR
receive an explicitly declared extra simulated LiDAR in the generated navigation
variant; original SDFs remain unchanged. RGB/depth are simulation images, not
calibrated physical sensors. No ground-truth odometry feeds navigation.
URDF is not mechanical CAD.

C01 selects the native learned ERGO plugin. C02–C26 select the existing Nav2
baseline **only for base-stack commissioning**, not as a substitute for their
research algorithms. Each still needs its contribution-specific adapter, mission
and evidence. C27 is theory, not a 27th robot. Physical manufacture, electronics,
motor firmware and physical safety validation are not provided.

## Isolated simulation reproduction

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
export ROS_DOMAIN_ID=76 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
python3 scripts/dedicated_robot/build.py --id C01 --out /tmp/atlas-dedicated \
  --nav2-params "$(ros2 pkg prefix nav2_bringup)/share/nav2_bringup/params/nav2_params.yaml" \
  --slam-params "$(ros2 pkg prefix slam_toolbox)/share/slam_toolbox/config/mapper_params_online_sync.yaml"
ros2 launch "$PWD/scripts/dedicated_robot/dedicated.launch.py" bundle:=/tmp/atlas-dedicated rviz:=True
```

In a separate sourced terminal, with the same isolated simulation environment:

```bash
python3 ros2_ws/src/dynnav_bringup/scripts/start_staged_simulation.py --simulation-only --out /tmp/atlas-startup.json
python3 ros2_ws/src/dynnav_bringup/scripts/probe_live_slam.py --out /tmp/atlas-readiness.json
```

No automatic motion goal is sent. The PR workflow tests model generation for all
26 IDs and attempts real ROS/Gazebo base-stack readiness for C01, C11, C26.
Manual workflow dispatch defaults to all 26 independently. Static contracts
do not imply runtime success. No new runtime or physical success is asserted.
