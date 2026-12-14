# C02–C04 mission pair producer for C05

## Contract and algorithm

The new MissionSnapshot message carries an upstream-assembled uncertainty packet (C02), candidate metrics (C03), and a flat free-mask / irreversibility grid plus base/current cells (C04). Both sequence IDs and the risk/return source timestamps must strictly advance. All inputs share a configured session/context and map frame. The uncertainty timestamp may be reused within the configured freshness/skew limits. Source timestamps must use the producer's ROS clock (including consistent use_sim_time if applicable). These fields are claims by the upstream assembler, not authenticated sensor identities or an independent proof of synchronization.

MissionPairProducer calls the existing C02-to-C03 route gate and the existing C04 Dijkstra return-cost grid. It does not duplicate their algorithms. C03 uses the historical approximate upper-tail objective (not a new exact CVaR algorithm); the selected candidate's maximum normalized risk score is passed as a conservative C05 policy proxy, not a probability. C04 supplies current-cell raw return cost in unit graph steps with its configured finite unreachable sentinel, not a path-wide or dynamic return guarantee. The upstream source must provide correct row-major grids, cells, candidate clearance, risk samples, and calibrated uncertainty; this change does not train C02 or generate paths.

Engineering defaults (not calibrated safety limits): maximum source age 2 s (exclusive), maximum source skew 0.5 s, horizon 1 s, footprint radius 0.2 m, uncertainty radius cap 0.5 m, risk weight 1, alpha 0.95, C04 threshold 0.85, grid at most 250,000 cells. A HOLD yields risk_valid=false; an unreachable but successfully computed return has return_valid=true and cost equal to the sentinel. Invalid timestamps yield both validity flags false. Duplicates/partial sequences and wrong context/frame are dropped (the consumer's watchdog expires; immediate stop is not guaranteed by a dropped message). IDs on invalid new observations are consumed. Producer and consumer must restart together with a fresh unique session context; no persistent high-water marks or authenticated transport. A second age check before publishing rejects sources that expire during computation.

## Executed local evidence

15 focused pytest cases passed (0.13 s, Python 3.13.5, pytest 9.0.2, NumPy 2.3.5) on synthetic fixtures using the actual repository algorithms copied to a local isolated directory. Git blob identities of tested sources and tests were checked:
- mission_pair_producer.py: 0bd8a477b0f89abab6dbd9fd8a90f510e2df5442
- test_mission_pair_producer.py: 19a26d2144145e1ce8e67a7f1629ab32fb5ae226
- c02_route_gate.py (package import adjusted, algorithm unchanged): fe7d50ea64145a6cb0dcf8ce03d97ff036923f66
- risk_tradeoff_analyzer.py: 369fc9c7cbaac2cf6c19e2bc13bbdf7580097974
- grid_contract.py: fe233335133dea97ea47187f5ffd06ec1b5c39d3
- returnability_map.py: c74288c398cc97196aae4310604560cd54aef6fb
- pair_ingress.py: b92e540b948a5cad47fbc0d95c0caccd17c76e3c

Tests verify actual route ranking and return cost, closure sentinel, uncertainty HOLD, malformed grids, stale/future/skewed clocks, context/frame mismatch, duplicate/partial sequences and nonadvancing source times. These are software checks with generated inputs, not real observations. The new native ROS interface, adapter, and end-to-end typed roundtrip were not built or run locally.

## Prospective ROS Jazzy commissioning

From a sourced repository-root shell, build dynnav_research_interfaces, then run in an isolated domain with a fresh common session:
```bash
export ROS_DOMAIN_ID=162
python3 -m contributions.05_safe_mode_navigation.experiments.ros2_mission_pair_producer --ros-args -p context_id:=mission-smoke
```
In a separate sourced shell in the same domain:
```bash
python3 contributions/05_safe_mode_navigation/experiments/ros2_paired_diagnostics.py --context-id mission-smoke --max-age 5
```
In a third sourced shell in the same domain:
```bash
python3 contributions/05_safe_mode_navigation/experiments/ros2_mission_pair_roundtrip.py --out /tmp/mission_roundtrip.json
```
The existing typed-pair workflow now builds the new message types, runs local algorithm-output regression tests, then attempts a synthetic native producer-to-consumer middleware roundtrip with retained logs. No actuator command, physical safety guarantee, live sensor acquisition, C01 path generation or Gazebo outcome is implemented or claimed. Next gate: build and run exact-head native tests, then implement the upstream source from real synchronized observations.
