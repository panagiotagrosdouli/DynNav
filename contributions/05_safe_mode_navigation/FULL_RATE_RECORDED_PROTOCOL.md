# C05 — Full-rate recorded LiDAR diagnostic

[Ελληνικά](FULL_RATE_RECORDED_PROTOCOL_GR.md)

The earlier original Dingo replay (run [48420876479](https://github.com/panagiotagrosdouli/DynNav/actions/runs/48420876479)) passed 20 tests and evaluated 480 sampled LaserScan messages: 454 emergency-stop, 9 safe-mode and 17 normal decisions. These were diagnostic state outputs, not physical stops.

This follow-up uses all 2,400 original front scans, verified by the pinned Dingo adapter. Compare original all-beam lower decile, the minimum across all valid beams, and minimum range within ±15 degrees of the recorded scanner axis; apply the same controller and two-second recorded arrival watchdog. Preserve every observation, missing beam data and prior odometry motion context. No source-data generation and no invented fault events. No calibration of a collision probability, scanner-to-footprint geometry, live timing or actual braking is established. The sector rule is exploratory, not a deployed replacement for the existing controller. The new execution is pending.


The consolidated PR also fixes absent or nonconvertible risk inputs before the controller's stop decision. Preserve the [verified historical archive](../../evidence/c05_recorded_lidar_verified_2026-12-10.json). Both minimum variants remain diagnostic; no change to deployed proximity policy. Record diagnostic statuses, prior pose index and both pairing gaps. The local isolated controller regression passed 14 tests on exact Git blobs `7b359c6521a7306085acb6f72587e88ab6b7c864` and `335dfd14b35c42e6996f6f190f505d4e8e77d848`; this is software-only evidence, not execution of the full-rate dataset.
