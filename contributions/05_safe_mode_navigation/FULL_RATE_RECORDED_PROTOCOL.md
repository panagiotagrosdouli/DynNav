# C05 full-rate authentic LiDAR and odometry audit

Frozen follow-up protocol, 2026-12-10. Use original LILocBench Dingo dynamics_0
ROS bag (38,063,988 bytes; official hash enforced by the typed adapter).
The historical replay selects every tenth message across LaserScan connections; its retained evaluated topic list contains only the front scan. The new study uses
all 2,400 original front scans, with no manufactured samples or faults.
Compare the original lower-decile proximity proxy and a minimum valid beam
diagnostic at identical scan rate and controller configuration. Report every
decision, including invalid scans and disagreements. The minimum rule is an
exploratory comparator, not a replacement safety controller.

Associate only earlier available odometry with both numeric header and
bag-record gaps at most 100 ms. Derive a descriptive displacement rate from
two prior poses only when the header interval is positive and at most 200 ms.
Missing observations remain missing. Report actual observed range and rate,
not a simulated braking trajectory. The original robot was not controlled by
C05. No physical stop latency, calibrated collision risk, or safety superiority
can be concluded. A commissioned instrumented physical trial remains required.
The software fix makes absent or nonconvertible risk fail closed rather than
raising before a stop decision. Synthetic regression fixtures are software tests only.

## Historical verified evidence

The [actual prior workflow](https://github.com/panagiotagrosdouli/DynNav/actions/runs/48420876479) evaluated 480 original recorded front LaserScan messages: 17 NORMAL, 9 SAFE_MODE, 454 EMERGENCY_STOP, 0 invalid frames; 20 regression tests passed. These are replay decisions, not 454 observed physical stops. The [complete retained evidence](../../evidence/c05_recorded_lidar_verified_2026-12-10.json) preserves the original aggregate and log ZIP. The [full-rate follow-up](FULL_RATE_RECORDED_PROTOCOL.md) is proposed in PR #290; its execution is blocked before runner steps, so no new measurements are claimed.

## Ελληνική περίληψη

Η [προηγούμενη πραγματική εκτέλεση](https://github.com/panagiotagrosdouli/DynNav/actions/runs/48420876479) αξιολόγησε 480 αρχικές σαρώσεις LiDAR: 17 NORMAL, 9 SAFE_MODE, 454 EMERGENCY_STOP, 0 μη έγκυρες σαρώσεις· 20 tests επιτυχή. Πρόκειται για αποφάσεις offline επανεκτέλεσης, όχι 454 φυσικές ακινητοποιήσεις. [Πλήρη διατηρημένα αποτελέσματα](../../evidence/c05_recorded_lidar_verified_2026-12-10.json). Το [νέο πρωτόκολλο](FULL_RATE_RECORDED_PROTOCOL.md) του #290 χρησιμοποιεί όλες τις εμπρόσθιες σαρώσεις και προηγούμενο odometry. Η νέα εκτέλεση δεν ξεκίνησε λόγω υποδομής CI· δεν υπάρχουν νέα μετρημένα αποτελέσματα.
