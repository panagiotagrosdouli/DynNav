# C01 — native PyTorch cross-site experiment (2026-12-10)

Executed locally on the original HeuristicNet class (11-64-64-1), with the original 11 feature definitions reproduced in a separate vectorized evaluation harness, not the existing planner function. CPU PyTorch 2.10.0+cpu, Python 3.13.5, AMD EPYC 9V74, one PyTorch thread. Adam 20 epochs, batch 128, seed 900/901; 1,280 BFS-generated training rows and 48 held-out planning queries per fold. Generated routes are not physically driven trajectories.

Source: pinned preprocessed Intel/MIT scan mirror [YoloPopo/SLAM-Scan-Matching](https://github.com/YoloPopo/SLAM-Scan-Matching/tree/5a09426d33afbf64db3a18c85d98af24d18ae11c/DataSet). Both complete blobs were retrieved via GitHub and their reported blob IDs matched the existing manifest. Reconstructed in isolated JavaScript using the existing C01 map protocol; transferred losslessly as run lengths to the CPU runtime. Derived dimensions, free-cell counts and SHA256 are enforced by the runner. Raw source bytes and maps are not redistributed. Mirror data terms, scan angular calibration and upstream pose provenance remain unverified. Python raw-source reconstruction is implemented but not exercised in this runtime (DNS unavailable); the executed mode was --grid-dir. Do not equate this with independent raw-data replication.

| Train → test | Manhattan expansions / mean ms | Raw neural expansions / mean ms | Tie-break expansions / mean ms |
|---|---:|---:|---:|
| Intel → MIT | 3947.25 / 4.797059 | 3996.854167 / 12.408903 | 3912.8125 / 13.030253 |
| MIT → Intel | 186.0625 / 0.302173 | 78.3125 / 6.272958 | 117.6875 / 6.135031 |

Raw neural suboptimal 4/48 per fold; Manhattan and tie-break 48/48 optimal each fold. Tie-break reduces expansions by 36.75% in MIT→Intel, but increases wall-clock time in both folds. Timing includes full-grid batched prediction per query for learned variants, not a comparison of optimized lazy-inference systems; single timing per method/query, no hardware-real-time guarantee. All 96 queries were rerun with identical training losses, checkpoint SHA256, costs and expansions for all methods; timing not expected to match. Physical trials: 0.

Checkpoint SHA256:
- fold0.pt: e33bedc2aa3c38fd12a606dc8927cabc131fa72a271ee1697ac6726be9c3ba5d
- fold1.pt: 890285c39635cc7d9908505d432e45168a98768877ad68ababc9b218b62226dc

Runner SHA256 as executed locally: ae7380c40edb1e6fe82fb875358c7dafdf1ea50bf7a14500f1ba243d90df8638. Original model source SHA256: e333a997a9ca20cebb2e658e5bb8209a3f6491b81680718bbaab19fe672d64d3.

Reproduce with the pinned files after checking dataset permissions:

```bash
python contributions/01_learned_astar/experiments/eval_native_cross_site.py --source-dir /path/to/DataSet --out /tmp/c01-native
```

This produces checkpoints and a per-query JSON report. Full repository CI, independent raw-source replay and physical operator-approved navigation remain release gates. Existing synthetic controls and historical negative results are preserved.

Per-query observations (timing rounded to six decimal places): [native_cross_site_trials.csv](results/native_cross_site_trials.csv). Fold 0 is Intel → MIT; fold 1 is MIT → Intel. Start and goal are row-major cell indices. Seven focused software control tests passed locally; full CI is not established. The mirror repository advertises MIT licensing, but the upstream dataset rights have not been independently established.
