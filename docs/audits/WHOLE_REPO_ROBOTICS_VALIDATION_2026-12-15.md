# Whole-repository robotics engineering validation — 2026-12-15

Inspected immutable main [a0ae0455b1d2e6a05319a5b176014949fa66c9c7](https://github.com/panagiotagrosdouli/DynNav/tree/a0ae0455b1d2e6a05319a5b176014949fa66c9c7). Recursive Git tree returned untruncated: 4,063 tracked blobs, 1,668 Python files, 10 .cpp files, 22 package.xml declarations (nine canonical packages under ros2_ws/src; legacy workspaces and other package declarations remain separate). This is a whole-tree inventory with selective source and CI review, not a line-by-line code/security audit.

| Engineering area | Canonical implementation | Required validation |
|---|---|---|
| C++ and Python | dynnav/, ros2_ws/src/dynnav_nav2_cpp/, scripts/ | native build/tests, exact-source execution; new full original Dingo DDS parity test pending |
| Perception and sensors | dynnav/recorded_dingo_adapter.py, ros2_ws/src/dynnav_bringup/, contribution adapters | original LiDAR and RGB-D acquisition, typed fields, missing modality rejection, calibrated intrinsics/extrinsics |
| Localization | SLAM Toolbox, TF, odometry, C02 | independent pose reference, timestamp and transform validation, ATE/RPE and calibration |
| Navigation | Nav2 C++ plugin, contribution native paths, C00 action-triggered hazard study | strict action status, measured pose/odometry and physical supervised repeatability |
| Recorded datasets | configs/contributions/real_data_gate.json, configs/contributions/dataset_program.json | 28 tracks C00–C27, immutable source/recording/split provenance, no synthetic substitutes |
| Simulation | dedicated SDF fleet C01–C26; C27 separate theory reference | verified exact-source mission reports and original Gazebo/RViz recordings |
| Physical system | scripts/real_robot/README.md and inspect_capture.py | operator-supplied real bag, calibration, physical safety review, independent measured outcomes |

## Evidence decision

Both PR #458 and #459 were merged before this review. Their proposed implementation does not prove complete validation. Run 49654238684: the original CI contract job succeeded. C01/C02/C05/C06 completed with exit 0 within their limited scope; C03/C04 failed strict FollowPath execution (code 105). C03 final localization error 0.11952 m; C04 second-leg final error 0.16137 m. Preserve those outcomes and original videos. Do not weaken the success criteria.

New native replay reads all 2,400 original Dingo LaserScan and 2,328 Odometry messages from the pinned 38,063,988-byte dynamics_0 ROS1 bag and compares all ROS2-representable payload fields via independent C++ receiver acknowledgements and receipt logs. Noncryptographic field parity supplements, never replaces, original bag SHA-256. It runs in a localhost isolated DDS graph and issues no movement. Execution is pending CI.

The physical-capture inspector accepts only a supplied MCAP session and explicit topic/types, verifies metadata/file framing and independently decodes required messages; the operator's physical-source claim is not independent proof. No physical capture is available to run this now.

## All research tracks

The existing [real-data gate](../../configs/contributions/real_data_gate.json) covers C00–C27. [Dataset execution programme](../DATASET_EXECUTION_PROGRAM.md) gives individual reports and workflows for C01–C27; C00's distinct original-data workflow is [.github/workflows/c00-recorded-history.yml](../../.github/workflows/c00-recorded-history.yml). Every track remains subject to its own unresolved scientific gate, even if a replay succeeds. Formal theorem proof and synthetic known-answer regressions are separate from physical evidence.

The current programme must not label a source URL or retained report as complete real-world validation. Acquire missing modalities and independently adjudicated outcomes; use disjoint sessions/sites where feasible. Physical robot access, hardware drivers, emergency stop, calibration, authorization, consent and licenses cannot be fabricated or inferred from public datasets. Continue to retain negative outcomes and historical files rather than remove evidence.
