# C04–C05 — Chronological returnability supervision (2026-12-14)

Chronological offline fixed-endpoint graph-query supervision on three previously inspected processed real laser-log mirrors. Cumulative later evidence only up to each snapshot; no future leakage into decision. Illustrative distance budget and recovery persistence; NORMAL/CAUTION/HOLD are diagnostic labels, not C05 actuator commands, braking claims or physical return. No independent new dataset.

## Protocol and policy

Use the complete pinned Intel, MIT and Örebro mirrors from the [C04 cross-site study](../../04_irreversibility_returnability/docs/CROSS_SITE_REPLACEMENT_DISTANCE_2026-12-14.md). First half builds the fixed prior graph (25 cm, stride 2, 8 m cap, three observations, smoothed occupancy <=.35 free and >=.65 occupied). Split the second half into ten consecutive nonempty scan-count blocks and accumulate only scans through the current block. No lookahead for classification or route decisions. The endpoint pairs are the same fixed hypothetical queries, not a moving robot trajectory. Snapshot intervals vary in elapsed time; recovery counts updates, not seconds. Each block contains new scans, but observations are correlated and cumulative. Future data are used only for the next-snapshot diagnostic and final archive parity.

At each snapshot the optimistic graph excludes later-observed occupied cells, while the strict graph retains only later-observed free cells; unknown stays unknown. Let D0 be the fixed nominal shortest distance, Do and Ds be current shortest distances (infinite if disconnected). The strict graph is a subgraph of the optimistic graph, both subgraphs of the prior graph. Hence D0 <= Do <= Ds. For illustrative multiplier B in {1,1.25,2}, baseline returns NORMAL iff Do <= B D0, else HOLD. The coverage gate returns HOLD if Do > B D0, CAUTION if Do <= B D0 < Ds, else NORMAL. The persistent gate begins HOLD, immediately applies any downgrade, and requires two consecutive identical desired upgrades. Duplicate callbacks are not part of this block-indexed experiment; a runtime adapter must enforce freshness separately, as in the existing [paired supervisor](C04_C05_PAIRED_SUPERVISOR.md). This is not a replacement of the native C05 state machine or a calibrated safety policy.

## Executed evidence

4467 deterministic software checks including 729 six-update state sequences executed in connected JS. All three raw processed mirror replays executed, connector Git blob metadata and ASCII byte lengths matched. Nominal graph distances, final partition and final optimistic/strict distances match the previous retained archive for all pairs. Native runner hashes exact source bytes. No native Node/CI or ROS execution here.

| Site | Policy (B=1.25) | NORMAL | CAUTION | HOLD | NORMAL without strict budget | Next optimistic violation / NORMAL with next snapshot |
|---|---|---:|---:|---:|---:|---:|
| Intel Research Lab | baseline | 882 | 0 | 18 | 830 | 2/794 |
| Intel Research Lab | coverage_gate | 52 | 830 | 18 | 0 | 0/44 |
| Intel Research Lab | persistent_gate | 44 | 748 | 108 | 0 | 0/36 |
| MIT CSAIL | baseline | 900 | 0 | 0 | 900 | 0/810 |
| MIT CSAIL | coverage_gate | 0 | 900 | 0 | 0 | 0/0 |
| MIT CSAIL | persistent_gate | 0 | 810 | 90 | 0 | 0/0 |
| Örebro | baseline | 882 | 0 | 18 | 798 | 18/810 |
| Örebro | coverage_gate | 84 | 798 | 18 | 0 | 0/72 |
| Örebro | persistent_gate | 72 | 720 | 108 | 0 | 0/60 |

Denominators differ because abstaining policies issue fewer NORMAL labels. Zero violations with zero NORMAL decisions is not efficacy. The next-snapshot diagnostic is not independent truth; no comparison of physical safety, no p-values and no tuning on future labels. Ordered endpoint queries include reverse duplicates, and ten snapshots use cumulative observations. Unknown cells are not proven safe or unsafe. The source pose provenance and original data terms remain independently unverified; raw files not redistributed. All per-query decisions and all three budget factors retained.

Reproduce with locally acquired pinned intel.json, csail.json, orebro.gfs.log from repository root:

```bash
node contributions/05_safe_mode_navigation/experiments/eval_chronological_return_policy.mjs /path/to/inputs /tmp/c04-c05-chronological.json
```

Source revision: `04026521dc8639eefa4736a4afdc84b0a16256f5`; archive blob: `d8e382170d120aee4e18169c294a9a0d288d038e`. Next: actual synchronized ROS messages, footprint/pose calibration, watchdog and command latency, then controlled closed-loop Gazebo events and independently measured return outcomes.
