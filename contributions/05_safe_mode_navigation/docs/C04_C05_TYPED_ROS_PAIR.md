# C04–C05 typed ROS 2 pair ingress (research commissioning)

## Interface and contract

The new ament_cmake package dynnav_research_interfaces defines RiskReturnPair. The producer assembles C03 risk proxy and C04 raw return cost into one typed message with independent unsigned 64-bit sequence IDs, validity flags, sentinel and a fixed context identifier. The context must identify one session and map/base convention. The node only accepts the configured context. Sequence IDs must both strictly increase; exact duplicates poll rather than refresh the paired supervisor, partial/regressed sequences and conflicting duplicates invalidate the input. Invalid payloads on new IDs consume those IDs and produce fail-closed policy diagnostics. The receiver uses its own monotonic receipt clock and a steady-clock watchdog; it never equates publisher time with receiver time.

Atomic ROS transport does not establish synchronized acquisition. The producer remains responsible for source timestamps, actual distinct observations, map/frame/cell identity and matching C04 sentinel. Context identifiers are not authentication. Receiver restart does not persist high-water marks: isolate the ROS domain, use a unique new context and restart producer and consumer together. No source age guarantee, sequence wrap recovery, real sensor producer, or actuator publisher is implemented. Strict pairing is deliberately conservative; asynchronous sources may incur false stops. No hardware E-stop or collision-prevention claim.

## Executed local tests

17 focused tests passed on Python 3.13.5 / pytest 9.0.2 (0.15 s). The tested files were copied to an isolated local directory and verified against Git blob hashes:
- pair_ingress.py: b92e540b948a5cad47fbc0d95c0caccd17c76e3c
- test_pair_ingress.py: a8a2e9994b5870520d7cd3081bbcce699f7dc4af

The tests use a recording supervisor stub, not native ROS. They test sequence ordering, 100 duplicate packets, invalid context/clock, conflicting duplicates and no receipt refresh. The existing PairedSupervisor and SafeModeController are used by the new ROS node, but native node/build/roundtrip execution is not yet verified.

## Prospective ROS Jazzy commissioning

From the repository root in an isolated ROS domain:
```bash
source /opt/ros/jazzy/setup.bash
colcon build --base-paths ros2_ws/src/dynnav_research_interfaces --packages-select dynnav_research_interfaces
source install/setup.bash
export ROS_DOMAIN_ID=161
python3 contributions/05_safe_mode_navigation/experiments/ros2_paired_diagnostics.py --context-id typed-smoke --max-age 5
```
In another sourced shell in the same isolated domain:
```bash
python3 contributions/05_safe_mode_navigation/experiments/ros2_paired_roundtrip.py --out /tmp/roundtrip.json
```

The dedicated c04-c05-typed-pair workflow builds the interface, runs software regressions and executes a synthetic typed publisher/subscriber test covering startup, duplicate, critical unreachable, invalid context, partial pair and timeout. It retains diagnostics and logs. A future passing artifact would demonstrate middleware behavior only, not real sensor synchronization or control.

Next gate: implement a producer from synchronized C02/C03 route outputs and C04 map/pose/base outputs, then record and replay actual source observations. C01 learned planning is not connected by this change.
