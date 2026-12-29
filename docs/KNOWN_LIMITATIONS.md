# Known Limitations

> Last updated: 2026-12-29

[Phase 2 Gazebo missions, mapping and training results](PHASE2_RESULTS.md)

## Phase 1 snapshot (December 14 review)

Single-map path queries, repeated episode splits and historical simulation logs cannot establish generalization or physical safety. The UCI task is manipulation. C20 still lacks paired images and language evaluation. C01 still lacks independent-site validation and robot inference. The other 24 tracks require independent replay. The bulk branch scan covers filenames and selected evidence, with no full manual certification. Local tests exclude ROS packages and hosted CI. See [simulation dependencies](SIMULATION_AUDIT.md).

## ROS 2 / Gazebo / Hardware (December 29 audit)

| Limitation | Detail |
|------------|--------|
| ROS 2 Jazzy not tested in CI | `packages.ros.org` requires network allowlist in cloud containers; static validation only |
| Gazebo Harmonic not run | Requires ROS 2 install + display server or headless GPU |
| Docker image not built | Dockerfile written but not executed (Docker daemon socket absent in this container) |
| `colcon build` not run | Requires ROS 2 to be installed; workspace is statically validated only |
| No physical robot data | Physical robot validation plan exists but no runs have been performed |
| No GPU available | CUDA not available; GPU-dependent modules (NeRF, Gaussian Splatting, neural policies) untested |
| 15 planners: Python core only | All 15 planner variants pass pytest (CPU); ROS 2 plugin integration untested |
| Nav2 plugin bridge | `dynnav_nav2_cpp` C++ plugin compiles correctly per package.xml/CMakeLists.txt review; link-time errors would only surface during `colcon build` |
| 38 tests skipped by design | These are hardware/ROS integration tests; skip is expected and correct |
