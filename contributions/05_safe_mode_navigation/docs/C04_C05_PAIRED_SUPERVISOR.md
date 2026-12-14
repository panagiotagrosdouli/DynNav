# C04–C05 paired observation supervisor — executed software evidence

The existing stateless adapter accepts any fresh raw return cost and risk. Calling it repeatedly on the same pair can satisfy sample-count recovery without independent observations. This is a software counterexample, not an observed robot incident.

## Policy and assumptions

The optional paired supervisor starts in the C05 emergency diagnostic state. Both local receipt timestamps must strictly increase to consume a new pair. Exact unchanged duplicates are read-only; partial/regressed pairs, conflicting duplicates, invalid/stale timestamps, and a regressed/nonfinite clock cause a stop diagnostic. A late new pair first resets recovery if the preceding pair expired. Poll during silence is mandatory. A duplicate cannot advance either activation or recovery. Strict pairing may increase false stops with asynchronous input; do not connect unassembled callbacks directly. The caller must ensure actual source identity, synchronization, map/cell/frame correspondence and correct sentinel. Receipt time does not establish source freshness or independence. Fault polls may increment the controller step counter but cannot advance recovery. Diagnostic speed is not an actuator output. This is not a certified safety mechanism.

## Executed deterministic comparison

Using exact C04 returnability and C05 controller sources, a 1x5 synthetic graph is disconnected by closing cell (0,2), then reopened. The return cost is 1e9 (sentinel) during closure and 4 after reopening. Both controllers start stopped. Risk proxy = 0.1, maximum age = 2 seconds, default C05 thresholds and recovery persistence. One new reopened pair at receipt time 2 is followed by 100 repeated reads at now=2.5, then five genuinely new pairs at times 3–7.

| Metric | Stateless | Paired |
|---|---:|---:|
| Duplicate reads not in emergency state | 99/100 | 0/100 |
| Duplicate reads consumed by paired supervisor | n/a | 0/100 |
| Final state after five fresh pairs | NORMAL | NORMAL |

This deliberately constructed trace demonstrates temporal semantics only, not a population rate, physical collision prevention, a calibrated threshold or a real sensor measurement.

Reproduce from repository root:
```bash
python -m contributions.05_safe_mode_navigation.experiments.compare_paired_supervisor
```

## Actual local verification

Python 3.13.5 / pytest 9.0.2: 35 passed in 0.11 s (21 prior gate regressions, 13 new temporal controls using actual controller, 1 prior pending C04/C05 synthetic integration test). Sources/tests copied into an isolated local directory; Git blob hashes checked against the connector:
- safe_mode_controller.py: 7b359c6521a7306085acb6f72587e88ab6b7c864
- returnability_gate.py: 563b80988e09b44430a04472b04d7b8a2396b88a
- test_returnability_gate.py: 13749628616c682ee382ec6b1c01461bdb336996
- returnability_map.py: c74288c398cc97196aae4310604560cd54aef6fb
- grid_contract.py: fe233335133dea97ea47187f5ffd06ec1b5c39d3
- test_c04_c05_integration.py: 160711ba9cfabd6cea9ccc8eb78f39cdabee5b68
- paired_supervisor.py: bb43763cb41c9d378fe55dd907c2237fea0059db
- test_paired_supervisor.py: 78a0c10210a591d4aef293be8105d04e2d8b52a6
- compare_paired_supervisor.py: 9b7503295d82908b32a90003e352df8bb7b6bdff

The comparison executed locally and CI is configured to retain all 107 rows if the job reaches that step. No full checkout, native ROS/Gazebo trial, real dataset replay or motor command was executed in this follow-up. Next gate: typed synchronized ROS 2 pair source and timer, then simulation-only diagnostics with independent map truth before any actuation.
