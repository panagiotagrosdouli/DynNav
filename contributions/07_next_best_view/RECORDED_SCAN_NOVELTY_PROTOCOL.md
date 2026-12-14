# C07 — Recorded scan novelty protocol

[Ελληνικά](RECORDED_SCAN_NOVELTY_PROTOCOL_GR.md)

## Recorded LiDAR novelty — 2026-12-10

[Protocol](RECORDED_SCAN_NOVELTY_PROTOCOL.md) · [Ελληνικά](RECORDED_SCAN_NOVELTY_PROTOCOL_GR.md) · [All measured-derived evaluation rows](../../evidence/c07_intel_recorded_novelty_2026-12-10.json).

Actual offline first calculation: 910 recorded Intel Research Lab FLASER scans; 455 initial, 455 sequential evaluation. 27,300 sampled valid beams in evaluation, 1,896 newly observed grid cells. MAE (cells) 17.466 for optimistic ray novelty prediction, 4.804 for preceding-scan gain, 16.478 for initial-prefix mean. Negative result: optimistic prediction is inferior to both baselines. Four original timestamp inversions retained in provenance and stable timestamp sorting used. Corrected scan poses, processed public mirror, single recorded trajectory; no measured Shannon entropy, independent ground truth, physical action, returnability benefit or alternative-view outcome. No generated observation data. Independent Python replay pending; original source bytes are not redistributed.

Source: Intel Research Lab, Dirk Hähnel, public processed [GFS log mirror](https://github.com/xiaofeng419/SLAM-2D-LIDAR-SCAN/tree/d469252f5b33e574bd239ad2625779497ac1d4cc/DataSet/RawData). Pinned 1,742,833 bytes and Git blob c897ef6c82d47e521abaa7b834f43699c89ac950; the independent replay also records SHA-256. Original raw log provenance/license not established; no source redistribution. Use 0.25 m grid, every third of 180 rays, declared -90 degrees + index convention, 0.05 m minimum and 8 m cap. Actual recorded rays update cells; occupied wins within scan, last observed label across scans. Before each scan update, count unknown cells along capped rays until prior occupied cells. Compare with preceding observed novelty and mean of first 455 scans. Evaluation is rolling; corrected pose may use future measurements, so not an online causal experiment. Do not equate observed novelty with entropy or NBV policy performance. MIT CSAIL is a candidate external sequence but has not been evaluated.

```bash
python contributions/07_next_best_view/experiments/eval_recorded_scan_novelty.py --download --source-file /tmp/c07-intel.gfs.log --output results/c07_recorded_novelty/report.json
```
