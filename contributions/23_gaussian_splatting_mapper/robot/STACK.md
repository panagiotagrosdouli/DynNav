# C23 Splat — individual simulation stack

**Research mission:** Collect calibrated views for 3DGS.

This contribution owns its [model](model.sdf), [scene](scenario.json),
[ROS 2/Nav2/SLAM configuration](stack.json), [RViz configuration](robot.rviz)
and [native ROS launch](simulation.launch.py). Use the existing shared
generator and launch implementation, not a copied TurtleBot3 platform.

Original sensors: imu, rgb, depth. A LiDAR is added only in the navigation simulation variant.
The base Nav2 planner is baseline.
Research mission wiring: **scoped_diagnostic** (not a new result).
Research claim gate: Train actual 3DGS and score unseen views/geometry.

## Run in ROS 2 Jazzy / Gazebo Harmonic

Install the common dependencies and source the overlay as described in
[the standalone robot guide](../../../docs/STANDALONE_ROBOT_PLATFORMS.md).

From the repository root:

```bash
python3 contributions/23_gaussian_splatting_mapper/robot/prepare.py
python3 contributions/23_gaussian_splatting_mapper/robot/launch.py --scenario
```

The first command writes a new `robot/generated/research/` bundle with
`world.sdf`, `robot.urdf`, `nav2.yaml` (includes SLAM parameters),
`bridge.yaml` and `manifest.json`. Use `--commissioning` to prepare
the earlier common geometry. Generated files are not versioned; explicit
`--out` must be a new directory. No ROS graph starts during preparation.

The second command regenerates a uniquely located bundle and runs the
isolated stack with staged startup. It does not send an autonomous goal.

Run the passive diagnostic with `python3 contributions/23_gaussian_splatting_mapper/robot/launch.py --headless --mission --out /tmp/splat-mission`. The output contains synchronized original decoded RGB/depth arrays, nominal SDF calibration, raw sampled points, Gaussian means/covariances/opacity/colors and same-frame withheld-pixel geometry scores against a raw cloud baseline. Color is projected using the separate camera poses and a nearest-depth pixel visibility filter; occlusions cannot be fully resolved without RGB-view depth. This is not a differentiable 3DGS renderer, independent held-out-view evaluation, physical camera calibration or navigation efficacy. No commands are published. Runtime validation pending. Existing real TUM RGB-D evidence remains separate (see evidence/c23_c24_real_tum_training_2026-12-14.json).

See [recorded evidence and limitations](README.md). These are simulation
models, not manufactured or certified physical robots. New configuration
files and launchers require runtime validation.
