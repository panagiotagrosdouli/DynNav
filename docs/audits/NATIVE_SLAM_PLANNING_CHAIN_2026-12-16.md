# Native recorded SLAM to canonical planner

The existing native SLAM workflow downloads the original LILocBench Dingo dynamics_0 bag, verifies its pinned SHA-256, replays recorded LiDAR/odometry and extrinsic transforms into ROS 2 Jazzy SLAM Toolbox, and exports an occupancy map. The new read-only stage checks the map digest, shape and transform against the replay receipt, chooses a deterministic connected known-free query and runs canonical Python A*. The resulting JSON records source/map hashes, both coordinate systems, path length and scope. No synthetic map is substituted if the source fails.

The selected start and goal are map-derived, not original robot mission goals. A valid point-grid route is not a hardware trajectory, footprint clearance guarantee, map ground-truth alignment or proof of closed-loop safety. The test fixture is synthetic and is not recorded evidence. Existing ledger: [real-data replay](REAL_DATA_REPLAY_2026-12-15.md). No historical result modified.

Run after native replay from repository root:

```bash
python -m scripts.real_robot.plan_native_slam_map --slam-dir results/native_recorded_slam
```

The existing native workflow now runs this stage before artifact upload. New workflow completion and actual map output are pending.
