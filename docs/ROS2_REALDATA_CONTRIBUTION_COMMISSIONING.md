# DynNav: independent ROS 2 / real-data commissioning for C01–C26

The machine-readable [commissioning register](../configs/contributions/ros2_realdata_commissioning.json) is a target specification, not a declaration of 26 working packages. It gives each contribution its own target package, namespace, input/output topic contract, mission, robot profile, real dataset target, primary metrics and historical evidence references. All 26 IDs are present, all namespaces/packages/outputs are distinct, and the historical paths were checked against main e5a59aec8f735f12ee08fe8a305b84b1694a7a98. Six historical ROS entrypoints and 16 historical dataset documents are linked; they are not a complete inventory or proof of native end-to-end execution. Existing contribution algorithms and evidence are retained.

## Three independent stages

1. **Recorded dataset:** acquire legitimate original data; verify hashes, license/access terms, splits by site/session/robot, and run contribution-specific processing with a retained ROS trace. Replay does not mean the algorithm controlled the original robot.
2. **Gazebo:** ROS 2 Jazzy / Gazebo Harmonic / Nav2 with a named robot model, scenario-specific world, sensor and ground-truth traces, baseline and contribution-active trial, logs and metrics. Dataset-derived scenes must remain identified as such; simulated sensor messages are not original physical measurements.
3. **Physical robot:** named platform with actual installed sensors, supervised operator and emergency stop, independently commissioned controls, synchronized bags and matched baselines. Passive capture and motion experiments are distinct. C25 may collect clean passive physical logs only; fault injection stays in an isolated simulator. Do not treat a simulator, historic replay, or metadata as live hardware execution.

Use a shared ROS distribution and independent namespaces (not 26 separate ROS installations). Begin with TurtleBot3 plus a LiDAR/odometry/TF baseline. RGB-D, event cameras, measured battery current and wireless telemetry, or multiple robots are needed for appropriate contributions; missing modalities are blockers, not synthetic substitutes. Dataset choices and thresholds are prospective design choices; verify the specific source, modality, access rights and ground truth before committing to a scientific claim. Do not mix held-out evaluation with tuning. C21/C22 require actual trained policies and distinguish simulated rewards from real observation evaluation. C23/C24 require actual 3D methods, not 2D proxies.

## Evidence integrity tool

```bash
python scripts/check_ros2_realdata_commissioning.py --runs /path/to/runs --out /tmp/commissioning.json --require-artifacts
```

Each contribution has directories C01/recorded_dataset, C01/gazebo, C01/physical_robot, and analogously for all 26 (78 stage records). Each manifest declares exact Git commit, run ID, timestamp, command, ROS distro and platform, dataset provenance/split or named robot/actuation scope where applicable, plus artifact paths and SHA-256. Paths are confined to the run folder. Artifacts must have required roles; e.g., a rosbag is not enough for a simulation claim without world, robot model, simulator log and metrics. Store licensed data locally, not in Git. The checker returns MISSING, INVALID or ARTIFACTS_CHECKED_REVIEW_REQUIRED, never an experiment-pass or safety certificate. A person must still inspect actual content, metrics and experimental design.

Six unit checks passed locally (0.08 s), against exact Git blobs 85d7449b7dea30ce5bc6036ee6c2bcedcaf30f54 (checker) and cb3cb097c9d76f521894fa4b59e342d2307225e6 (tests). These are fixture controls; the complete 78-stage audit was not executed against a full checkout and genuine artifacts.

## First new independent package: C06

The passive package dynnav_c06_resources subscribes to BatteryState and Float64 RSSI and publishes /dynnav/c06/telemetry. It uses measured voltage/current input, integrates positive discharge power over valid consecutive source timestamps with a maximum gap, reports covered time, rejects missing/invalid/reordered samples, and reports RSSI receipt freshness separately. ROS BatteryState uses negative current for discharge; missing current is NaN. No battery energy is reported before at least one valid interval. The package does not create physical telemetry, command motors, establish mission feasibility or replace the C06 route model. RSSI is not packet delivery probability. The source publisher/driver must exist and be calibrated; the RSSI Float64 has no source timestamp and does not identify an AP. A single AP is required for the prospective replay. The declared data mode is metadata, not authenticated provenance. A clock reset requires a new recording session.

```bash
source /opt/ros/jazzy/setup.bash
colcon build --base-paths ros2_ws/src/dynnav_c06_resources --packages-select dynnav_c06_resources
source install/setup.bash
ros2 launch dynnav_c06_resources resources.launch.py robot_id:=MiR100-recorded data_mode:=recorded_dataset
```

In a second sourced shell in the same isolated ROS domain:
```bash
python contributions/06_energy_connectivity/experiments/ros2_replay_mir100_rssi.py --csv /path/to/05_07_WiFi.csv --out /tmp/replay.json --ros
```

Fourteen focused unit tests actually passed locally (0.12 s); exact matching Git blobs are recorded in the [result JSON](../contributions/06_energy_connectivity/results/c06_mir100_telemetry_validation_2026-12-14.json). In addition, the complete original MiR100 July 5, 2024 WiFi CSV was fetched from its pinned source through the GitHub connector, its blob identifier and ASCII byte length matched, and the extracted frequency counts were expanded through the actual C06 Python RSSI validator. 2,637 of 2,818 recorded values accepted, 181 rejected (positive 9 and 17), median -53 dBm, range -119 to -28 dBm, 12 accepted values below -75 dBm. This is a new scalar validation on previously exposed recorded data, not a new held-out radio study, actual native replay, electrical measurement, packet-loss estimate or physical robot test. The raw SHA-256 was not recomputed locally; native replay script requires exact source hashes. No raw CSV or MAC addresses were committed. The planned ROS replay sends up to 12 real recorded samples from one AP with acknowledgement-paced timing, not source timing, and asserts battery remains unavailable.

The new workflow builds the C06 package and attempts that native ROS recorded-data replay. It has not been executed locally. Local Debian environment lacks ROS 2, Gazebo, Docker and colcon; previous native GitHub Actions attempts failed without recorded steps/artifacts. A physical robot is not connected. No new native Gazebo or hardware result is claimed by this PR. PR #398 remains a separate draft, not merged by this change.

Next gates: run native C06 replay and true Gazebo baseline, acquire synchronized battery and link telemetry on a named physical robot, then integrate resource constraints into route planning. Continue contribution-specific ROS packages rather than fake placeholder nodes.
