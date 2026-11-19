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
