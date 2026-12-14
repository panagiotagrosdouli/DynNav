# C07 — actual recorded-LiDAR frontier ranking and independent ROS 2 node

The actual canonical C07 NBV scorer is invoked on candidate frontiers extracted from the reconstructed partial occupancy grid. The new standalone package is dynnav_c07_next_best_view with node /dynnav/c07/next_best_view, input /map and prepared /dynnav/c07/robot_pose (same frame and clock), output /dynnav/c07/view_goal. This output is a diagnostic proposal, not a navigation action or velocity command. Static BFS over exactly free cells establishes graph reachability from current and base; unknown/intermediate values are not traversable. Gain is adjacent unknown cell count, risk is local blocked-neighbor fraction (not path-wide risk or collision probability), and returnability is 1/(1+return distance). Connectivity is unavailable and constant zero. The first 64 nearest frontiers form a common candidate pool; the 2 m return budget is an engineering choice, not validated. Both the original unconstrained safe-score preference and final budget-constrained preference are explicitly labelled.

## Actual data and execution

Two pinned processed mirror LiDAR files (910 Intel, 406 MIT CSAIL scans) were retrieved and reconstructed through the connector. Snapshot extraction used 60 evenly sampled rays per scan, 0.25 m grid, 8 m cap, occupied wins within scan, last observation wins over time. At 50%, 75% and final index of each source, retain a 41x41 window around the recorded current position, including that scan. The base is deliberately the current cell (local retreat to starting viewpoint, not return to original mission base). The connector-derived cell codes were transferred to Python, checked against their FNV-1a fingerprints, and ranked using exact Git blobs of the canonical scorer and new frontier core. Eight fixture tests passed (0.09 s). Source Git blob IDs and byte lengths matched; independent original-source SHA-256 and full raw Python reconstruction were not executed here. The native script now checks those identities and window fingerprints.

| Site / scan index | Candidate pool | Classical return distance | Constrained outcome |
|---|---:|---:|---|
| Intel 455 | 0 | — | HOLD, no frontier |
| Intel 682 | 37 | 6.25 m | HOLD |
| Intel 909 | 64 | 3.25 m | HOLD |
| MIT 203 | 64 | 2.75 m | proposal, 2 m |
| MIT 304 | 64 | 3.25 m | HOLD |
| MIT 405 | 64 | 5.25 m | HOLD |

The sole proposal reduced adjacent unknown-cell count from 2 to 1 and increased local blocked fraction from 0 to 0.125. Four other candidate-containing windows abstained under the return budget. The remaining window had no unknown cells. These are exploratory decision outputs on exposed recorded scenes; not a benefit in observed information gain, trajectory success, actual risk, collision avoidance, or real robot motion. Pose estimates and mirror source license/geometry require further audit. No raw scans or map windows redistributed. The complete aggregate results and exact blob identifiers are in contributions/07_next_best_view/results/c07_recorded_frontier_2026-12-14.json.

## Prospective native replay

Build and source the standalone package on Jazzy. Run the node in an isolated domain, with the supplied local-window origin and base at (0,0). The recorded replay publishes re-stamped local grid windows, not original scan timing, and asserts exact diagnostic parity against offline ranking. The workflow retains logs and replay outputs; it was not run locally. A physical robot must supply map-frame pose and a surveyed base, independent clearance/control and an operator emergency stop. No connected hardware is available and prior Gazebo jobs failed without steps. Do not equate this middleware test with native Gazebo exploration. No final claims of completion.

```bash
source /opt/ros/jazzy/setup.bash
colcon build --base-paths ros2_ws/src/dynnav_c07_next_best_view --packages-select dynnav_c07_next_best_view
source install/setup.bash
export ROS_DOMAIN_ID=165
ros2 launch dynnav_c07_next_best_view next_best_view.launch.py base_x:=0.0 base_y:=0.0
```

In a separate sourced terminal, set the same ROS domain and add the installed package's lib directory to PYTHONPATH, then run contributions/07_next_best_view/experiments/ros2_recorded_frontier.py with --download --data-dir /tmp/c07_recordings --out /tmp/c07_report.json --ros. Use authorized source access only. Next steps: independently reconstruct maps, evaluate more held-out sites and actual alternative-view outcomes; evaluate budgets without tuning on test sites; run native Gazebo and supervised physical trials.
