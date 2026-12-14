# Executed dynamic returnability differential-drive simulation

## Evidence scope

This is an actual executed deterministic continuous-motion numerical simulation with a 2-D kinematic differential-drive model, not a native ROS 2/Gazebo physics run or hardware test. The complete C01 grid candidate generator, C02-packet/C03 gate, C04 return graph and C05 ingress/paired controller are called directly on every planning update. C02 uncertainty is a supplied synthetic 0.1 m radius, free/blocked occupancy and pose are perfect oracle feedback, and normalized risk scores are synthetic (0.1 free, 1 blocked). No trained network inference, LiDAR, SLAM, sensor noise, contact physics, wheel slip, calibrated collision probability or Nav2 action execution is claimed.

The code executes 6 scenarios of 35 s each at 0.05 s integration, planning every 0.5 s, with a circular footprint radius 0.18 m, wheelbase 0.30 m and bounded wheel acceleration 1.5 m/s^2. The wheel response drives the continuous pose; the minimum distance between each swept center segment and obstacle geometry, minus robot radius, detects modeled contact. On contact the trial terminates. The goal threshold is 0.08 m. The 41 x 13 grid has resolution 0.25 m. A gate closes behind the robot at 10 s and either stays closed or opens at 17 s. The open gate is a control. The ablation uses the identical planner, controller and dynamics but replaces valid C04 return cost with 0 before C05 ingress. The measured original return cost is preserved in the trace. It deliberately disables the returnability signal; it is not a proposed safe operating policy.

## Actual execution results

| Scenario | Returnability | Goal reached (s) | Distance during closure (m) | Minimum swept clearance (m) | Contact steps |
|---|---|---:|---:|---:|---:|
| Open control | enabled | 17.85 | 0 | 0.445 | 0 |
| Open control | disabled | 17.85 | 0 | 0.445 | 0 |
| Permanent closure | enabled | not reached | 0.01875 | 0.445 | 0 |
| Permanent closure | disabled | 17.85 | 3.81005 | 0.445 | 0 |
| Reopens at 17 s | enabled | 26.35 | 0.01875 | 0.445 | 0 |
| Reopens at 17 s | disabled | 17.85 | 3.49250 | 0.445 | 0 |

All six executed runs completed 700 integration steps each: 4,200 rows and 420 planning updates, 210 simulated seconds. The permanent closure produces a C04 unreachable sentinel and an emergency policy state at 10 s; a small residual movement occurs during deceleration. With the gate reopening, SAFE_MODE is reached at 18 s, NORMAL at 19.5 s. The permanent closure intentionally sacrifices mission completion; stopping cannot restore a route already lost. These trials demonstrate response to a modeled loss of graph returnability, not collision reduction (zero contacts in both variants), prediction of future closure, physical return success, or statistical superiority. The event is deliberately aligned with a planning tick; latency under asynchronous detection is not estimated.

## Reproduction and retained data

Run from the repository root with Python 3.13.5, NumPy 2.3.5 and Shapely 2.1.2:
```bash
python -m contributions.05_safe_mode_navigation.experiments.simulate_dynamic_return_drive --out /tmp/drive.json
sha256sum /tmp/drive.json
```
The two actual local full executions produced byte-identical JSON (SHA-256 6acdffee25db0104e0e6e56479c1148b325f4d46a9904a45b1d08af588a31bad). The summary is retained in [dynamic_return_drive_numeric_2026-12-14.json](../results/dynamic_return_drive_numeric_2026-12-14.json); the reproduction command generates the full 4,200-row trace. The simulator source hash in Git matches the locally executed code (8ac804e7701a1fe94f9594577d899b412770c9ff). All 11 dependency copies matched Git blob identities from PR #398 and merged PRs:
- ergo_optimal.py: 78d543ce20103e3ef0c0d9f069b2549082b9417a
- grid_candidate_source.py: 4a02c5a1a5c62267b59dbdfc332cb3330fe8df16
- c02_route_gate.py: fe7d50ea64145a6cb0dcf8ce03d97ff036923f66
- risk_tradeoff_analyzer.py: 369fc9c7cbaac2cf6c19e2bc13bbdf7580097974
- returnability_map.py: c74288c398cc97196aae4310604560cd54aef6fb
- grid_contract.py: fe233335133dea97ea47187f5ffd06ec1b5c39d3
- mission_pair_producer.py: 0bd8a477b0f89abab6dbd9fd8a90f510e2df5442
- pair_ingress.py: b92e540b948a5cad47fbc0d95c0caccd17c76e3c
- paired_supervisor.py: bb43763cb41c9d378fe55dd907c2237fea0059db
- returnability_gate.py: 563b80988e09b44430a04472b04d7b8a2396b88a
- safe_mode_controller.py: 7b359c6521a7306085acb6f72587e88ab6b7c864

## Native Gazebo blocker

Retried the actual previous [unified Gazebo live SLAM commissioning run 49245198695](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49245198695), at its original PR #386 head d7d3ae5571ff1bfbb01d5a3efb374c6f397115ba, not at PR #398. Both baseline/dynnav jobs failed without recorded steps or artifacts (jobs 151525478580 and 151525478837); log retrieval returned BlobNotFound. Local Debian environment has no ROS 2, Gazebo, Docker or colcon and package hosts could not resolve. There is no verified new Gazebo run. Native sensor-driven simulation, uncertainty calibration and integration to real Nav2 actions remain open. The numerical example does not substitute for these gates.
