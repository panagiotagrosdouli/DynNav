# Integrated experiments · 14 December 2026

[Planner run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49313398996) · [Raw scoring report](../robots/nine_run_49313398996.json) · [LiDAR control run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49312365778) · [LiDAR scoring](../robots/lidar_run_49312365778.json)

## Control evidence

ROS 2 wheel odometry and IMU feedback drove the following routes. The independent Gazebo world poses scored terminal errors against a 0.25 m gate on the synthetic grid. These are bounded integration checks. C05 and C18 separately passed wall-approach checks using scan feedback. No physical deployment is inferred.

| Robot | Waypoints | Terminal error (m) | Scope |
|---|---:|---:|---|
| C01 | 8 | 0.0574 | ERGO, one 76-cell neural batch, 23 lookups, exact Dijkstra cost 8 |
| C02 | 4 | 0.0661 | Recorded yaw scale controlled speed over 158 updates |
| C03 | 7 | 0.0762 | Belief-space A* |
| C04 | 10 | 0.0543 | Returnability and return leg |
| C06 | 3 | 0.0714 | Resource-feasible goal under modeled energy and radio constraints |
| C07 | 2 | 0.0609 | Safe view scoring with known-map visibility proxy |
| C09 | 6 | 0.0585 | Spatial path from decentralized scheduling with one virtual peer. Timing and physical interaction untested |
| C17 | 4 | 0.0701 | Known categorical dock query and graph search. No visual recognition |
| C26 | 4 | 0.0705 | Six software voters, one robot executing the agreed path |

The [diagnostic replay](../experiments/recorded_pilots/replay_missions.json) uses the failed [wheel-only archive](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49293212402) and subsequent nine-robot archive. Extract artifacts 16752194290 and 16766205516 into ID-named subfolders, then run `python experiments/recorded_pilots/replay_missions.py /path/to/archives`. Four original terminal misses were reproduced from world traces. These are retrospective simulator observations for C20. The diagnostic abstains from causal attribution. No aligned camera data or independent human labels were available in those archives. No multimodal accuracy is claimed.

C02 scale was fit on the previous commissioning archive 16753839005 and tested on the new mission. The 873 samples include stationary time. Wheel yaw RMSE was 0.1844 rad. Gaussian NLL worsened from 1.076 to 1.196 and two-sigma coverage fell from 3.09% to 2.98%. The median-based scale and assumed sigma model are inadequate here.

## Cross-site search

Run `OPENBLAS_NUM_THREADS=1 python transfer.py /path/to/map.zip /path/to/intel.pgm` from experiments/recorded_pilots. Use the Bonn ZIP from [reproduction instructions](REPRODUCIBILITY.md) and [IntelX corridor PGM](https://raw.githubusercontent.com/IRVLUTD/IntelX/a4ea8146328702782362e486c7f528e9c25fd8d7/data/maps/real/ecss_corridor.pgm). Git blob 805a9ccd53cb18b564509ee41b0320d8b87f9b65 was checked. Separate map rights remain unresolved. No raw map is redistributed.

[Weights, traces and per-query results](../experiments/recorded_pilots/transfer.json) cover three seeds, eight test pairs per seed per direction, 16 training goals per seed and four target-map landmarks. Only equal primary and secondary priority groups use batched MLP ranking with per-query memoization. All 48 generated pairs matched Dijkstra cost across five methods. These models are distinct from the original Atlas checkpoint used in Gazebo. Both sites were previously known. Timings exclude preprocessing.

| Test site | ALT mean expansions | FIFO plateau | Neural plateau | ALT median ms | Neural median ms |
|---|---:|---:|---:|---:|---:|
| IntelX | 2576.46 | 3036.29 | 2763.25 | 11.417 | 17.649 |
| Bonn | 121.42 | 113.00 | 118.67 | 0.322 | 0.678 |

Neither direction showed a latency advantage over ALT. The neural rank improved on FIFO at IntelX only.

## Mapping

See the [trained RGB-D models and point cloud](../robots/rgbd/README.md). For planar registration, run `python scripts/rendered_fleet/register_lidar.py /path/to/16760042933` with that extracted batch. The C25 bag provided 26 in-range scans and 267 finite points. The robust pose graph included 65 ICP constraints and 25 odometry constraints. [Trajectory](../robots/lidar/trajectory.csv) position RMSE increased from 0.0123 m to 0.0289 m in this sparse scene. The [planar point cloud](../robots/lidar/map.pcd) uses zero height by convention. This replay does not validate the C25 defensive algorithm.

## Policy pilot

The C21/C22 workflow uses two independent Gazebo robots, bounded velocity transforms, wheel observations, nine 16-step updates and three deterministic evaluation episodes. C22 varies relative target radius on a fixed schedule. Episodes share a continuous simulator state. Ground truth only scores outcomes. An update is not evidence of improvement or goal completion. Check the workflow artifacts before reporting any policy result.
