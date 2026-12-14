# C04–C05 returnability policy gate (research prototype)

## Contract

C04's raw return-cost grid distinguishes unreachable cells using the configured finite sentinel. Its normalized score does not: a farthest reachable cell can have a near-zero score. The adapter consumes the **raw cost**, matching sentinel, and C05 risk proxy, with two receipt timestamps from the same monotonic clock. For fresh inputs, reachable cost preserves the risk proxy; unreachable cost supplies 1.0 to the existing C05 controller, triggering its critical state. Invalid or stale inputs supply None, triggering the controller's invalid-risk state. Receipt freshness requires 0 <= age < max_age. None and 1.0 are policy signals, not collision probabilities. No new calibrated threshold is claimed.

The helper supervise calls the actual controller update interface. It does not publish velocity, cancel navigation, modify costmaps or certify returnability. The caller must compute C04 costs for the correct synchronized map, robot cell, and base; receipt time is not sensor acquisition time. The gate is stateless and must be called periodically (including missing-input cases) by a future runtime integration. Static graph reachability does not imply physical return under dynamic obstacles.

## Executed evidence

Python 3.13.5, pytest 9.0.2: 21 passed in 0.06 s, focused synthetic gate tests. Exact Git blob SHA-1 matches the locally executed source (563b80988e09b44430a04472b04d7b8a2396b88a) and tests (13749628616c682ee382ec6b1c01461bdb336996). The controller-call unit test uses a recording stub. The additional test_c04_c05_integration.py uses the real C04 graph and real C05 state machine on a synthetic closure and recovery; it is wired into the existing C05 CI workflow, but was not executed locally. Full ROS/Gazebo and exact-head CI are not validated.

## Next experimental gate

Freeze map, base, current cell, timestamp policy, and risk calibration. Replay synchronized observations and independently label closure events; preserve missing and stale samples, compare C05-only against C04+C05, and report paired state transitions, false stops, recovery delay, and reachability labels. No hardware commands should be enabled without independently commissioned actuation constraints and supervision.
