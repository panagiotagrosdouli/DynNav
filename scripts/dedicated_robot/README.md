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

The launch itself sends no motion goal. The CI now attempts isolated readiness
for all 26 models, followed by a strict native NavigateToPose mission on C01
and actual contribution-native FollowPath missions on C03/C04/C07. Those use
the actual dedicated SDF, its conservative bounding radius and base_footprint.
Other IDs retain base-stack readiness only. Explicit Cyclone DDS and a
read-only lifecycle manager response gate are proposed to address initialization
timeouts; the old failures remain evidence. No physical deployment is authorized.

## First dedicated runtime evidence

All 26 generation contracts passed at source de817a41e4903a297df0389c5b440a904e98f368.
[Dedicated C11 Iris](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49354609501/artifacts/16792531301)
passed real Gazebo, scan/odometry/TF, live SLAM and Nav2 lifecycle readiness;
no motion goal was sent, no VLM inference claim.
[Dedicated C01 Atlas](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49354609501/artifacts/16791208869)
passed sensors and live SLAM but timed out at navigation lifecycle startup;
no motion or planner execution claim. These are first-attempt results,
not evidence of the newly proposed changes.


## Dedicated C01/C03 readiness and map coverage failure

The exact merged source `6712c376f83cfce113327e008226ca9183c83252` passed
actual staged navigation lifecycle and readiness on both
[Atlas C01](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49356219608/artifacts/16792358340)
and [Aegis C03](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49356219608/artifacts/16794225125).
Both missions stopped before sending a motion goal: C01 found no eligible
observed-free corridor; C03 start lacked conservative clearance. Downloaded
occupancy arrays were identical in cell counts: 118 x 118, 358 free, 2 occupied,
13,564 unknown, at 0.05 m resolution. The maximum distance-transform clearance
to a nonfree cell was 0.3905 m on the archived grid. The C03 controller readback
matched all four required parameters. This is a map-coverage limitation, not
evidence of a planner failure or a successful mission.

The new **simulation-only** sensor variant uses 1080 horizontal rays in the
existing LiDAR geometry rather than 180 (or the explicitly added LiDAR for
camera-only models). Source SDF files remain unchanged. The generator records
original and new sample counts. The audit requires 20 received scans, distinct
timestamps, the expected ray count and valid range returns; the observed map
coverage is retained separately. This does not classify unknown cells as free,
change the SLAM min_pass_through setting, shrink clearance, or weaken action
success gates. Denser scans are a testable hypothesis, not a verified remedy.
C01/C03/C04/C07 motion attempts additionally retain original MCAP bags.
