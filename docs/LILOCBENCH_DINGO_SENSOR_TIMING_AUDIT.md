# LILocBench Dingo — recorded LiDAR/Odometry bag-time audit

## Research question

For the official `dynamics_0` physical Clearpath Dingo recording, how close is the **ROS bag recording timestamp** of every front LaserScan message to its nearest Odometry message? This determines whether a nearest-sample join is *temporally plausible at the bag-record level*. It does **not** establish hardware clock synchronization or sensor-frame registration.

## Reproducible protocol

- Source: LILocBench original `bagfiles_no_cams/dynamics_0.bag`, SHA-256 `df4abb923df1bb1ff46326abab8667188f4bc17e7ae12ea16905e9d632470c58`, 38,063,988 bytes.
- Chosen topics: `/laser_scan_front/scan` (LaserScan) and `/dingo_velocity_controller/odom` (Odometry).
- Time basis: **ROS bag record timestamps** in nanoseconds; neither sensor header stamps nor TF transforms.
- Join: for every LiDAR record find nearest Odometry record by absolute bag timestamp using binary search. Do not interpolate additional observations.
- Predeclared acceptance window: nearest message at most 100 ms away.
- Metrics: number of observations, matched fraction, absolute time difference median, p95 and max.
- The published aggregate is in `app/data/recorded_dingo_timing_summary.json`, reproduced by `scripts/analyze_recorded_sensor_timing.py`.

## Observed results — 19 November 2026

| Metric | Recorded value |
|---|---:|
| Front LaserScan messages | 2,400 |
| Odometry messages | 2,328 |
| LaserScan records with nearest Odometry at most 100 ms away | 2,400 / 2,400 |
| Unmatched LaserScan records | 0 |
| Median absolute bag-time offset | 17.028066 ms |
| 95th percentile | 32.766627 ms |
| Maximum | 65.072638 ms |

