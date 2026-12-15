# C25 Resilient — individual simulation stack

**Research mission:** Evaluate defensive fault recovery.

This contribution owns its [model](model.sdf), [scene](scenario.json),
[ROS 2/Nav2/SLAM configuration](stack.json), [RViz configuration](robot.rviz)
and [native ROS launch](simulation.launch.py). Use the existing shared
generator and launch implementation, not a copied TurtleBot3 platform.

Original sensors: imu, lidar.
The base Nav2 planner is baseline.
Research mission wiring: **scoped_diagnostic** (not a new result).
Research claim gate: Authorized isolated faults only; measured versus injected labels.

## Run in ROS 2 Jazzy / Gazebo Harmonic

Install the common dependencies and source the overlay as described in
[the standalone robot guide](../../../docs/STANDALONE_ROBOT_PLATFORMS.md).

From the repository root:

```bash
python3 contributions/25_adversarial_attack_simulator/robot/prepare.py
python3 contributions/25_adversarial_attack_simulator/robot/launch.py --scenario
```

The first command writes a new `robot/generated/research/` bundle with
`world.sdf`, `robot.urdf`, `nav2.yaml` (includes SLAM parameters),
`bridge.yaml` and `manifest.json`. Use `--commissioning` to prepare
the earlier common geometry. Generated files are not versioned; explicit
`--out` must be a new directory. No ROS graph starts during preparation.

The second command regenerates a uniquely located bundle and runs the
isolated stack with staged startup. It does not send an autonomous goal.

Run `python3 contributions/25_adversarial_attack_simulator/robot/launch.py --headless --mission --out /tmp/resilient-mission`. The shared passive collector retains 12 actual scans and their timestamps. A local fail-closed health gate audits scan geometry, valid returns and freshness. Separate in-memory missing-observation and stale-observation fixtures test a three-consecutive-valid-observation recovery latch versus immediate release. Decisions, declared labels, latency in replay observations and clean-reference availability are recorded. The recovery gate permits data use only, not movement authorization. No network traffic, sensor modification, controller change or command publication. No independently labeled genuine faults, attack detection efficacy or physical recovery claim. Runtime validation pending.

See [recorded evidence and limitations](README.md). These are simulation
models, not manufactured or certified physical robots. New configuration
files and launchers require runtime validation.
