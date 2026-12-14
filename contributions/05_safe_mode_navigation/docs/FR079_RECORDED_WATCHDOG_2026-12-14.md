# C05 — Freiburg FR079 recorded scan and watchdog replay (2026-12-14)

New C05 external-site replay of complete pinned Freiburg FR079 CARMEN FLASER mirror. Real recorded ranges and logger timestamps; diagnostic standalone state machine transcription, not native ROS actuation, calibrated risk or collision ground truth. Fixed thresholds and virtual deadline sensitivity; no actual arrival-time watchdog measurement.

## Provenance

The [University catalogue](https://www.ipb.uni-bonn.de/datasets/) and [MIT archive](https://hdl.handle.net/1721.1/62290) identify FR079 as a real Pioneer 2/LMS laser and odometry recording by Cyrill Stachniss. The MIT archive offers raw and scan-matched files under CC0. We retrieved the entire 10293242-byte [pinned public mirror](https://github.com/xiaofeng419/SLAM-2D-LIDAR-SCAN/blob/d469252f5b33e574bd239ad2625779497ac1d4cc/DataSet/RawData/fr079.clf) with Git blob metadata 623a2c6ded99c1fb4c0b1ef7697547bec08cf32d; matching byte count. We have not matched this mirror to the archive's original compressed checksums or verified its pose provenance. No raw bytes redistributed. The standalone script verifies the Git blob hash directly. Native execution was blocked by DNS in the local environment, but the same functions were executed on the complete retrieved mirror in connected JavaScript.

## Protocol

Parse all FLASER records in file order (360 ranges each, six pose fields, two timestamps and host); require increasing logger time. No synthetic scans. Use 0.5-degree angular spacing from the log parameter, assumed first angle -90 degrees, forward sector +/-15 degrees; axis calibration is unverified. Ranges below 0.05 m are invalid, ranges above 8 m right-censored. Risk proxy clip((2-d)/1.5,0,1), thresholds .70/.45/.95, activation 2, recovery 3, cooldown 2 from existing C05 defaults. Compare q10 instantaneous, q10 hysteresis, forward minimum hysteresis, fused maximum of the three risk proxies with coverage fault below 90%, and fused virtual log-gap watchdog with illustrative deadlines .25/.5/1 s. The all-beam minimum is a reference proxy, not a collision label. Gap > deadline inserts one critical state update before processing the next observed scan; counts deadline events and transitions from non-stop to stop separately. No data arrive during gaps. These virtual deadline decisions are not measured callback latency or braking. Counts are per observed scan, not elapsed time. Thresholds were selected as fixed illustrative settings, not fit to FR079. No train/test or generalization claim.

## Executed results

- 4934 scans, 1776240 ranges, 1061.489 s recorded span.
- 1519 all-min critical proxy scans, 721 not critical under q10, 1391 not critical under forward-min.
- Median logger gap 0.234457 s; max 0.694906 s; counts above deadlines {"1":0,"0.25":459,"0.5":3}.
- 11003 software assertions/updates (including repeated deterministic traces, not independent trials). Full scan invariants verified.

| Policy | NORMAL | SAFE_MODE | EMERGENCY_STOP | Reference-critical not stopped | Gap events | Virtual new stops |
|---|---:|---:|---:|---:|---:|---:|
| q10_instant | 2575 | 1561 | 798 | 721 | 0 | 0 |
| q10_hysteresis | 1495 | 1047 | 2392 | 229 | 0 | 0 |
| forward_hysteresis | 3848 | 847 | 239 | 1302 | 0 | 0 |
| fused_hysteresis | 309 | 535 | 4090 | 0 | 0 | 0 |
| fused_watchdog_0.25 | 38 | 149 | 4747 | 0 | 459 | 13 |
| fused_watchdog_0.5 | 309 | 535 | 4090 | 0 | 3 | 0 |
| fused_watchdog_1 | 309 | 535 | 4090 | 0 | 0 | 0 |

The fused rule's reference-critical invariant follows by construction, not independent evidence of safety. It may incur excess stops; no independent hazard ground truth or collision outcome exists here. Log timestamp gaps are not actual sensor transport failures. Native Python controller, ROS/Gazebo and physical stop latency are not validated by this replay.

```bash
node contributions/05_safe_mode_navigation/experiments/eval_fr079_recorded_watchdog.mjs /path/to/fr079.clf /tmp/c05-fr079.json /tmp/c05-fr079-trace.jsonl
```
