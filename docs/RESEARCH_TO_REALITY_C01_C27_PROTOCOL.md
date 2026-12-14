# C01–C27 Research-to-Reality execution programme

Status: prospective, not executed. This programme extends, not replaces, the canonical contribution registry, REAL_INTEGRATION_LEDGER and existing evidence. The companion [machine-readable matrix](../configs/contributions/research_to_reality_matrix.json) covers all 27 tracks (C27 remains outside the C01–C26 canonical registry). Candidate sources are not acquired data.

## Common execution contract

- Ubuntu 24.04, ROS 2 Jazzy, Gazebo Harmonic, ros_gz, Nav2, rosbag2 and RViz2. See https://gazebosim.org/docs/harmonic/ros_installation/.
- Reuse the existing dynnav_nav2_cpp, dynnav_nav2_benchmark, dynnav_bringup, dynnav_nav2, dynnav_research_interfaces and dynnav_turtlebot3 packages; inspect launch and message contracts before adding interfaces. Do not fork the existing G1 topology experiments.
- Separate simulation clocks from recorded sensor clocks; verify TF frames, calibration, sensor rates, missing samples and topic contracts. Never enable motor actuation during offline replay. Simulator ground truth must not leak into planner inputs.
- Each contribution needs an offline recorded-data task, a relevant simulation/replay integration task and, where meaningful and feasible, a closed-loop simulation task. For formal, language, security or mapping methods, choose a task appropriate to their claim rather than inventing a navigation success metric.
- Freeze paired scenarios, seeds, baselines, primary metric, exclusion rules and analysis before comparative execution. Commissioning runs are exploratory. Use independent world/site/session splits and matched training budgets. Choose confirmatory sample sizes from precision/power requirements; do not treat scans or time steps as independent trials.
- Record negative results and failed infrastructure separately. Retain all valid trials and report exclusions. Report paired effect sizes and confidence intervals with experimental units respected.
- Data acquisition gate: verify source terms, exact revision/file ID, checksums, modalities, calibration, labels, splits and consent as applicable; do not redistribute restricted data. Dingo and LILocBench refer to existing repository evidence, not newly acquired files. All other candidates in the matrix require suitability/access checks. Where existing data cannot establish the claim, collect authorized physical observations rather than substitute synthetic data.
- Evidence categories: implementation; synthetic mechanism; recorded-data offline; actual model training; ROS integration; physics simulation; physical robot execution. Never promote one category to another.
- Safety: security work is restricted to authorized isolated defensive replay; LLM/VLM outputs are validated mission proposals, not direct actuation. Physical tests require commissioned hardware and supervision.

## First executable batch (reuse existing infrastructure)

From the repository root on a provisioned Jazzy machine, follow the existing benchmark README:

```bash
source /opt/ros/jazzy/setup.bash
rosdep install --from-paths ros2_ws/src/dynnav_nav2_cpp ros2_ws/src/dynnav_nav2_benchmark --ignore-src --rosdistro jazzy -r -y
colcon build --base-paths ros2_ws/src/dynnav_nav2_cpp ros2_ws/src/dynnav_nav2_benchmark --packages-select dynnav_nav2_cpp dynnav_nav2_benchmark
source install/setup.bash
ros2 launch dynnav_nav2_benchmark tb3_static_planner_benchmark.launch.py headless:=true repetitions:=1 output_dir:=$PWD/results/research_to_reality_commissioning/static
ros2 launch dynnav_nav2_benchmark tb3_dynamic_execution_benchmark.launch.py headless:=true repetitions:=1 output_dir:=$PWD/results/research_to_reality_commissioning/dynamic
```

These are commissioning commands, not confirmatory experiments. Static planning does not measure executed collision or recovery. Verify outputs and trial validity as documented in the benchmark README. Use existing history and correlated-history launch files only under their specific frozen protocols.

## Per-run evidence bundle

Keep exact source SHA, environment/package versions, command line, configuration and source-data hashes, split IDs, seed, raw trial table, metric definitions, actual model checkpoint where applicable, stdout/stderr and exit status, validity and exclusions, and artifact SHA-256. Retain raw rosbags only where terms allow, or retain an authorized location and checksum. Use the existing paper manifest for publication claims. No performance numbers are asserted here.

## Execution priority

1. C01–C07 and C27: baseline build, recorded-data provenance, navigation and recoverability commissioning.
2. C08–C10 and C25–C26: isolated defensive replay and distributed/human navigation.
3. C11–C17 and C19–C20: actual inference, model training and independently labeled outputs.
4. C18 and C21–C24: formal assumptions, actual learning and rendering/mapping studies; GPU/physical resources where needed.

Dependencies may require reordering. Existing evidence and overlapping PRs must be reconciled before new experiments. Native CI was reported blocked in the 2026-12-10 audit; recheck issue #298 and current workflow status before claiming test execution. No runner or billing changes are authorized by this protocol.
