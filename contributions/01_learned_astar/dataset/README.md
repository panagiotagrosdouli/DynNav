<h1 align="center">DynNav-RealSLAM · v0</h1>
<p align="center">Atlas · Dataset provenance and reproducible search tasks</p>

[Atlas research](../README.md) · [Physical validation](../REAL_ROBOT_README.md)

Status: implementation draft; zero newly captured own physical bags. Raw recordings remain outside Git. Existing simulated or external recordings are not own physical data.

## External datasets and literature (historical acquisition notes)

- M2DGR (ICRA 2022), <https://sjtu-visys.github.io/M2DGR/>; M2DGR-plus / Ground-Fusion (ICRA 2024), DOI 10.1109/ICRA57147.2024.10610070. Three pinned reference pose files fetched and analyzed; see m2dgr_plus_quality.json. Publisher states GPL-3.0/academic-use terms; review before redistribution. No raw sensor bags obtained. Reported displacement is 3D within each file's coordinate convention, not a 2D map or shortest path; no quaternion ordering inference.
- IJCAI 2023 consistent bidirectional search: <https://ijcai.org/proceedings/2023/625>.
- IJCAI 2024 admissible bounds for learning forward search: <https://ijcai.org/proceedings/2024/747>.
- IROS 2025 LILocBench: <https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/> (CC BY-NC-SA 4.0; already exposed; new map download inaccessible in this session).
- ICLR 2026 Learning Admissible Heuristics for A*: Theory and Practice: <https://proceedings.iclr.cc/paper_files/paper/2026/hash/7f3b25e39e0f0330435d1ffc1d6fa193-Abstract-Conference.html>.
- Information Sciences 2026 transformer heuristic learning: <https://doi.org/10.1016/j.ins.2026.123149>.
- Hilti 2022/2023 <https://hilti-challenge.com/dataset-2023> and ESTS ROS2 TurtleBot4 <https://github.com/Pr-mabouzahir/ESTS-ROS-Dataset> are acquisition candidates, not acquired.

## Data provenance model

```mermaid
flowchart LR
 A[Source recordings] --> B[Site-level split]
 B --> C[Map export and hashes]
 C --> D[Reachable start-goal tasks]
 D --> E[Exact BFS labels]
```

Keep externally recorded data, simulator recordings and newly acquired physical data separate. Derived search tasks inherit the source map provenance but are generated planning queries, not observed robot trajectories. Partition by independent site or session before training and evaluation to limit leakage.

## Supervised physical data acquisition

Use a commissioned, supervised robot with working emergency stop, authorized site, actual calibrated sensors and synchronized clocks. No robot motion commands in this pipeline. Physical runs use actual clocks, simulation separately labeled. Record only permitted spaces; avoid personal data. Record platform/firmware, calibration, software revision, site pseudonym, environment changes and independent reference method. Inspect actual topic names, offered QoS and disk space; /map and /tf_static should use compatible transient-local QoS when publishers support it. No images or audio by default.

From an already running approved ROS 2 Jazzy + SLAM Toolbox stack:

```bash
source /opt/ros/jazzy/setup.bash
ros2 topic list -t
ros2 topic info /scan --verbose
ros2 topic info /map --verbose
ros2 topic info /tf_static --verbose
ros2 bag record -s mcap -o "$HOME/dynnav_raw/site01_session01" --topics /scan /odom /imu /tf /tf_static /map /cmd_vel
```

Ctrl-C to finalize. Add actual platform-specific Nav2 status, diagnostics, ground truth as appropriate after review. Never replay /cmd_vel into a live robot.

```bash
ros2 bag info "$HOME/dynnav_raw/site01_session01"
cd contributions/01_learned_astar/dataset
python export_rosbag.py --bag "$HOME/dynnav_raw/site01_session01" --out "$HOME/dynnav_derived/site01_session01" --site site01 --split development --source-class own_physical_declared
node build_tasks.mjs "$HOME/dynnav_derived/site01_session01/map.json" > "$HOME/dynnav_derived/site01_session01/tasks.json"
```

Export hashes all bag files, checks required topics and extracts the last recorded map, not a raw-scan SLAM reconstruction. It does not validate clocks/TF/calibration or authenticate hardware. Task builder generates 20 goals x 10 reachable starts, exact BFS labels, fixed seed, four-neighbor unit-cost, only occupancy 0 free; all other cells blocked. No footprint inflation, weighted costs or physical clearance claim; computed labels are not robot trajectories. Explicitly fail on insufficient tasks.

Assign site splits before processing; same physical site and all revisits stay in the same split. Exclude all viewed sites from blind confirmation. Retain capture sheet, calibration, clock/TF audit, independent reference if available, hashes, map/task manifest and training/evaluation commit. At least five previously unexamined sites is a proposed design floor; refine by site-level precision. Review data rights before distribution.

## Offline replay and reproducibility

```sh
node build_tasks.mjs --self-test
node audit_m2dgr_plus.mjs /path/to/M2DGR-plus-at-14ca4511dcad0c31971b716a429c19c38a8fdf21
```

Executed in isolated JS: three full ASCII reference files, connector-reported blob IDs and byte lengths matched; 20 synthetic task-label checks passed with independent BFS. Independent native source hash replay, ROS bag exporter execution and full CI pending. No new own measurements, sensor replay, map benchmark or training claim.

---

## Navigation

- [DynNav project root](../../../README.md)
- [Parent directory guide](../README.md)
