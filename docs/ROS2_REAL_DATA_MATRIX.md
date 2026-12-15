# ROS 2 real-data integration matrix

The [dataset ledger](audits/REAL_DATA_REPLAY_2026-12-15.md) is not a middleware
coverage ledger. A real recording, native ROS2 topic transport, installed SLAM,
Gazebo closed loop and physical control are five separate evidence dimensions.

| Contribution | Actual recorded-data ROS2 scope | Remaining boundary |
|---|---|---|
| C00 | Recorded mapping offline and native simulation separate | Real action-triggered closure and integrated real-input planner |
| C01 | ROS1 original bag converted and played in Jazzy; actual GetPlan on published office map separately | Native learned planner on newly generated actual SLAM map |
| C02 | New held-out real-session DDS worker, pending | Covariance/extrinsics/clock calibration; prior DDS archive was generated gridworld |
| C03 | Native ROS2 GetPlan and simulated feedback; recorded risk offline | Same graph actual recorded SLAM input |
| C04 | Native ROS2 GetPlan; recorded temporal graph offline | Same graph real SLAM input and actual physical return |
| C05 | Original recorded LaserScan through DDS diagnostics | Independent physical braking |
| C06 | Actual RSSI replay in native ROS2 telemetry | Joint synchronized measured energy and radio |
| C07 | Actual recorded-map windows through native ROS2 frontier decisions | Executed exploration |
| C08 | Actual recorded flow inference offline | Real-input diagnostic DDS and defensive recovery |
| C09 | Actual five-robot pose streams through native ROS2 | Distributed control |
| C10 | Actual pedestrian trajectories offline | Real-input human-context ROS2 and supervised physical interaction |
| C11 | Actual photos/annotations offline | Real RGB camera and metric visual goals |
| C12 | Real-map denoising with synthetic corruption offline | Dynamic occupancy observations through native ROS2 |
| C13 | Recorded action/pose dynamics offline | Actual ROS2 longer-horizon prediction |
| C14 | Real kinematics, hypothetical causal model | Real intervention labels |
| C15 | Native event stream offline | Event ROS2 data and actual control |
| C16 | Recorded sessions offline FedAvg | Distributed middleware and network validation |
| C17 | Real-map topology offline | ROS2 map and semantic labels |
| C18 | Recorded pose diagnostic and isolated fixture ROS2 CBF separate | Measured dynamics bounds and physical safety |
| C19 | R2R actual language offline | Grounded ROS2 instructions and metric goals |
| C20 | Real recorded command-motion proxy offline | Real-input ROS2 diagnosis and independent reviewed failure labels |
| C21 | Offline imitation and separate simulator policy | Actual offline RL rewards and deployed policy |
| C22 | Offline curriculum and separate simulator | Independent difficulty labels and policy comparison |
| C23 | Actual TUM RGB-D offline | Native ROS2 RGB-D/3DGS pipeline |
| C24 | Actual TUM RGB-D offline | Native ROS2 NeRF SLAM and held-out scenes |
| C25 | Actual labeled flows offline | Real-input ROS2 diagnostics and mitigation |
| C26 | Recorded multi-robot poses offline | Native fault-labeled consensus evaluation |
| C27 | Actual recorded revisits offline | Causal/physical return evidence; theory has no separate robot |

The new C02 experiment uses original pinned LILocBench fit/calibration and
test sessions. A separate ROS2 process loads only fit/calibration data,
accepts three past-motion features and returns all 12 radii per query.
The evaluator retains held-out error labels locally and compares DDS
responses against the existing offline reference. No held-out residual is
published. Actual physical trials remain zero; a pass would establish
transport/prediction parity, not a calibration improvement. Existing real
ROS2 recorded-data workflows C01/C05/C06/C07/C09 are explicitly requested
again by this PR. No new runtime results asserted before execution.
The new common SLAM Toolbox experiment is tracked separately in #446.
