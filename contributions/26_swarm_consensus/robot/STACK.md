# C26 Harmonia — individual simulation stack

**Research mission:** Estimate shared state by consensus.

This contribution owns its [model](model.sdf), [scene](scenario.json),
[ROS 2/Nav2/SLAM configuration](stack.json), [RViz configuration](robot.rviz)
and [native ROS launch](simulation.launch.py). Use the existing shared
generator and launch implementation, not a copied TurtleBot3 platform.

Original sensors: imu, lidar.
The base Nav2 planner is baseline.
Research mission wiring: **scoped_diagnostic** (not a new result).
Research claim gate: Actual transport messages and convergence across independent agents.

## Run in ROS 2 Jazzy / Gazebo Harmonic

Install the common dependencies and source the overlay as described in
[the standalone robot guide](../../../docs/STANDALONE_ROBOT_PLATFORMS.md).

From the repository root:

```bash
python3 contributions/26_swarm_consensus/robot/prepare.py
python3 contributions/26_swarm_consensus/robot/launch.py --scenario
```

The first command writes a new `robot/generated/research/` bundle with
`world.sdf`, `robot.urdf`, `nav2.yaml` (includes SLAM parameters),
`bridge.yaml` and `manifest.json`. Use `--commissioning` to prepare
the earlier common geometry. Generated files are not versioned; explicit
`--out` must be a new directory. No ROS graph starts during preparation.

The second command regenerates a uniquely located bundle and runs the
isolated stack with staged startup. It does not send an autonomous goal.

Run `python3 contributions/26_swarm_consensus/robot/launch.py --headless --mission --out /tmp/harmonia-mission`. Mission mode uses a separate `--swarm-consensus` bundle: one original model and three passive peer instances with distinct pose topics, no command bridge. Four independent processes exchange round-tagged estimates via DDS over a declared four-node ring; each update averages its own and two neighbor states. Each agent writes its own initial and final measured simulated pose, received messages and estimate trace. The supervisor checks identity, observation skew, stationary bound, recurrence, mean preservation and final centroid error. This is a fixed-topology average consensus diagnostic, not native centralized BFT proposal selection, authenticated or lossy networking, physical communication, multirobot SLAM or navigation. Normal launch retains the original single model and baseline bridge. Runtime validation pending.

See [recorded evidence and limitations](README.md). These are simulation
models, not manufactured or certified physical robots. New configuration
files and launchers require runtime validation.
