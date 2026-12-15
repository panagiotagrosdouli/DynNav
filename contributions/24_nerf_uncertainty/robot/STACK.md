# C24 Radiance — individual simulation stack

**Research mission:** Estimate neural-map uncertainty.

This contribution owns its [model](model.sdf), [scene](scenario.json),
[ROS 2/Nav2/SLAM configuration](stack.json), [RViz configuration](robot.rviz)
and [native ROS launch](simulation.launch.py). Use the existing shared
generator and launch implementation, not a copied TurtleBot3 platform.

Original sensors: imu, rgb, depth. A LiDAR is added only in the navigation simulation variant.
The base Nav2 planner is baseline.
Research mission wiring: **scoped_diagnostic** (not a new result).
Research claim gate: Train identified NeRF models and evaluate calibration.

## Run in ROS 2 Jazzy / Gazebo Harmonic

Install the common dependencies and source the overlay as described in
[the standalone robot guide](../../../docs/STANDALONE_ROBOT_PLATFORMS.md).

From the repository root:

```bash
python3 contributions/24_nerf_uncertainty/robot/prepare.py
python3 contributions/24_nerf_uncertainty/robot/launch.py --scenario
```

The first command writes a new `robot/generated/research/` bundle with
`world.sdf`, `robot.urdf`, `nav2.yaml` (includes SLAM parameters),
`bridge.yaml` and `manifest.json`. Use `--commissioning` to prepare
the earlier common geometry. Generated files are not versioned; explicit
`--out` must be a new directory. No ROS graph starts during preparation.

The second command regenerates a uniquely located bundle and runs the
isolated stack with staged startup. It does not send an autonomous goal.

Install CPU PyTorch in the ROS 2 Python environment (for example a virtual environment with `--system-site-packages`). Run `python3 contributions/24_nerf_uncertainty/robot/launch.py --headless --mission --out /tmp/radiance-mission`. The shared C23 collector uses C24's own SDF calibration and writes the RGB/depth observation arrays. The evaluator trains two fresh instances of the existing `scripts/authentic_late/rgbd_mapping.py` Field, saving checkpoints, split ray coordinates, RGB/depth predictions, errors and MC-dropout dispersion. A disjoint RGB pixel split and constant RGB/depth baselines are used; training and test remain from one view. Unobserved pixels are NaN, not zero uncertainty. Nominal intrinsics, nearest-pixel color association and depth visibility remain approximations. No transfer from TUM, multiview NeRF SLAM, uncertainty calibration or navigation advantage is claimed. No commands are published. Runtime validation pending.

See [recorded evidence and limitations](README.md). These are simulation
models, not manufactured or certified physical robots. New configuration
files and launchers require runtime validation.
