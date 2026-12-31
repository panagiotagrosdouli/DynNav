# C09 — recorded five-robot proximity forecast and independent ROS 2 node

## Actual experiment

Five MR.CLAM Dataset1 original-format groundtruth logs were retrieved through the connector from pinned mirror 1988kramer/UTIAS-practice@ed9ec8192b803c90aa0335b6c77850f17e5e8f4c. All five Git blob identities and lengths matched; 435,114 finite strictly chronological pose rows were parsed. The original official archive has not been independently byte-compared, and raw data are not redistributed. The same dataset session was used in earlier studies, so this is not blind validation.

Use common 0.5 s epochs, latest prior groundtruth record within 0.05 s for each robot, and no interpolation or future observations at prediction time. Use the same rule for targets 1 s later. Compare persistence with constant-velocity extrapolation from the two latest nominal epochs. This uses groundtruth positions rather than estimated onboard localization; sampling age is bounded but alignment is approximate. No model fitting. Evaluate every unordered robot pair separately on identical valid triples. The 1 m descriptive separation threshold is not a collision or safety threshold.

- 3,000 common epochs; all five available at 2,969 epochs.
- 29,569 scored pair-epochs (out of 29,970 possible), across ten robot pairs; 2,604 target separations below 1 m.
- Pooled MAE: persistence 0.041335 m, velocity 0.007650 m (81.49% relative reduction).
- Below-1-m false negatives: 100 versus 13. False positives: 97 versus 18.
- Minimum observed future center separation across scored pairs: 0.33246 m. No robot footprints, swept clearance or contact labels are inferred.

The full source calculation ran in connector JavaScript, and five selected actual pair-1/2 epochs were checked with the exact local Python forecast core. Eight fixture tests passed (0.06 s); Git blobs for local code and tests match the committed files. Full independent Python raw replay, native ROS communication, live localization, multi-robot coordination and hardware control remain unverified. Pair-epochs are temporally and cross-robot correlated: do not present them as independent trials or claim population inference. [Full per-pair results](../../contributions/09_multi_robot/results/c09_mrclam_proximity_forecast_2026-12-14.json).

## Independent ROS package

dynnav_c09_multi_robot, node /dynnav/c09/multi_robot, subscribes to /dynnav/c09/aligned_poses (PoseArray) and publishes /dynnav/c09/coordination (diagnostic JSON). The upstream assembler must use a common map frame and a fixed ordered robot ID list (robot indices 1..N). PoseArray does not establish synchronization or identity. Only strictly increasing, consecutive half-second epochs advance the forecast; invalid, expired or reordered frames produce HOLD diagnostics. A steady-clock timer expires data, and no velocity or actuator output is published. This is a passive prediction component, not yet a distributed coordination controller. Actual physical trials require independent localization, footprint-aware avoidance, operator supervision and separately commissioned motion controls.

The dedicated Jazzy workflow builds the package, downloads all five pinned files, checks raw Git blob and SHA-256, computes the full Python evaluation and sends five re-stamped complete two-epoch samples via actual ROS topics to compare diagnostic parity. Replay does not preserve original timing or replace a native multi-robot Gazebo scenario. None of these native steps ran locally; the environment still has no ROS 2/Gazebo or connected physical robot.

```bash
source /opt/ros/jazzy/setup.bash
colcon build --base-paths ros2_ws/src/dynnav_c09_multi_robot --packages-select dynnav_c09_multi_robot
source install/setup.bash
export ROS_DOMAIN_ID=166
ros2 launch dynnav_c09_multi_robot multi_robot.launch.py robot_count:=5
```

In a separate sourced shell in the same isolated domain, add the installed package lib directory to PYTHONPATH and execute contributions/09_multi_robot/experiments/ros2_recorded_proximity.py --download --data-dir /tmp/c09_recordings --out /tmp/c09_report.json --ros. Use authorized source access only. Next gates: cross-session data, onboard pose estimates and uncertainty, true Gazebo multi-robot network and controlled physical trials.
