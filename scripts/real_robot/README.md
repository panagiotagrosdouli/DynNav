# Physical robot evidence intake and safety boundary

This repository supports ROS 2 Jazzy and Gazebo Harmonic; no physical DynNav trial is claimed. Published third-party recordings are authentic input, not a physical deployment of DynNav.

## Capture on a supervised real system (not in CI)

Use a physically isolated, authorized test site, qualified local operator, verified hardware emergency stop, tested manufacturer driver and calibration, and site-specific risk assessment. Keep actuators disabled for initial sensor/TF verification. Never run simulator launch files or example navigation goals against hardware. Only the local hardware operator may enable motion under an approved test plan. The commands below collect observations; they do not command movement.

Record the actual topic/type manifest first:

    ros2 topic list -t
    ros2 topic info /scan -v
    ros2 topic info /odom -v
    ros2 topic info /imu/data -v
    ros2 bag record -s mcap -o /path/to/new/session --topics /scan /odom /imu/data /tf /tf_static

Adapt topic names to the observed hardware graph. Record independently measured ground truth, camera images, joint states, battery telemetry, commands or operator interventions only if present and authorized, using their actual topic names. Do not invent missing topics, transforms, outcomes or sensor values. Record all calibration files and clock bases, measured units, manufacturer model and serial reference (redact personal/secret identifiers), software revision, start/end timestamps, site/session identity, consent/license and physical safety approvals. Exclude private camera data from public releases unless lawful permission is established.

After capture, retain the original MCAP and metadata outside Git until reviewed. Generate hashes and independent message counts:

    ros2 bag info /path/to/new/session
    python3 scripts/real_robot/inspect_capture.py --bag /path/to/new/session --session /path/to/session.json --out /path/to/report.json

The inspector is offline and does not publish to the graph. It verifies storage integrity, hashes, expected topics/types, decodes messages and checks header evidence; it does not certify physical provenance, calibration, safe operation or algorithm efficacy. A source attestation is operator-supplied and still needs independent review. Failed or missing checks remain visible.

## Contribution-specific acquisition

Use the [C00–C27 real-data gate](../../configs/contributions/real_data_gate.json) and [dataset programme](../../docs/DATASET_EXECUTION_PROGRAM.md) for missing task-specific modalities and labels. Do not substitute wheel odometry for external ground truth, distance for energy, simulator RGB for real camera frames, or an observed revisit for a proof of return feasibility. Separate offline training, recorded replay, simulated execution, and supervised physical trials. Freeze group-disjoint train/validation/test splits before tuning. Collect physical trials only after explicit safety review.

The required session JSON fields are `source_class` (exactly `operator_attested_physical_recording`), `session_id`, `site_id`, `robot_model`, `source_revision`, `clock_basis`, `operator_attestation`, `calibration_reference`, `license_or_permission`, and `required_topics` (object mapping the exact observed ROS topic to its ROS 2 message type, e.g. `/scan`: `sensor_msgs/msg/LaserScan`). These fields are declarations, not proof; preserve independent review materials. The inspector currently accepts MCAP storage only and requires ROS 2 Jazzy with rosbag2_py, the MCAP plugin and all declared message packages installed.

## Verified native RGB-D perception and relative visual odometry

The [actual run 49658702315](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49658702315/artifacts/16935621816) completed on the pinned original TUM freiburg1_xyz physical Kinect recording. 48/48 image/depth pairs passed the ROS 2 DDS payload comparison, 48 derived PointCloud2 messages were received (172,666 total points), and 47/47 adjacent-frame ORB/PnP estimates were compared with independent reference poses. Translation RMSE 0.0090828824 m and rotation RMSE 0.5482520 degrees were independently recalculated from the downloaded report. See the [retained evidence](../../evidence/native_tum_rgbd_ros2_2026-12-15.json). These are relative-frame errors on a small single-sequence diagnostic, not global trajectory accuracy, calibrated uncertainty, closed-loop SLAM or physical DynNav trials. No motion commanded.

## Real SLAM map planning-only benchmark

[Actual Dingo SLAM result](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49659260905/artifacts/16937209327) generated 165 occupancy updates, final map 554×412 at 0.05 m, 50,241 free and 5,396 occupied cells. The [retained evidence](../../evidence/native_dingo_slam_verified_2026-12-15.json) records hashes and counts. The new [native Nav2 workflow](../../.github/workflows/recorded-slam-native-nav2.yml) uses this exact pinned artifact, conservatively blocks unknown and nonzero cells, applies a hypothetical 0.25 m clearance and checks 8 deterministic query pairs using actual C++ C01/Manhattan ComputePathToPose actions, independent BFS and external master costmap snapshots. No controller, robot motion, physical footprint calibration or absolute ground-truth map accuracy is claimed. Native action results passed; see verified result below.

### Verified native planning on recorded map

[Actual result](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49664386643/artifacts/16939156993): both planners passed all eight queries (16/16 actions), independent BFS costs agreed and all external costmap snapshots had the same hash. [Retained evidence](../../evidence/native_recorded_slam_nav2_verified_2026-12-16.json). Planning only, no closed-loop robot motion or absolute map accuracy claim.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
