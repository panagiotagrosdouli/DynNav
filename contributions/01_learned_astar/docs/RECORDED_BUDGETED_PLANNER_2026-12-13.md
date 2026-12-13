# Recorded-grid shared-budget certified planner — 2026-12-13

Replays the exact previously exposed MIT third-floor and corrected Örebro CARMEN logs using the existing grid reconstruction and pinned NGCO calibration/test protocol. This is exploratory recorded-derived static point-cell search, not independent-site confirmation, SLAM accuracy validation or physical navigation. Raw logs retrieved from their original mirror repositories by pinned Git blob identity; connector returns text. Native CLI verifies Git hashes when run with local files; native hash replay was not executed in this session. Map summaries exactly match prior reports. No raw bytes redistributed.

Sources: [MIT mirror](https://github.com/xiaofeng419/SLAM-2D-LIDAR-SCAN/blob/d469252f5b33e574bd239ad2625779497ac1d4cc/DataSet/RawData/mit-csail-3rd-floor-2005-12-17-run4.log), blob e6dc6aaceb44eaca7b628e59cfff9646ef15205b; [Örebro mirror](https://github.com/Swepz/occupancy-grid-lidar/blob/aa660985d01f4ec3ebb9405a328950db4f3ad533/data/input/orebro.gfs.log), blob 377161a5cec7cdb59786646d859eb4b49c02c2fa. Prior NGCO report blob bd13035653bf0644ed1802c18a4d4eb234a184df. Rights and poses not independently audited. Same 0.25 m grid, 8 m ray cap, conservative unknown blocking, fixed 16 candidates and previously used 24 calibration queries, 96 held-out tasks per cardinality. Calibration/test endpoint sets are disjoint, not independent maps. Each backend uses a fixed 150,000 A* expansion budget for global subset selection (not total CPU or runtime), tie pruning on. Shared cap is minimum representable typed payload + 16,384 bytes. Audit all 65,536 masks × 24 queries per site on separate tables; compare all selector fields to dense32. Evaluate integrated output, full ALT and available incumbent diagnostic separately with independent BFS costs and path validation. The integrated planner uses full ALT on incomplete certification. A best incumbent is not a certified subset unless certified=true; global lower bound remains valid. Prior finite-pool objective is an upper bound on the global optimum, not the global optimum itself. Held-out means are descriptive.

| Site | k | Certified | Best calibration objective | Lower bound | Prior finite pool | A* work | Shared final bytes | Dense bytes | Integrated test mean |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| MIT third floor | 4 | false | 7605 | 3741 | 8612 | 150000 | 9912 | 6291456 | 205.10 |
| MIT third floor | 8 | false | 5171 | 3741 | 5308 | 150000 | 9912 | 6291456 | 205.10 |
| Orebro | 4 | false | 6645 | 3927 | 6550 | 150000 | 7440 | 6291456 | 159.81 |
| Orebro | 8 | false | 4861 | 3927 | 5144 | 150000 | 7440 | 6291456 | 159.81 |

All 3145728 mask/query comparisons match, all four selector results match exactly across backends, and all returned routes pass independent BFS and adjacency checks. No process memory measurement, native elapsed time, new physical trial, learned-policy integration or green CI claim. Typed table cap excludes landmark distances, BFS, temporary histograms, object overhead and GC. No exhaustive global winner comparison performed on these real maps; certificate status and intervals are reported explicitly.

## Interpretation

The shared representation retains 9,912 bytes on MIT and 7,440 on Örebro, versus 6,291,456 bytes per site for dense32 (99.84% and 99.88% lower typed bound-table payload, respectively). The adaptive landmark distance arrays remain 1,513,408 and 1,985,280 bytes respectively, outside the shared cap. All four global selections stop with unresolved candidates at the 150,000-expansion budget; none is certified. The integrated planner therefore uses full ALT in all conditions. Three incumbents improve the earlier finite-pool calibration objective; Örebro k=4 is worse. This does not imply a globally optimal subset, or a held-out path search improvement. The diagnostic incumbent increases mean held-out expansions relative to full ALT in all conditions. There are 1152 method/condition path checks on repeated tasks (96 per site, reused across cardinalities), not 1152 independent real robot trials. Raw-data replay requires the external files; no new CI workflow downloading external datasets was added. Existing tests remain unchanged. The retained result reflects actual isolated JavaScript replay, not execution of the native CLI. Future work: resume/warm-start certified selection using a validated finite-pool incumbent and report budget curves; measure native full-pipeline time and RSS separately.

## Reproduce

```sh
node contributions/01_learned_astar/experiments/eval_recorded_budgeted_planner.mjs MIT.log orebro.log ngco.json 150000
```
