# C01 — MIT CSAIL third-floor recorded LiDAR diagnostic (2026-12-13)

New exploratory offline evaluation, not blind confirmation. Source: StachnissLab robotics 2D laser datasets https://www.ipb.uni-bonn.de/datasets/ ; mirror xiaofeng419/SLAM-2D-LIDAR-SCAN revision d469252f5b33e574bd239ad2625779497ac1d4cc, file DataSet/RawData/mit-csail-3rd-floor-2005-12-17-run4.log, Git blob e6dc6aaceb44eaca7b628e59cfff9646ef15205b, 8,305,404 ASCII bytes. Connector-reported identity and length matched; native CLI hash replay pending. Source rights and pose accuracy require independent audit. Do not redistribute raw bytes. MIT is already an exposed institution; this log is not established as an independent physical site.

The CARMEN ROBOTLASER1 header gives 361 measurements, start angle -pi/2, FOV pi, increment pi/360. Read first laser pose triplet after remission fields, use every third scan, shared 0.25 m grid and 8 m cap, every second beam, conservative unknown blocking. Raw pose reconstruction, not SLAM ground truth. 1988 recorded scans; 663 selected, 120003 rays; grid 221 x 214, 18378 free cells. Fixed 12 goals x 8 generated reachable starts; frozen ALT16 models, no fitting here. All 960 cost/path checks passed in isolated JS; no native timing or physical claims.

| Method | Mean expansions | Saving vs Euclidean % |
|---|---:|---:|
| ALT_0 | 2060.32 | -904.53 |
| ALT_4 | 653.71 | -218.72 |
| ALT_8 | 396.38 | -93.26 |
| ALT_16 | 227.22 | -10.78 |
| ALT16_euclidean | 205.10 | 0.00 |
| learned_Intel Research Lab | 217.28 | -5.94 |
| learned_Intel Research Lab_lazy | 217.28 | -5.94 |
| learned_MIT CSAIL | 215.20 | -4.92 |
| learned_MIT CSAIL_lazy | 215.20 | -4.92 |
| oracle | 181.81 | 11.36 |

The diagnostic oracle uses exact goal distances and is not deployable. ALT_0 is Manhattan. Within-site cluster bootstrap is descriptive, not a population interval. See full rows and effects in results/mit_third_floor_2026-12-13.json. Preserve negative results and distinguish source recordings from generated planning tasks.

Replay from C01:
```sh
node experiments/eval_mit_third_floor.mjs /path/to/mit-csail-3rd-floor-2005-12-17-run4.log results/plateau_pairwise_mlp_2026-12-12.json
```

## Current literature and acquisition
- Futuḥi et al., ICLR 2026, Learning Admissible Heuristics for A*: Theory and Practice, https://proceedings.iclr.cc/paper_files/paper/2026/hash/7f3b25e39e0f0330435d1ffc1d6fa193-Abstract-Conference.html — direct comparator for admissibility; not reproduced.
- Transformer heuristic learning, Information Sciences 739 (2026), DOI 10.1016/j.ins.2026.123149 — compare correction and path-probability guidance separately from tertiary tie rank.
- Crocetti et al., Journal of Field Robotics (2025), DOI 10.1002/rob.22595; LUCID https://github.com/isarlab-department-engineering/LUCID — three indoor occupancy maps, raw robot recordings; PNG bytes unavailable through current text-only connector and native DNS. No evaluation claim.
- ESTS ROS dataset https://github.com/Pr-mabouzahir/ESTS-ROS-Dataset — real TurtleBot4 ROS2 source, data archives not obtained.
- M2CS, Journal of Field Robotics, DOI 10.1002/rob.22468 — synchronized dynamic-scene sensors and labels; acquisition candidate, not executed.
- Own ROS2 physical data: zero new bags; use RealSLAM pipeline on commissioned hardware, independently validate clocks, calibration, TF and footprint. CI issue #298 unresolved. No test bypass or main merge.

Research scope: static optimal point-cell search on recorded-derived maps is distinct from dynamic/physical navigation. Do not present current results as proof of learned superiority, safety or independent confirmation. Freeze a prospective protocol with new sites, compare official baselines with matched graph, execute raw replay and native benchmark, then separately validate physical navigation.
