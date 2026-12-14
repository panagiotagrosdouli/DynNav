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

## Expanded feedback and learning

[Fourteen-robot execution](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49315459750) · [Measured feedback](../robots/fourteen_run_49315459750.json). All fourteen passed the scoped route gate. C08, C13, C14, C16 and C25 modified respectively 131, 87, 107, 120 and 31 nonzero linear commands. The tests used actual simulated heading disagreement and odometry. C14 uses a structural-model proxy. C08 and C25 checks do not measure attack detection performance.

- [C13](../scripts/research_missions/transition.json) fits a deterministic eight-state tanh transition on rendered C01/C03/C04/C06 velocity and control streams. Held-out C13 next-speed MSE was 0.000120 against 0.000579 for persistence. The short commissioning profile is shared across robots. No stochastic posterior or long-horizon claim.
- [C16](../scripts/research_missions/fed.json) aggregates ten local SGD rounds on four client partitions from the nine-robot archive. Held-out C02 wheel versus IMU yaw error prediction MSE was 0.000824 rad² against 0.0340 for zero. This uses one host, not a physical distributed network.
- [C21/C22 live training](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49315460241) completed 144 on-policy transitions per robot. Both policies failed all three deterministic 8 cm evaluation gates. Equal-weight episode mean terminal errors were 0.306 m and 0.376 m. [Trace and loss](../robots/ppo/training.json) · [C21 weights](../robots/ppo/C21.npz) · [C22 weights](../robots/ppo/C22.npz). The 12 episodes share state and one seed. No improvement is established.

## Recorded perception and language

- [C12 and C15](../scripts/rendered_fleet/perception.json) use the seven verified MCAP batches. A conditional linear noise predictor per diffusion step learned from 136 adjacent scan pairs. On C12 the 34 test pairs gave MSE 0.000982 versus 0.001034 for persistence on sparse local hit maps. C15 converts camera changes into simulated events and fits a two-channel regional depth proxy on C11/C24. On C23 its MSE 0.308 exceeded the constant baseline 0.181. RGB and depth regions are approximate because the sensors are offset. Neither task establishes obstacle avoidance.
- [C11/C20](../scripts/rendered_fleet/visual_probe.json) use frozen CLIP ViT-B/32 image and prompt contrast, measured yaw and speed with a logistic head fitted to 64 frames. The proxy label is a warm-color pixel-count threshold. C11 and C20 correctly classified 16/16 and 15/16 held-out frame appearances. C20 retained only 5/16 at 0.80 confidence, all correct, Brier 0.0664. Correlated frames and simple generated scenery prevent generalization claims. This is marker visibility. It does not label causes of navigation failures. C20 still needs independently reviewed failures with paired images and telemetry.
- [C19](../scripts/research_missions/language.json) uses frozen Qwen2.5-0.5B-Instruct features and a fitted two-zone linear head. Four authored paraphrases selected the intended zones. The robot consumes a precomputed decision through the repository parser and zone allowlist. No unconstrained generation or open-world language claim.
- [C23 observed mesh](../robots/rgbd/observed.obj) triangulates 1,018 measured depth points into 1,298 faces from a single optical frame. It excludes depth jumps above 0.15 m. This mesh is separate from the learned splats.
- C23 camera feedback uses learned Gaussian coverage. C24 uses the two fields' disagreement at observed 3D surfaces. Neither controller trains online. C10 uses the original language risk preference with scan proximity, without pedestrian tracking.

### Reproduction

Use Python 3.12, CPU PyTorch 2.15, Transformers 4.51.3, scikit-learn 1.8, NumPy, Pillow and mcap-ros2-support. Model directories must contain the local tokenizer, configuration and weights of the named Hugging Face models. Compare SHA-256 with the stored reports. No upstream weights are redistributed. Extract the seven rendering ZIPs by ID under the same root. Use a disposable checkout to regenerate results.

```bash
python scripts/research_missions/train_federated.py /archives/16766205516
python scripts/research_missions/train_transition.py /archives
python scripts/research_missions/language.py /models/qwen
python scripts/rendered_fleet/visual_probe.py /archives /models/clip
python scripts/rendered_fleet/perception.py /archives
python scripts/rendered_fleet/mesh.py /archives
```
