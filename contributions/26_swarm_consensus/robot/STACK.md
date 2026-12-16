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

Run the candidate with `python3 contributions/26_swarm_consensus/robot/launch.py --headless --mission --out /tmp/c26-mission`.

Four distinct stationary simulated model instances supply world-frame pose observations to four ROS 2 nodes. Twelve synchronous ring-neighbor message rounds test mean conservation and convergence. Evaluation-only ground truth never feeds navigation. No Byzantine tolerance, independent-process network or coordinated motion claim. Recorded MR.CLAM evidence remains separate. Runtime verification pending.

A separate independent-process candidate preserves the original 20-round
ring recurrence and 0.1 mm centroid tolerance from draft PR #457. It uses
four valid ROS topic names, a read-only Gazebo pose bridge, and a local
completion-file barrier solely to keep publishers alive until all agents
finish. The supervisor does not supply estimates. Both modes are separate
CI outcomes, and neither is a distributed BFT or physical-swarm test.

```bash
python3 contributions/26_swarm_consensus/robot/launch.py --headless --mission --independent-consensus --out /tmp/c26-independent
```

Individual PID, state recurrence, received sender states, pose stamps and
failure diagnostics are retained. The candidate is not yet a verified result.

See [recorded evidence and limitations](README.md). These are simulation
models, not manufactured or certified physical robots. New configuration
files and launchers require runtime validation.
