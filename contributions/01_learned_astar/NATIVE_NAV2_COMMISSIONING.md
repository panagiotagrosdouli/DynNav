# C01 native Nav2 candidate: physical commissioning preparation

Status: merged implementation; native planning verified, hardware not validated.
[PR #424](https://github.com/panagiotagrosdouli/DynNav/pull/424) · [Native CI](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670615) · [Retained action JSON and logs](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670615/artifacts/16784791163).
Exact tested revision: `e95dcad151507ba895a094e84f5aee0394fd7b4e`. The actual Jazzy run passed 30 tests with no errors, failures or skips; all 10 fixed-grid action checks passed (six valid paths with BFS costs 6, 6, 0 per pair of modes, four expected NO_VALID_PATH rejections). Both plugin identities were observed. The latest full Gazebo and physical commissioning gates remain separate. No physical robot was connected.
The C01 plugin is independent of the C00 history-aware planner. It uses the seed-11
LILocBench Atlas MLP from experiments/recorded_pilots/atlas.json (Git blob 1c2ed10296f3aff8eb09341e5682998a66e4b6f6),
the same feature scaling and secondary priority as atlas_checkpoint.py. The model
is compiled into the plugin; no PyTorch dependency and no fallback. Inference is
lazy per insertion rather than the previous eager vectorized batch. Numerical
tie ordering can differ across floating-point implementations. No runtime benefit
or cross-site efficacy is claimed. The primary f=g+Manhattan and four-connected
unit edges preserve grid shortest-path cost; they do not prove physical safety.

Build (Ubuntu 24.04 / Jazzy):
```bash
source /opt/ros/jazzy/setup.bash
rosdep install --from-paths ros2_ws/src/dynnav_nav2_cpp --ignore-src --rosdistro jazzy -r -y
colcon build --base-paths ros2_ws/src/dynnav_nav2_cpp --packages-select dynnav_nav2_cpp
source install/setup.bash
colcon test --packages-select dynnav_nav2_cpp
colcon test-result --verbose
```

Merge the following into a reviewed complete Nav2 parameter file, not a standalone
bringup configuration. Keep the existing default planner and BT unchanged.
Explicitly select C01 or C01Manhattan in planning-only ComputePathToPose tests.

```yaml
planner_server:
  ros__parameters:
    planner_plugins: ["GridBased", "C01", "C01Manhattan"]
    GridBased:
      plugin: "nav2_navfn_planner::NavfnPlanner"
    C01:
      plugin: "dynnav_nav2_cpp::C01ErgoPlanner"
      learned: true
    C01Manhattan:
      plugin: "dynnav_nav2_cpp::C01ErgoPlanner"
      learned: false
```

Both modes reject all nonzero costmap values, including unknown and inflation.
This is intentionally conservative and may refuse reachable routes; footprint,
localization and costmap settings must be reviewed on the named platform. Search
runs on a locked snapshot, checks cancellation, rejects changed geometry and
rechecks route cells. It does not ensure the future costmap is unchanged,
kinodynamic feasibility, physical stopping, or real-time scheduling.

Before hardware: native Jazzy plugin load and tests; actual planner-server
ComputePathToPose parity; isolated Gazebo Nav2 closed-loop; authorized onsite
shadow mode (no controller goals); independent safety review; then supervised
physical trials following PHYSICAL_ROBOT_PROTOCOL.md. Do not send velocity or
navigation commands from CI. Record actual failures and preserve original bags.
Hardware platform/firmware, measured footprint, limits, independent emergency
stop, map calibration and operator approval remain missing.


## Native action and full Nav2 simulation candidate

The native CI adds ten ComputePathToPose requests on a fixed synthetic grid,
including BFS parity, reverse direction, same cell, occupied and unknown goals.
It retains actual planner logs and JSON even on failure. The unified simulation
workflow now includes c01_ergo and c01_manhattan under the default GridBased ID
and requires a real planner trace in addition to the existing strict navigation
gate. The native action gate passed at the exact revision above. The full Gazebo motion gate remains unverified.
The short-goal commissioning missions are not a randomized comparative study.

Simulation-only launch mode: `planner:=c01_ergo` or `planner:=c01_manhattan`.
Use the existing isolated Gazebo workflow; never run it on a hardware ROS network.

## Onsite planning-only shadow mode

Generate a separate parameter candidate from the operator-reviewed full platform
configuration without changing the existing default planner:

```bash
python3 contributions/01_learned_astar/experiments/c01_shadow_config.py \
  /path/to/reviewed_nav2.yaml /path/to/new_shadow_nav2.yaml
```

The operator must review and load the candidate in the actual ROS stack with
motors inhibited, verify TF and localization and record the costmap and
planner_server logs. The explicit planning client is
experiments/c01_shadow_probe.py; inspect --help. It sends ComputePathToPose only,
never FollowPath, NavigateToPose or velocity commands. The start and goal are
operator-verified coordinates, not arbitrary examples. Preserve the two paths,
action status and wall latency; inspect actual C01 log identity and map snapshots.
The shadow probe now requests the raw Nav2 master costmap before and after each
planning request, retains geometry and uint8 data as base64 with SHA-256, and
independently checks the returned path/cost against BFS on the external readback.
All four readbacks must match for the shadow evidence gate to pass. Identical
external snapshots cannot prove identical internal planner snapshots or exclude
transient changes between reads; the internal-map identity flag remains false.
The probe deliberately does not claim physical execution or hardware safety. Do not run while another
navigation action is active. No hardware run is authorized by this code.

## Native shadow and Gazebo evidence update

**Native shadow update:** [Jazzy CI](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49344765007) passed 30 native tests, 10 action checks, three costmap tests and the actual shadow client on a synthetic fixed grid. [Native Gazebo ERGO readiness](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670692/artifacts/16786421757) failed before any goal: the plugin configured, but lifecycle manager failed to transition the controller and planner_server / bt_navigator remained inactive. The [separate Python FollowPath repeat](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49343704651/artifacts/16785677194) also failed (controller progress). No successful C01 full-stack motion or physical trial is asserted.
