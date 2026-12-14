# C01 — source provenance, replay and release gates (2026-12-10)

## New executed verification

PR #326 is merged at main revision `331a43145135150834c0db1cdf1371e164041e72`. Both complete pinned preprocessed JSON files were re-retrieved through GitHub. A separately implemented integer-key JavaScript occupancy accumulator reconstructed the full grids; SHA-256 (checked against the standard abc test vector) exactly matched the grid digests enforced in the native PyTorch runner:

| Source | Scans | Rays processed | Grid (rows × columns) | Free cells | Grid SHA-256 |
|---|---:|---:|---|---:|---|
| Intel | 910 | 81,900 | 273 × 310 | 14,500 | `6e525e5ea603d262d292aaf95e57e9f66798c3979cb877d2069cbb1416c282ff` |
| MIT CSAIL | 406 | 73,486 | 214 × 224 | 16,514 | `d19180bff47c45353c2d8eefd13c3cbdbf9ca7bafd9ac0a31ac7680e0fb9d813` |

This is reconstruction from the preprocessed mirror, not from original CARMEN logs; the Python raw-source branch remains unexecuted locally due to DNS. No raw third-party data or derived grids redistributed.

The retained native evidence archive was reopened locally. Both checkpoints loaded with PyTorch weights_only=True into the original HeuristicNet; all 4,993 parameters per model finite. SHA-256 agrees with both retained reports. Costs and expansions of all 288 method-query combinations agree between the two native runs; all 96 Manhattan and tie-break paths match the BFS reference; raw primary has eight suboptimal paths. The original local runner blob equals main's Git blob `6682dc9e68e16b5a1d33bacf52ad24f08ffb9b7b`; the original model blob equals main's `221eebda7bea4b2cae3c1a41e3ce48f6df6ac28a`. Regenerating the reference CSV from the first report produces exactly main's Git blob `27e8a192510ec32fda53992c0179d450905537ab`.

Re-executed seven focused controls from the archived test file (7 passed). New verifier was executed against both retained native reports and both saved checkpoints; a modified tie cost was rejected. Its SHA-256 as locally tested is `e8b011f36b19ef8a887e2183331cc18c354711133533aa76290b72dc7afe1461`. No new physical trial, new training, independent laboratory replication, or full CI success is claimed.

## Data attribution and terms

- Intel Research Lab: original data provided by Dirk Hähnel. MIT CSAIL: recorded by Cyrill Stachniss. [StachnissLab dataset index](https://www.ipb.uni-bonn.de/datasets/index.html).
- Andrew Howard and Nicholas Roy (2003), [The Robotics Data Set Repository (Radish)](https://radish.sourceforge.net/), makes its datasets available under Creative Commons Attribution and requests provider acknowledgment.
- The [pinned mirror README](https://github.com/YoloPopo/SLAM-Scan-Matching/blob/5a09426d33afbf64db3a18c85d98af24d18ae11c/README.md) explicitly states 910 Intel / 406 MIT readings, 180-degree field of view, wheel odometry, and original providers; the mirror [MIT license](https://github.com/YoloPopo/SLAM-Scan-Matching/blob/5a09426d33afbf64db3a18c85d98af24d18ae11c/LICENSE) covers software and associated documentation. The mirror supplies 180 and 361 range values per scan respectively. The exact raw-log selection, pose conversion and endpoint angular conventions have not been independently traced; the 180-degree inclusive endpoint projection remains a documented reconstruction choice. Upstream Radish terms do not by themselves establish rights for every derivative or verify its provenance.

## Reproducibility

The new dedicated workflow fetches pinned source observations, runs the existing hash-checking native runner, and compares all queries to the retained CSV. It does not suppress failures or upload third-party raw data. Exact reproducibility across environments is tested, not assumed; timing is not compared for equality.

```bash
python contributions/01_learned_astar/experiments/eval_native_cross_site.py --source-dir /path/to/DataSet --out /tmp/c01-native
python contributions/01_learned_astar/experiments/verify_native_cross_site.py --report /tmp/c01-native/report.json --reference contributions/01_learned_astar/results/native_cross_site_trials.csv --checkpoints /tmp/c01-native
```

## Remaining release gates

[CI attempt 2](https://github.com/panagiotagrosdouli/DynNav/actions/runs/48559387166) failed again, with all job steps and log URLs null; the Python 3.12 log endpoint returned 404 BlobNotFound. Main push CI also failed ([run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/48559669901)). The underlying cause is not established; neither code failure nor passing full CI may be inferred. No branch protection, billing, or test-bypass change.

Physical navigation: zero verified C01-controlled hardware trials. Existing [hardware protocol](PHYSICAL_ROBOT_PROTOCOL.md) remains mandatory; onsite approved platform, operator and actual synchronized traces are required.
