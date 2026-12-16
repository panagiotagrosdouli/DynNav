# Live ROS 2 / Nav2 video evidence — 14 December 2026

**Update (2026-12-16):** [C01 repeat](audits/C01_CONTROLLER_REPEAT_2026-12-16.md) records a failed shared-platform mission (status 6, error 105; final error 0.115835 m; displacement 0.617872 m). The candidate controller adaptation in PR #510 requires a new exact-revision validation; the December 16 C03 repeat passed (status 4/error 0; final map error 0.088516 m; odometry displacement 0.460115 m). Native and controller paths were identical on the straight 0.550000 m route, so turning-route benefit remains unverified. [Original job](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49753457201/job/153270307487) · [Receipt](../evidence/c03_verified_live_repeat_2026-12-16.json). Earlier C03/C04 outcomes remain scoped to their original runs. [Initial evidence review](audits/AGENT_04_INITIAL_AUDIT_2026-12-16.md).

This snapshot distinguishes actual desktop recordings from the separate observer-camera commissioning videos. The shared platform is TurtleBot3, not the dedicated SDF for each contribution.

## C03 — executed, strict gate failed

[Run 49329282324, artifact 16776837270](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49329282324/artifacts/16776837270). Original source revision `1fb9515956b53f15bf1ecc9cdc0b138f1c6ff687`. Archive SHA-256 `1288dc651157069d0e4c67313341b84b8f411217c425191d20ef0aaf45ab5117`. The archive contains the actual `mission.mp4`, `preview.gif`, `mission.json`, ROS bag, live occupancy map, RViz and launch logs, video metadata and checksums.

- Original belief-space planner: cost 12.6, 30 expansions; declared final uncertainty 0.22, not a measured calibration.
- All readiness checks passed. Actual odometry displacement 0.551864 m and final map error 0.113221 m.
- Nav2 FollowPath returned status 6 and error 105. The strict gate failed. No physical trial or successful navigation is claimed.

## C01 — executed, strict gate failed

[Actual C01 Gazebo/RViz2 recording and ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49329282324/artifacts/16786100679): exact Dijkstra cost 10, 11 expansions, 0.543135 m odometry displacement, 0.118683 m final map error. Nav2 FollowPath aborted (status 6, error 105; controller log: Failed to make progress). Strict gate FAILED. This is the earlier Python Atlas checkpoint/FollowPath integration, not the new C++ GlobalPlanner closed-loop gate.

Original source `1fb9515956b53f15bf1ecc9cdc0b138f1c6ff687`. Downloaded archive SHA-256 verified against GitHub: `a62793100ef4261d837f4eb9165e7be0b596decdbf93340c55ebc1d59eeb1b53`. ROS bag: 11,611 messages, 24.884908217 s, including one native research path and 335 velocity messages. All readiness checks passed. Retained controller config: movement radius 0.5 m, allowance 10 s; xy goal tolerance 0.10 m. Current source already proposes a short-path progress checker (0.10 m / 20 s), not tested by this old revision. The independent final pose, displacement and action-success gate must remain intact.

## Verified repeat — C03 and C04 (2026-12-14)

Source revision `662702654a4de32bf31938409b4bccf3a6c9eb49`. Both archives were downloaded and their SHA-256 digests and internal mission MP4/JSON/GIF checksums independently verified. Active controller parameters read back: progress radius 0.10 m, allowance 20 s, goal tolerances 0.10 m and 0.25 rad. Both trials use shared TurtleBot3 and actual Nav2 FollowPath, not physical hardware.

**New verified PASS (2026-12-14):** [actual Gazebo/RViz2 recording, bag and mission JSON](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49343704651/artifacts/16786556195). Belief-space A*: cost 14.08, 35 expansions, displacement 0.446425 m, terminal map error 0.099279 m; FollowPath status 4, error 0. All strict checks passed. Covariance is a declared additive model, not measured calibration. Shared simulated TurtleBot3, no physical trials. Earlier failure retained below.

C03 archive SHA-256 `e5bc63ef503a20f27907b2f0c6af37580f7d6bbd956546acd79bd6ed631a34ac`; bag 3,836 messages over 10.963495034 s.

**New verified PASS (2026-12-14):** [actual Gazebo/RViz2 recording, bag and mission JSON](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49343704651/artifacts/16787232764). Both outbound and return legs passed: displacement 0.449423 / 0.468676 m; terminal map error 0.089691 / 0.019024 m; 38 / 11 expansions; status 4 and error 0 for each. The model declares zero additional irreversibility risk on the observed static map; this does not establish safety under topology changes. Shared simulated TurtleBot3, no physical trials. [Earlier failed run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49329282324).

C04 archive SHA-256 `647c6fce8bc9c3c950df3c35ffe132c3086118ee536fa3358bd642e1b8f1bf94`; bag 7,110 messages over 16.332801004 s. Both legs passed the original displacement >= 0.30 m and final map error <= 0.15 m thresholds, with successful action status. This is bounded commissioning, not a comparative study.

## Other live pilots

Earlier C04 and C07 failures are tracked in [the same workflow run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49329282324). Do not claim completion until the corresponding artifact and gate have been reviewed.

## Shared baseline

[Actual baseline desktop recording](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49323193286/artifacts/16772723540): live readiness passed, Nav2 goal action succeeded, but actual odometry displacement 0.264 m was below the 0.30 m gate. This is not a contribution-specific planner recording.

## Archive convention

For each new live mission, the evidence record must retain source revision, actual desktop video, ROS bag, map, algorithm identity, action status and explicit limitations. The [live workflow](../.github/workflows/live-nav2-contributions.yml) is the authoritative execution method.
