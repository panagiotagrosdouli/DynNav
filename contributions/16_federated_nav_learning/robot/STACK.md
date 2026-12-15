# C16 Federator — individual simulation stack

**Research mission:** Train local client and aggregate models.

This contribution owns its [model](model.sdf), [scene](scenario.json),
[ROS 2/Nav2/SLAM configuration](stack.json), [RViz configuration](robot.rviz)
and [native ROS launch](simulation.launch.py). Use the existing shared
generator and launch implementation, not a copied TurtleBot3 platform.

Original sensors: imu, lidar.
The base Nav2 planner is baseline.
Research mission wiring: **scoped_diagnostic** (not a new result).
Research claim gate: Independent sessions and actual client updates.

## Run in ROS 2 Jazzy / Gazebo Harmonic

Install the common dependencies and source the overlay as described in
[the standalone robot guide](../../../docs/STANDALONE_ROBOT_PLATFORMS.md).

From the repository root:

```bash
python3 contributions/16_federated_nav_learning/robot/prepare.py
python3 contributions/16_federated_nav_learning/robot/launch.py --scenario
```

The first command writes a new `robot/generated/research/` bundle with
`world.sdf`, `robot.urdf`, `nav2.yaml` (includes SLAM parameters),
`bridge.yaml` and `manifest.json`. Use `--commissioning` to prepare
the earlier common geometry. Generated files are not versioned; explicit
`--out` must be a new directory. No ROS graph starts during preparation.

The second command regenerates a uniquely located bundle and runs the
isolated stack with staged startup. It does not send an autonomous goal.

The read-only local `research.py` uses the frozen MR.CLAM model weights from the real-recorded C13/C16 experiment and evaluates next-second odometry predictions against subsequent simulated wheel odometry. It retains timestamps, positions, individual predictions and baseline errors; no commands are issued. The robot may be stationary. No frame alignment, independent ground truth, network federation or transfer efficacy is claimed.

```bash
python3 contributions/16_federated_nav_learning/robot/launch.py --headless --mission
```

See [recorded evidence and limitations](README.md). These are simulation
models, not manufactured or certified physical robots. New configuration
files and launchers require runtime validation.
