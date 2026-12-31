# C05 recorded-time watchdog replay — 2026-12-11

[Protocol frozen before outcomes](../../docs/studies/C05_RECORDED_TIME_GAP_PROTOCOL_2026-12-11.md). Independently reexecuted the existing JS scan evaluator on the pinned Intel (910 scans) and MIT (406 scans) preprocessed data and matched both prior archived summaries, including six state-count and transition comparators. Then executed 20 modes per site (four range-score rules × five timing/controller variants); 26,320 scan-state outputs, same 1,316 observations repeated, not independent samples. Full scan-state and transition traces retained. Source blob identities checked against GitHub metadata; the standalone CLI verifies bytes by Git SHA-1, not executed here. This is a JS transcription of the C05 controller and ideal recorded-clock watchdog, not the native Python/ROS watchdog, a live DDS feed or a physical stop.

| Metric | Intel | MIT |
|---|---:|---:|
| Recorded duration (s) | 2650.859 | 395.829 |
| Gaps >= .5 s | 887 | 382 |
| Gaps >= 1 s | 849 | 200 |
| Gaps >= 2 s | 620 | 2 |
| q10 hysteresis: stop samples | 520/910 | 278/406 |
| q10 hysteresis: held stop time | 59.21% | 69.32% |
| q10 2-s watchdog: stop samples | 860/910 | 280/406 |
| q10 2-s watchdog: held stop time | 97.10% | 69.65% |
| all-min 2-s watchdog: held stop time | 99.13% | 96.66% |
| forward-min 2-s watchdog: held stop time | 96.06% | 4.54% |
| q10 + all-min critical override, 2-s watchdog: held stop time | 97.10% | 89.27% |
| all-min critical while q10 not critical | 54 | 54 |

Zero critical-input non-stop states in all variants; this is a software invariant by construction, not a sensor sensitivity or collision guarantee. Exact deadline precedence, startup and late-feed recovery tested in the replay; no tail beyond last timestamp. Held-time calculation is zero-order-held diagnostic state between observations and modeled deadlines, not a hardware timing measurement. Sparse Intel sampling strongly confounds sample-count recovery and watchdog activity. An all-beam minimum is not necessarily a collision hazard; forward-only is not adequate for omnidirectional motion, and the assumed scanner axes are unverified. No threshold tuning, no original raw-byte equivalence, no independent collision/obstacle truth, no measured physical brake response. Retain the old synthetic threshold-ablation as software-only evidence, not real risk reduction. Historical genuine Dingo native replay remains separate.

[Summary](../../evidence/c05_recorded_time_gap_summary_2026-12-11.json), [Intel traces](../../evidence/c05_recorded_time_gap_intel_trace_2026-12-11.json), [MIT traces](../../evidence/c05_recorded_time_gap_mit_trace_2026-12-11.json).

Replay:
```bash
node contributions/05_safe_mode_navigation/experiments/eval_recorded_time_gap.mjs /path/to/inputs evidence/c05_two_site_lidar_supervisor_2026-12-10.json /tmp/c05.json
```
Remaining gate: verified original bags and native full-rate replay on actual header and bag clocks, measured footprint/braking/clearance and independently supervised physical trials. Do not select watchdog timeout from sparse archival scans.
