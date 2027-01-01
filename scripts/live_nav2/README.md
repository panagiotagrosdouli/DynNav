# Live contribution-specific ROS 2 / Nav2 experiments

**Evidence update (2026-12-16):** This guide describes a pilot architecture and protocol; later scoped outcomes are indexed in [live video evidence](../../docs/LIVE_NAV2_VIDEO_EVIDENCE.md). The latest inspected C01 repeat failed (status 6, error 105) and PR #510's controller adaptation remains a candidate pending exact-revision validation. The December 16 C03 repeat passed on a straight route with identical native/controller points; turning-route benefit remains unverified. See the [C03 receipt](../../evidence/c03_verified_live_repeat_2026-12-16.json). See [failed C01 repeat audit](../../docs/audits/C01_CONTROLLER_REPEAT_2026-12-16.md). No physical validation is implied.

This is a new, unverified pilot of C01, C03, C04 and C07 on the shared TurtleBot3 platform in ROS 2 Jazzy, Gazebo Harmonic, live SLAM Toolbox and RViz2. Unlike the fleet commissioning clips, each capture runs the corresponding original algorithm on an actual live occupancy grid. The path is sent to Nav2's FollowPath controller, not replaced with the baseline global planner's path. The baseline Nav2 bringup provides the controller and lifecycle infrastructure. No other contribution is claimed integrated with Nav2 by this work.

| Track | Live algorithm and limitations |
|---|---|
| C01 | LILocBench-trained ERGO MLP ties; exact Dijkstra parity on the conservative observed-free grid |
| C03 | Belief-space A*; declared additive covariance, not measured risk calibration |
| C04 | Returnability map and soft I/R A*; separate outward and return legs; static observed map with zero additional irreversibility risk |
| C07 | Safe NBV scoring from unknown-cell neighborhood count; not validated information gain |

The GUI capture uses actual X11 Gazebo and RViz windows, with live map, scan, TF and the exact submitted path. It retains MP4, GIF, ROS bag, map, configuration, per-leg action result and hashes. Strict checks require Nav2 action success, final map error at most 0.15 m and wheel-odometry displacement at least 0.30 m for each leg. These are localization-based checks, not independent Gazebo world-pose ground truth or safety certification. A failed gate stays failed. Unknown and occupied space are blocked conservatively. No synthetic imagery or manual commands replace the tested planner.

[Workflow](../../.github/workflows/live-nav2-contributions.yml) · [Previous baseline live video and failed strict gate](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49323193286/artifacts/16772723540) · [Previous lifecycle failures](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49322112535).

The other 22 registered tracks require their own application-specific integration and actual tests; copying these four videos or a baseline recording to them is not valid.

## Controller configuration readback

The archived C01 run aborted with error 105 (Failed to make progress); the retained configuration used a 0.5 m progress radius and 10 s allowance. The current short-path simulation protocol uses 0.10 m and 20 s respectively, with 0.10 m xy and 0.25 rad yaw goal tolerances. Before sending FollowPath, the mission now queries the actual active controller_server parameters and rejects mismatches. It retains the values in mission.json. The existing independent final-position, displacement and successful-action requirements are unchanged. This is simulation commissioning, not a physical robot controller configuration or evidence of success.

## Report consistency and C04 pose handoff

The report verifier recomputes the SHA-256 of each planning attempt's map geometry
(frame, grid shape, resolution, origin position and quaternion, and yaw) using
the producer's canonical JSON representation. It checks consistency with the
digest in the leg and planning attempt, not the occupancy payload or external
artifact authenticity. A matching digest does not establish physical accuracy.

C04's existing 1e-6 m inter-leg map-pose gate is a conservative equality check
on two recorded coordinates, not a calibrated localization tolerance. The
outbound final pose and return planning start are separate TF queries; an
intervening SLAM update can produce a difference without robot motion, and
equal coordinates do not prove uninterrupted motion. The existing rejection
rule is retained pending a timestamped TF/odometry handoff protocol. Rejections
now include the measured map-pose delta; neither a pass nor a failure of this
check establishes physical continuity. No action-result or displacement gate
is relaxed.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
