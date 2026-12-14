# Live contribution-specific ROS 2 / Nav2 experiments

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
