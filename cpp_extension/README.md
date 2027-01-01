# Legacy coverage and frontier exploration

This historical module is separate from the canonical ROS 2 Jazzy / Nav2 implementation in [ros2_ws/src](../ros2_ws/src/). It proposes a frontier goal; it does not command motion, validate a robot footprint, or establish physical safety.

- `coverage_grid.py`: world-to-cell transform using resolution, map origin and yaw; cell-center inverse.
- `frontier_selector.py`: unvisited free cells with a four-connected unknown neighbour, including map edges.
- `cpp_manager.py`: breadth-first search chooses the nearest reachable frontier through cells with occupancy exactly zero.
- `cpp_node.py`: ROS 2 adapter using the occupancy-grid frame; discards mismatched frames, invalid maps and stale received poses. Geometry changes reset coverage and require a fresh pose.

Run from the repository root in an environment with ROS 2 and NumPy installed:

```bash
python -m cpp_extension.cpp_node
```

Inputs: `/map` (OccupancyGrid, reliable transient-local publisher) and `/robot_pose` (PoseStamped, already in the map frame). Output: `/cpp_goal` (PoseStamped). The adapter deliberately does not transform poses from other frames. The default `max_pose_age_s` is five seconds since receipt; this is not sensor timestamp synchronization.

Non-ROS tests:

```bash
python -m pytest tests/test_cpp_extension.py -q
```

Coverage ratio is the fraction of all grid cells visited, not free-space coverage. Reachability is a point-grid property only; downstream navigation must still check footprint, dynamic obstacles, controller constraints and safety. No physical or dataset trial is asserted by these tests.

---

## Navigation

- [DynNav project root](../README.md)
