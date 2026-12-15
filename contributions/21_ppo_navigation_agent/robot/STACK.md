# C21 Pioneer — individual simulation stack

**Research mission:** Learn a navigation policy with PPO.

This contribution owns its [model](model.sdf), [scene](scenario.json),
[ROS 2/Nav2/SLAM configuration](stack.json), [RViz configuration](robot.rviz)
and [native ROS launch](simulation.launch.py). Use the existing shared
generator and launch implementation, not a copied TurtleBot3 platform.

Original sensors: imu, lidar.
The base Nav2 planner is baseline.
Research mission wiring: **scoped_diagnostic** (not a new result).
Research claim gate: Actual trained policy on held-out worlds; real trajectories separate.

## Run in ROS 2 Jazzy / Gazebo Harmonic

Install the common dependencies and source the overlay as described in
[the standalone robot guide](../../../docs/STANDALONE_ROBOT_PLATFORMS.md).

From the repository root:

```bash
python3 contributions/21_ppo_navigation_agent/robot/prepare.py
python3 contributions/21_ppo_navigation_agent/robot/launch.py --scenario
```

The first command writes a new `robot/generated/research/` bundle with
`world.sdf`, `robot.urdf`, `nav2.yaml` (includes SLAM parameters),
`bridge.yaml` and `manifest.json`. Use `--commissioning` to prepare
the earlier common geometry. Generated files are not versioned; explicit
`--out` must be a new directory. No ROS graph starts during preparation.

The second command regenerates a uniquely located bundle and runs the
isolated stack with staged startup. It does not send an autonomous goal.

Install CPU PyTorch in the ROS-compatible Python environment (for example a system-site-packages venv) before running `python3 contributions/21_ppo_navigation_agent/robot/launch.py --headless --mission`. The mission builds an exclusive C21-only command bridge (normal Nav2 command routing is disconnected for the pilot), receives wheel odometry, LiDAR and independent Gazebo world pose, and attempts 16 bounded on-policy transitions plus one real PPO update. It logs the actual transition data, rewards, GAE, losses, weight deltas and checkpoint. Initial/trained and heuristic commands are compared in shadow on the same captured observations, NOT in closed-loop paired trials. No held-out worlds, real-data transfer, collision guarantee, Nav2 efficacy comparison or physical trial is claimed. Runtime validation is pending.

See [recorded evidence and limitations](README.md). These are simulation
models, not manufactured or certified physical robots. New configuration
files and launchers require runtime validation.
