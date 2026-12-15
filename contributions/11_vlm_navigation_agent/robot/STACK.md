# C11 Iris — individual simulation stack

**Research mission:** Ground a visual navigation goal.

This contribution owns its [model](model.sdf), [scene](scenario.json),
[ROS 2/Nav2/SLAM configuration](stack.json), [RViz configuration](robot.rviz)
and [native ROS launch](simulation.launch.py). Use the existing shared
generator and launch implementation, not a copied TurtleBot3 platform.

Original sensors: imu, rgb, depth. A LiDAR is added only in the navigation simulation variant.
The base Nav2 planner is baseline.
Research mission wiring: **scoped_diagnostic** (not a new result).
Research claim gate: Real identified VLM inference; reject unsafe or ungrounded goals.

## Run in ROS 2 Jazzy / Gazebo Harmonic

Install the common dependencies and source the overlay as described in
[the standalone robot guide](../../../docs/STANDALONE_ROBOT_PLATFORMS.md).

From the repository root:

```bash
python3 contributions/11_vlm_navigation_agent/robot/prepare.py
python3 contributions/11_vlm_navigation_agent/robot/launch.py --scenario
```

The first command writes a new `robot/generated/research/` bundle with
`world.sdf`, `robot.urdf`, `nav2.yaml` (includes SLAM parameters),
`bridge.yaml` and `manifest.json`. Use `--commissioning` to prepare
the earlier common geometry. Generated files are not versioned; explicit
`--out` must be a new directory. No ROS graph starts during preparation.

The second command regenerates a uniquely located bundle and runs the
isolated stack with staged startup. It does not send an autonomous goal.

The local [research.py](research.py) runs a read-only scoped diagnostic on the original commissioning world:

```bash
python3 contributions/11_vlm_navigation_agent/robot/launch.py --headless --mission
```

Live RGB + native VLM transport/validation fixtures. See the diagnostic scope in [the standalone guide](../../../docs/STANDALONE_ROBOT_PLATFORMS.md#contribution-owned-diagnostics-c11c14-and-c19). No new runtime or efficacy result is claimed.

See [recorded evidence and limitations](README.md). These are simulation
models, not manufactured or certified physical robots. New configuration
files and launchers require runtime validation.

For C11, the native validator imports the DynNav researcher package (Pydantic 2). Use a Jazzy-compatible system Python virtual environment with ROS system packages visible: `python3 -m venv --system-site-packages .venv`, `source .venv/bin/activate`, then `python -m pip install 'pydantic>=2.7,<3'`. Install `python3-venv` and `python3-pil` if absent. No external VLM service is contacted by this diagnostic.
