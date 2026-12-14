# C05 remaining validation gates (2026-12-14)

The recorded proxy audit is not collision ground truth. On 6,487 pinned scans, the existing offline minimum/coverage proxy was critical on 1,793 scans; the ROS scan q10 formula, with assumed 0.05–8 m bounds and float32 ranges, was critical on 1,003. All 790 disagreements are minimum-only critical. This is measured formula divergence, not evidence that q10 causes 790 unsafe outcomes. Reproduce in Python using the audit script before interpreting middleware results.

## Ordered acceptance gates

1. Restore runner allocation: minimal probe must execute; retain job logs, exact commit and artifacts. No weakening CI.
2. Run native raw cross-site parity, proxy divergence audit and FR079 scalar DDS roundtrip; separately execute original Dingo LaserScan DDS workflow. Retain all failures and startup/stale-feed evidence. Resolve or explicitly version the proxy contract, using verified sensor geometry/bounds and independent hazard labels. Do not equate ACK-paced scalar replay with real-time LaserScan.
3. Gazebo Harmonic/Nav2 closed-loop: extend existing docs/GAZEBO_BENCHMARK_PROTOCOL.md rather than claim its planner tests validate C05. Freeze baseline, #397 and Pareto recovery parameters; identical scenarios, obstacle trajectories, sensor timing, velocity limits and seeds. Use paired independently reset trials. Include open route, narrow passage, crossing obstacle, sensor dropout and recovery interruption. Log simulation clock, scan, independent contact/clearance, odometry, commanded and observed velocity, stop duration, state transitions, goal success and deadline failures. Retain raw bag, configuration, simulator versions and checksums. The current C05 diagnostics-only node is not an actuator; an explicitly reviewed simulation-only command gate and independent stopping monitor are required before closed-loop execution. No hardware topic bridge.
4. Physical robot: separate supervised commissioning, verified emergency stop, restricted test area, documented braking envelope and hardware watchdog; no automatic deployment from CI. No hardware claim from simulations.
5. C06 may proceed in parallel through #401 and #291; measured electrical data and original wireless observations, with distinct recordings kept separate. Do not close C05 or merge #400 based on planned tests.

Proposed experimental design; no new Gazebo, ROS2 or physical run is claimed here.
