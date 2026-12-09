# C05 full-rate authentic LiDAR and odometry audit

Frozen follow-up protocol, 2026-12-10. Use original LILocBench Dingo dynamics_0
ROS bag (38,063,988 bytes; official hash enforced by the typed adapter).
The historical replay subsamples both LaserScan streams. The new study uses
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
