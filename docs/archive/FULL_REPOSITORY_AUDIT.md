# DynNav evidence audit · 14 December 2026

Baseline 30a66a805e42c06e22e338391c9bb58072a88b3a. The [branch inventory](../branch_inventory.json) compares recursive path sets at 360 remote branch tips against 3,039 tracked paths. Counts exclude content changes at unchanged paths. This is a shallow snapshot, with detailed review focused on the two pilots, fleet reports and failing contracts. Manuscripts, dependencies and branch histories still require individual review.

The [tracker](../research_tasks.json) covers the 26 registered directories. It lists 54 source files matching whole words dummy, synthetic, mock or placeholder in Python, JS modules and C++ source. A match prompts review and does not establish a false claim. Keep controlled fixtures. Report names are discovery hints. Entries may cross contribution boundaries. The additional 07_nbv_exploration directory needs reconciliation with 07_next_best_view before consolidation. C27 remains outside the experimental scope.

VERIFIED applies only to the local pilot stage indicated. PARTIALLY_IMPLEMENTED covers bounded implementations or prior branch records. BLOCKED means verification is outstanding in this pass, including tracks whose earlier results need independent replay. No physical deployment is certified.

Two regressions were reproduced. The website snapshot diverged from the canonical JSON and historical bilingual text had disappeared. The hazard quotient test also attempted to assign two probabilities to one closure cell. It now checks rejection and separately verifies three distinct valid events. Production validation was preserved.

## Open pull requests reviewed at title and summary level

- [#414](https://github.com/panagiotagrosdouli/DynNav/pull/414) Actual LiDAR closed-loop safety missions for Sentinel and Shield
- [#411](https://github.com/panagiotagrosdouli/DynNav/pull/411) Real Gazebo rendered scenes, sensor streams and rosbag2 pilot
- [#410](https://github.com/panagiotagrosdouli/DynNav/pull/410) Execute native C01 C03 C04 C07 planner missions on dedicated Gazebo robots
- [#409](https://github.com/panagiotagrosdouli/DynNav/pull/409) C01–C26: dedicated Gazebo robot fleet, bilingual visual READMEs and measured commissioning
- [#408](https://github.com/panagiotagrosdouli/DynNav/pull/408) C19/C26: real instruction and physical robot pose diagnostics
- [#407](https://github.com/panagiotagrosdouli/DynNav/pull/407) Fix C02 external holdout replay session argument
- [#406](https://github.com/panagiotagrosdouli/DynNav/pull/406) Fix C15 real event timestamp replay and run C21/C22 CPU learning
- [#405](https://github.com/panagiotagrosdouli/DynNav/pull/405) Execute existing C01–C18 native recorded-data and ROS validation workflows
- [#404](https://github.com/panagiotagrosdouli/DynNav/pull/404) Run real Gazebo Jazzy/Harmonic static and dynamic commissioning
- [#401](https://github.com/panagiotagrosdouli/DynNav/pull/401) C01–C26 independent ROS 2 real-data commissioning and C06 telemetry
- [#400](https://github.com/panagiotagrosdouli/DynNav/pull/400) C05: opt-in native ROS 2 Pareto emergency recovery
- [#398](https://github.com/panagiotagrosdouli/DynNav/pull/398) C01: grid-generated candidates for C02–C05 mission diagnostics
- [#338](https://github.com/panagiotagrosdouli/DynNav/pull/338) C01: Freiburg raw-pose pilot, native benchmark and prior-art audit
- [#333](https://github.com/panagiotagrosdouli/DynNav/pull/333) Recorded-data follow-ups C05–C07, C09, C15, C17–C20, C26–C27 and completion audit
- [#325](https://github.com/panagiotagrosdouli/DynNav/pull/325) C01–C02: ordered real-data neural training and uncertainty calibration
- [#305](https://github.com/panagiotagrosdouli/DynNav/pull/305) C17: exhaustive static map topology connectivity and persistence audit
- [#274](https://github.com/panagiotagrosdouli/DynNav/pull/274) Exploratory multi-event correlated Gazebo/Nav2 execution pilot
- [#262](https://github.com/panagiotagrosdouli/DynNav/pull/262) docs: reconcile latest C21/C22 and Dingo progress
- [#252](https://github.com/panagiotagrosdouli/DynNav/pull/252) research: canonical C01–C26 static inventory with explicit evidence boundaries
- [#248](https://github.com/panagiotagrosdouli/DynNav/pull/248) fix(web): reconcile canonical C01–C26 website catalog and remove temporary workflow
- [#242](https://github.com/panagiotagrosdouli/DynNav/pull/242) Add exact-oracle history-conditioned Streamlit lab with reproducible tests
- [#240](https://github.com/panagiotagrosdouli/DynNav/pull/240) Repair catalog CI, retain ROS setup diagnostics, and restore optional learning entry points
- [#233](https://github.com/panagiotagrosdouli/DynNav/pull/233) C14: paired SCM counterfactuals and genuine Dingo odometry proxy audit
- [#215](https://github.com/panagiotagrosdouli/DynNav/pull/215) C01: evaluate learned A* on official real LILocBench occupancy map
- [#214](https://github.com/panagiotagrosdouli/DynNav/pull/214) Validate DynNav against LILocBench recorded data
- [#213](https://github.com/panagiotagrosdouli/DynNav/pull/213) Audit contributions and preserve reproducible evidence
- [#208](https://github.com/panagiotagrosdouli/DynNav/pull/208) build(deps-dev): bump the npm_and_yarn group across 2 directories with 1 update
- [#199](https://github.com/panagiotagrosdouli/DynNav/pull/199) docs: make DynNav research repository easier to navigate
- [#195](https://github.com/panagiotagrosdouli/DynNav/pull/195) Research V4: belief-conditioned safe-return foundations
- [#180](https://github.com/panagiotagrosdouli/DynNav/pull/180) Fix ROS launch arguments in action-triggered Gazebo runner
- [#177](https://github.com/panagiotagrosdouli/DynNav/pull/177) Fix action-triggered Gazebo evidence runner
- [#176](https://github.com/panagiotagrosdouli/DynNav/pull/176) ci: preflight frozen Gazebo launch
- [#172](https://github.com/panagiotagrosdouli/DynNav/pull/172) docs: strengthen falsification scope and evidence boundaries