Source execution: [GitHub Actions run 44496393141](https://github.com/panagiotagrosdouli/DynNav/actions/runs/44496393141).

### Reproduce

```bash
python -m pip install -e ".[dashboard,dev]" "rosbags>=0.10,<0.11"
python scripts/analyze_recorded_sensor_timing.py /path/to/dynamics_0.bag \
    --tolerance-ms 100 --output results/real_data/timing_summary.json
python -m pytest -q tests/test_recorded_sensor_timing.py tests/test_recorded_sensor_timing_report.py
```

## Interpretation and limitations

The observed **zero unmatched scans under 100 ms** supports a bag-time proximity statement *for this recording and this threshold*. It does not prove that every laser beam corresponds to a synchronous odometry pose: acquisition time within a scan, sensor header time, network or bagging latency and frame transforms were not audited. The physical Dingo did not run DynNav. This study does not estimate collision probability, dynamic obstacle trajectories, tracking uncertainty, or action-triggered safe-return success. A physical navigation effectiveness comparison requires a separate controlled design.

Dataset citation: Trekel et al., LILocBench, IROS 2025, CC BY-NC-SA 4.0. Raw dataset is not redistributed.

## Header timestamp and TF-frame audit — 19 November 2026

A separate decoder examined the same SHA-256-pinned original ROS bag. [Original execution](https://github.com/panagiotagrosdouli/DynNav/actions/runs/44497897814).

| Measurement | Recorded result |
|---|---:|
| Valid LaserScan header stamps | 2,400 / 2,400 |
| Valid Odometry header stamps | 2,328 / 2,328 |
| Median bag minus LaserScan header timestamp | 0.147629 ms |
| Median bag minus Odometry header timestamp | 0.438025 ms |
| TF transform records decoded | 18,931 |
| Distinct TF frame edges | 32 |
| Undirected recorded `scan_front_link`–`odom` TF graph connection | **Not found** |

**Critical interpretation:** The recorded TF graph does not provide an observed complete frame-name chain from front scan frame to `odom`. This prevents asserting a verified spatial join based on this bag alone. A frame-name path, even if present, would not prove each time-varying transform lookup succeeds. In addition, bag-minus-header differences are not a clock synchronization calibration. This is a missing-evidence boundary rather than evidence that any robot sensor was physically faulty.

The new read-only Streamlit inventory and pinned `app/data/recorded_dingo_header_tf_summary.json` retain the full measured graph and hashes. To reproduce, run:

```bash
python scripts/audit_recorded_dingo_header_tf.py /path/to/dynamics_0.bag \
  --output results/real_data/header_tf_summary.json
```

**Next gate:** verify intended `odom → base_link` relationship from the robot TF/odometry configuration or independent transform source, then perform timestamp-indexed TF lookup with explicit extrapolation diagnostics. Do not fabricate the missing frame relation from odometry pose without declaring the transform construction assumptions.

## Candidate Odometry frame bridge — recorded-data observation

A subsequent check of the **same genuine ROS 1 bag**, recorded in [Actions run 44505837211](https://github.com/panagiotagrosdouli/DynNav/actions/runs/44505837211), found:

| Recorded observation | Value |
|---|---|
| Odometry header parent `frame_id` | `odom` (2,328 messages) |
| Odometry `child_frame_id` | `base_link` (2,328 messages) |
| LaserScan header frame | `scan_front_link` (2,400 messages) |
| TF edge connectivity from `base_link` to `scan_front_link` | Yes, frame names only |
| Nearest Odometry header at most 100 ms from LiDAR header | 2,400 / 2,400 |
| Median absolute header mismatch | 17.1284865 ms |
| Maximum absolute header mismatch | 65.238591 ms |
| Time-indexed TF lookup | **Not performed** |
| Derived Odometry pose installed as `odom → base_link` TF | **No** |

The finding narrows the engineering gap: the Odometry message **declares** a pose of `base_link` in `odom`, which could supply the missing link when combined carefully with the scanner's extrinsics. However, odometry poses were **not** emitted as TF transformations in the inspected bag. The recorded TF frame-name graph alone remains incomplete.

The next scientific gate is to explicitly reconstruct and verify SE(3) transforms using validated orientation quaternions, actual scan acquisition times, documented interpolation/extrapolation limits, and uncertainty. Only then can we attempt spatially registered LiDAR measurements on the real map. A header-time nearest-neighbor join is **not** that verification.

## Sampled real LiDAR endpoint reconstruction in `odom` — 19 November 2026

The original dataset contains the direct scanner relation `base_link → scan_front_link` in **dynamic `/tf`** (1,598 matching recorded transforms), not as a direct `/tf_static` record. Our initial static-only projection deliberately returned a **blocked result with zero projected points**. We corrected the analysis to use **recorded dynamic transforms**, selected with bounded header-stamp nearest-neighbor matching, rather than injecting a fabricated static extrinsic.

The explicit offline model composes: recorded scanner ray → sampled recorded scanner-to-base transform → nearest recorded Odometry pose for `base_link` in `odom`. Quaternion validity is checked; no extrapolation beyond observed Odometry or TF time coverage is accepted; scan motion is not deskewed. The code is `scripts/project_dingo_lidar_odom_offline.py` with geometry regression tests.

| Metric | Verified recorded-data result |
|---|---:|
| Source ROS bag | Original LILocBench `dynamics_0` (same pinned SHA-256) |
| Selected LaserScan messages | 120 (stride 20) |
| Selected scans projected | 119 |
| Scans rejected for odometry time coverage | 1 |
| Scans rejected for dynamic TF coverage/tolerance | 0 |
| Valid observed laser endpoints sampled and transformed | 4,838 (beam stride 20) |
| Matching dynamic scanner TF transform records | 1,598 |
| Maximum accepted Odometry header difference | 35.967196 ms |
| Maximum accepted TF header difference | 49.619095 ms |
| Sampled endpoint bounds in `odom` XY coordinates | x=[145.452, 167.121] m, y=[-29.001, -2.328] m |

Source execution: [GitHub Actions run 44507387642](https://github.com/panagiotagrosdouli/DynNav/actions/runs/44507387642). Full pinned report: `app/data/recorded_dingo_odom_projection.json`.

**What this does not establish:** validated scan-time `tf2` lookups, per-beam motion correction, calibration quality, uncertainty bounds, `map ↔ odom` alignment, occupancy agreement, dynamic obstacle truth, collision probability or controlled comparison of DynNav planners. The numeric coordinates are in the *recorded odometry frame* and must not be superimposed on a ROS `map` without separate frame validation. The results are observed data plus a declared geometric model, not observed physical robot actions by DynNav.

To reproduce:
```bash
python scripts/project_dingo_lidar_odom_offline.py /path/to/dynamics_0.bag \
  --max-scans 120 --scan-stride 20 --beam-stride 20 --tolerance-ms 100 \
  --output results/real_data/odom_projection_preflight.json
```

## Candidate Odometry–Ground Truth SE(2) alignment (held-out)

On 19 November 2026, the real-data workflow [run 44513002840](https://github.com/panagiotagrosdouli/DynNav/actions/runs/44513002840) paired **2,328** timestamped Odometry XY observations with unique, monotonically indexed official TUM ground-truth XY samples. The recorded original ROS bag and original GT text both passed pinned SHA-256 validation.

A **single unscaled planar rigid fit** was estimated using the first 70% of paired observations. The final 30% was **not used to fit** the transform and served as a chronological held-out check.

| Metric | Fitting 70% | Held-out later 30% |
|---|---:|---:|
| Paired samples | 1,629 | 699 |
| Position RMSE | 0.144877 m | 0.407258 m |
| Median positional error | 0.084405 m | 0.370052 m |
| 95th percentile error | 0.296202 m | 0.570777 m |
| Maximum positional error | 0.369286 m | 0.595493 m |

Median absolute pairing time difference: 0.012500 s. Maximum: 0.042703 s, both under the declared 0.1 s limit. Candidate fitted planar rotation: -0.980575 rad; candidate XY translation: [-71.6191, 134.9332] m. These values belong to the *fitted trajectory-to-trajectory mapping* and **must not be published as a certified `map→odom` ROS TF**.

The held-out RMSE is substantially higher than the fitting RMSE. Interpretation must account for possible odometry drift, scene/time variation, and, crucially, the fact that the ground-truth pose origin may not be `base_link`. Header matching is not independent clock synchronization validation. Ground-truth poses falling in free occupancy-map cells do not close the frame/extrinsic validation gap.

Reproduce:
```bash
python scripts/fit_dingo_odometry_to_ground_truth.py \
  /path/to/dynamics_0.bag /path/to/gt_poses.txt \
  --tolerance-s 0.1 --output results/real_data/odom_gt_alignment.json
```

This is a descriptive, held-out geometric diagnostic. Do not claim online localization accuracy, `map→odom` transform validity, registered LiDAR measurements, planner success or physical DynNav robot trials.
