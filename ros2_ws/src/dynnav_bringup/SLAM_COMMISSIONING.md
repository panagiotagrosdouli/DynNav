# Live SLAM commissioning gate (prospective)

The focused workflow [unified-slam-commissioning](../../../.github/workflows/unified-slam-commissioning.yml) builds the two packages and independently launches baseline and DynNav modes in fresh headless Gazebo environments. The read-only probe checks advancing clock, recent valid laser scans and odometry, nonempty live occupancy map, TF connectivity, Nav2 lifecycle states and the navigation action server. The workflow saves and hashes the live map and parameter snapshot. It intentionally does not command a navigation goal, measure accuracy, compare planner performance, or establish safety. These require subsequent controlled paired execution and independent reference measurements.

At merged SHA `82818e9348a1930861159a8ad33daa63daf23c07`, the planner configuration test was executed locally on Python 3.13.5 / pytest 9.0.2 (1 passed), matching Git blob identities of the implementation and test. Local ROS 2, Gazebo and colcon were absent. Prior PR #378 Actions runs reported failure without recorded steps in inspected jobs; one logs request returned BlobNotFound. The new workflow is a commissioning candidate, not passed simulation evidence.

Run from repository root in an isolated ROS domain after building and sourcing the workspace:

```bash
ros2 launch dynnav_bringup dynnav_turtlebot3.launch.py slam:=True headless:=True use_rviz:=False planner:=baseline
# Separate sourced terminal, same ROS domain:
python3 ros2_ws/src/dynnav_bringup/scripts/probe_live_slam.py --out /tmp/readiness.json
ros2 run nav2_map_server map_saver_cli -f /tmp/dynnav_map --ros-args -p use_sim_time:=true
```

Repeat in a new process with planner:=dynnav. A pass is a readiness check, not a goal-execution test. Do not connect this simulation to a physical robot domain.


## Short closed-loop goal gate (prospective)

After the readiness probe and map snapshot, the workflow runs `probe_navigation.py` in the isolated simulation ROS domain 76. The script requires the explicit `--simulation-only` flag; this is not a hardware interlock. Never run it in a domain connected to physical robots.

The goal is selected before motion from eight fixed map-frame directions, first at 0.8 m then 0.6 m from the current pose. Candidate segments are sampled at half the map resolution and must have a square known-free clearance stencil (0.25 m rounded up plus one cell); unknown and nonzero occupancy are rejected. No eligible corridor is an explicit gate failure, not a navigation failure or a reason to relax clearance. The selection is not a collision or reachability guarantee.

Success requires accepted NavigateToPose, terminal SUCCEEDED with zero error code, advancing simulation clock, a recent transform, final map-position error at most 0.25 m, and net odometry displacement at least 0.3 m. Timeouts trigger bounded cancellation attempts; the workflow terminates the isolated simulator at exit. Retained navigation.json records goal, start/end localization and odometry, status, error, and wall/simulation time when available, including failure reason. Localization and odometry are not independent ground truth. These thresholds are engineering commissioning criteria, not statistically validated safety limits.

Because each fresh run selects its goal from its own map, baseline and DynNav may receive different goals. This is a functional commissioning gate, not a paired planner comparison. Future comparisons must freeze shared start/goal, environment and seeds, and use independent simulator truth and collision instrumentation. No new simulation outcome is claimed until an exact-head artifact is available.

Local offline validation: 10 pytest cases passed (0.09 s) using the ROS-independent prefix of probe_navigation.py and the complete test file copied from the committed branch. Length and FNV-1a fingerprints match the fetched contents (1896 bytes/e7559c03 and 1322 bytes/1a646e04 respectively; noncryptographic copy checks). This tests only map geometry and candidate selection, not the ROS action client, launch, or the full workflow. No local ROS/Gazebo runtime execution.
