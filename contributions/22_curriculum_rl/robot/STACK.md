# C22 Mentor — individual simulation stack

**Research mission:** Learn over progressively harder worlds.

This contribution owns its [model](model.sdf), [scene](scenario.json),
[ROS 2/Nav2/SLAM configuration](stack.json), [RViz configuration](robot.rviz)
and [native ROS launch](simulation.launch.py). Use the existing shared
generator and launch implementation, not a copied TurtleBot3 platform.

Original sensors: imu, lidar.
The base Nav2 planner is baseline.
Research mission wiring: **scoped_diagnostic** (not a new result).
Research claim gate: Equal training budgets and held-out evaluation.

## Run in ROS 2 Jazzy / Gazebo Harmonic

Install the common dependencies and source the overlay as described in
[the standalone robot guide](../../../docs/STANDALONE_ROBOT_PLATFORMS.md).

From the repository root:

```bash
python3 contributions/22_curriculum_rl/robot/prepare.py
python3 contributions/22_curriculum_rl/robot/launch.py --scenario
```

The first command writes a new `robot/generated/research/` bundle with
`world.sdf`, `robot.urdf`, `nav2.yaml` (includes SLAM parameters),
`bridge.yaml` and `manifest.json`. Use `--commissioning` to prepare
the earlier common geometry. Generated files are not versioned; explicit
`--out` must be a new directory. No ROS graph starts during preparation.

The second command regenerates a uniquely located bundle and runs the
isolated stack with staged startup. It does not send an autonomous goal.

Install CPU PyTorch in the ROS-compatible Python environment (system-site-packages venv). Run the two arms as independent fresh launches:

```bash
python3 contributions/22_curriculum_rl/robot/launch.py --headless --mission --out /tmp/mentor-curriculum
python3 contributions/22_curriculum_rl/robot/launch.py --headless --mission --fixed-target --out /tmp/mentor-fixed
python3 contributions/22_curriculum_rl/robot/compare_reports.py /tmp/mentor-curriculum/c22 /tmp/mentor-fixed/c22 --out /tmp/mentor-comparison.json
```

Each arm attempts three eight-transition on-policy PPO blocks with one update per block (24 transitions, three optimizer calls), then eight deterministic evaluation transitions on a new goal heading in the same static commissioning world. Curriculum distances are 0.18/0.36/0.54 m; fixed target uses 0.54 m throughout. Both use identical initial weights and random seed; goals are relative to the actual current pose, no resets within an arm. The evaluation heading is 0.45 rad relative to the current heading. No dynamic obstacles, noise curriculum, held-out world, physical trials, or causal advantage is claimed. Gazebo feedback and command exclusivity gates are inherited from C21. Execution and CI are pending.

See [recorded evidence and limitations](README.md). These are simulation
models, not manufactured or certified physical robots. New configuration
files and launchers require runtime validation.
