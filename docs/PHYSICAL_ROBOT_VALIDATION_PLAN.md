# DynNav Physical Robot Validation Plan

**Status:** PLAN ONLY — no physical robot tests have been executed.  
**Target platform:** TurtleBot3 Waffle Pi (primary) and custom DynNav fleet (C01–C26, future work)

---

## Overview

This document describes the protocol for validating DynNav on physical hardware.
It is a *plan*, not a results report. No physical robot data exists yet.

---

## Hardware Requirements

| Item | Specification |
|------|---------------|
| Robot | TurtleBot3 Waffle Pi (or compatible) |
| Onboard computer | Raspberry Pi 4B (4 GB RAM min.) or Jetson Nano |
| Remote workstation | Ubuntu 24.04, ROS 2 Jazzy, 16 GB RAM |
| LiDAR | LDS-01 or LDS-02 (TurtleBot3 default) |
| Environment | Flat corridor, min. 4 m × 2 m, two traversable paths |
| Battery | Fully charged (≥ 90%) before each run |

---

## Software Prerequisites

1. Flash TurtleBot3 Waffle Pi SD card with ROS 2 Jazzy image.
2. Install `dynnav_turtlebot3` package on robot and workstation.
3. Source `ros2_ws/install/setup.bash` on both machines.
4. Configure `ROS_DOMAIN_ID` to the same value on all nodes.
5. Set `TURTLEBOT3_MODEL=waffle` on both machines.

---

## Validation Scenarios

### Scenario 1 — Baseline Navigation (No Hazards)

**Goal:** Confirm Nav2 stack + DynNav planner bridge operates on hardware.

| Step | Procedure | Pass Criterion |
|------|-----------|----------------|
| 1 | Launch `dynnav_bringup dynnav_bringup.launch.py` on workstation | All Nav2 nodes active |
| 2 | Bring up TurtleBot3 bringup on robot | `/scan`, `/odom` topics active |
| 3 | Build a map with SLAM Toolbox | No crash within 5 min |
| 4 | Save map | `map.yaml` + `map.pgm` written |
| 5 | Send 5 navigation goals (no hazards) | 5/5 goals reached within timeout |

### Scenario 2 — History-Triggered Topology Cut

**Goal:** Validate returnability score drops after hazard activation.

| Step | Procedure | Pass Criterion |
|------|-----------|----------------|
| 1 | Robot navigates through corridor A | `/dynnav/returnability` score ≥ 0.8 |
| 2 | Hazard A manually triggered (block corridor A) | `/dynnav/returnability` score drops ≤ 0.5 |
| 3 | Robot plans return path avoiding corridor A | Alternative path chosen |
| 4 | Robot reaches start | Goal reached without collision |

### Scenario 3 — Multi-Event Correlated Hazards

**Goal:** Validate `commitment_aware_astar` under correlated history.

| Step | Procedure | Pass Criterion |
|------|-----------|----------------|
| 1 | Robot visits hazard zone A then B | Both events recorded in history H |
| 2 | Robot sent to goal beyond both hazards | Planner selects safe path |
| 3 | Return path computed | Returnability cost function used |
| 4 | Robot returns safely | No collision, goal reached |

---

## Data Collection

For each scenario record:

- Rosbag: topics `/cmd_vel`, `/odom`, `/tf`, `/plan`, `/dynnav/returnability`
- Run duration (seconds)
- Goal success/failure
- Returnability scores at waypoints
- Any Nav2 recovery behaviours triggered

Store in `results/physical_robot/` with scenario name and timestamp.

---

## Safety Protocol

1. Never send the robot within 30 cm of a wall without a safety observer.
2. Keep emergency stop (joystick override) active throughout.
3. Run at reduced speed (`max_vel_x: 0.15 m/s`) for initial trials.
4. Abort and restart if any Nav2 recovery behaviour loops > 3 times.

---

## Success Definition

The physical robot validation is **complete** when:

- [ ] All three scenarios above pass on at least 3 independent runs each.
- [ ] Mean goal success rate ≥ 95%.
- [ ] No safety incidents (collisions, falls).
- [ ] Returnability score correctly predicts safe vs. unsafe paths in scenario 2.

---

## Timeline (Estimate)

| Milestone | Effort |
|-----------|--------|
| Hardware setup | 1 day |
| Scenario 1 | 1 day |
| Scenario 2 | 2 days |
| Scenario 3 | 2 days |
| Analysis + report | 1 day |
| **Total** | **~7 days** |

---

## Notes

- This plan was written for TurtleBot3. Extending to DynNav fleet robots (C01–C26)
  requires platform-specific bringup packages not yet created.
- All simulation validation infrastructure (Gazebo, Nav2 CI) is in place;
  physical validation is the next step once hardware is available.
