# C06 chronological MiR100 received-signal bounds — 2026-12-11

[Protocol frozen before outcomes](../../docs/studies/C06_CHRONOLOGICAL_RSSI_PROTOCOL_2026-12-11.md). Retrieved ten pinned real CSVs from the original dataset repository GiovanniPettorru/multimodal-RSSI-localization-dataset at 561d4a80b710c77be59cc779a7fe53233394093e (DOI 10.1016/j.future.2026.108634). 71,576 raw rows, 69,138 accepted received-packet rows and 2,438 excluded rows; all ten file accounting records and eight prior retrospective folds exactly matched the archived report. Source Git blob identities checked via connector; standalone CLI additionally checks local source bytes. No new raw rows, anchor identifiers or source files redistributed; license terms remain unresolved.

New forward-only split: June 26 training, June 28 calibration, July 3 and July 5 test, separate BLE and WiFi. Test packets 36,037 in total, within four radio-date groups (not independent trials). The spatial point predictor uses 1 m cells with >=5 training packets per anchor, falling back to anchor or global median. The lower bound subtracts a one-sided empirical finite-sample quantile of overprediction from the calibration date. No future training or test tuning; no distribution-free coverage claim under temporal shift.

| Radio/test day | n | Anchor MAE dB | Spatial MAE dB | Spatial 95% bound coverage | Weak packets detected / observed | False alerts |
|---|---:|---:|---:|---:|---:|---:|
| BLE July 3 | 13,941 | 5.865 | 5.451 | 93.64% | 164/574 | 2,743 |
| BLE July 5 | 1,850 | 4.962 | 4.425 | 97.95% | 6/19 | 360 |
| WiFi July 3 | 17,609 | 6.591 | 5.848 | 97.47% | 5/67 | 403 |
| WiFi July 5 | 2,637 | 6.505 | 5.595 | 96.47% | 0/12 | 89 |

Spatial MAE improves in all four groups, but both point predictors detect zero packets below -75 dBm. The 95% spatial lower bound uses 12 dB BLE / 13 dB WiFi corrections; it undercovers BLE July 3 and has poor weak-event recall and precision, including zero WiFi July 5 detection. Do not label this an operational connectivity guarantee or recommend it as a deployed trigger. The threshold is descriptive. Actual packets were received, so no transmission denominator, packet delivery rate, outage duration, latency or throughput can be inferred. No current/voltage/battery measurements; no measured joules or synchronized energy-radio optimization. No native navigation planner execution. Historical Dingo motion-derived proxies remain separate, not electrical measurements.

[Aggregate evidence with all trajectory groups](../../evidence/c06_chronological_rssi_2026-12-11.json).
```bash
node contributions/06_energy_connectivity/experiments/eval_chronological_rssi.mjs /path/to/source-root evidence/c06_four_day_mir100_rssi_2026-12-10.json /tmp/c06.json
```
JS calculation was executed in the connector runtime; standalone Node CLI and full CI remain unexecuted. Next gate: synchronized logged voltage/current, radio TX/RX denominators, actual trajectory and task outcome on a physical robot; independent site/day validation, native C06 objective and paired resource feasibility. No physical trials performed.
