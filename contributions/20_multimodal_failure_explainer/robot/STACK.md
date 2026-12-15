# C20 Clarity — individual simulation stack

**Research mission:** Explain an observed failure.

This contribution owns its [model](model.sdf), [scene](scenario.json),
[ROS 2/Nav2/SLAM configuration](stack.json), [RViz configuration](robot.rviz)
and [native ROS launch](simulation.launch.py). Use the existing shared
generator and launch implementation, not a copied TurtleBot3 platform.

Original sensors: imu, lidar, rgb.
The base Nav2 planner is baseline.
Research mission wiring: **scoped_diagnostic** (not a new result).
Research claim gate: Independently reviewed cause labels and abstention.

## Run in ROS 2 Jazzy / Gazebo Harmonic

Install the common dependencies and source the overlay as described in
[the standalone robot guide](../../../docs/STANDALONE_ROBOT_PLATFORMS.md).

From the repository root:

```bash
python3 contributions/20_multimodal_failure_explainer/robot/prepare.py
python3 contributions/20_multimodal_failure_explainer/robot/launch.py --scenario
```

The first command writes a new `robot/generated/research/` bundle with
`world.sdf`, `robot.urdf`, `nav2.yaml` (includes SLAM parameters),
`bridge.yaml` and `manifest.json`. Use `--commissioning` to prepare
the earlier common geometry. Generated files are not versioned; explicit
`--out` must be a new directory. No ROS graph starts during preparation.

The second command regenerates a uniquely located bundle and runs the
isolated stack with staged startup. It does not send an autonomous goal.

Run the read-only diagnostic with `python3 contributions/20_multimodal_failure_explainer/robot/launch.py --headless --mission`. It retains a synchronized simulated LiDAR, wheel-odometry and RGB snapshot (maximum timestamp span 250 ms), raw arrays and a JSON report. Normal observation abstains from claiming a failure; the native rule-based explainer is exercised on an explicitly declared missing-scan input counterfactual. No sensor is disabled and no commands are issued. VLM and SCM paths are disabled; no independent causal labels, calibrated confidence, real-data model transfer or physical failure validation are claimed. Runtime validation is pending.

See [recorded evidence and limitations](README.md). These are simulation
models, not manufactured or certified physical robots. New configuration
files and launchers require runtime validation.
