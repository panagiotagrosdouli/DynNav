# Standalone C01–C26 robotic platforms

Each contribution has a dedicated simulated robot and directly runnable entry point.
The entry point generates its own world SDF, URDF, Gazebo bridge, Nav2 and SLAM
parameters and manifest from the existing registered robot geometry. The ROS 2
graph, staged startup and RViz2 infrastructure are reused, not 26 forked copies.
The simulation does not substitute a TurtleBot3. No physical deployment is authorized.

## Install once (Ubuntu 24.04, ROS 2 Jazzy, Gazebo Harmonic)
```bash
source /opt/ros/jazzy/setup.bash
sudo apt install ros-jazzy-rmw-cyclonedds-cpp ros-jazzy-ros-gz ros-jazzy-nav2-bringup ros-jazzy-slam-toolbox ros-jazzy-robot-state-publisher ros-jazzy-rviz2 ros-jazzy-rosbag2-storage-mcap python3-yaml python3-numpy python3-scipy python3-colcon-common-extensions
rosdep install --from-paths ros2_ws/src/dynnav_nav2_cpp --ignore-src --rosdistro jazzy -r -y
colcon build --base-paths ros2_ws/src/dynnav_nav2_cpp --packages-select dynnav_nav2_cpp
source install/setup.bash
```

From the repository root, for example:
```bash
python3 contributions/01_learned_astar/robot/launch.py
python3 contributions/02_uncertainty_calibration/robot/launch.py --headless --check-only
python3 contributions/04_irreversibility_returnability/robot/launch.py --headless --mission
```

Run only one entry point at a time in a dedicated local simulation environment.
Stop existing ROS processes on domain 76 first; the wrapper's local advisory lock
does not isolate unrelated processes or physical hardware. Never connect hardware.
The wrapper sets local discovery, domain 76, Cyclone DDS and a unique Gazebo partition.
Normal launch sends no goal; after readiness the operator may use RViz2 in simulation.
The Gazebo GUI starts separately after readiness; use a graphical session for GUI.
Ctrl-C stops the launch. `--prepare-only` only creates configuration (ROS
packages must be installed); `--check-only` runs sensor/SLAM/Nav2 readiness
then exits; `--mission` runs an existing scoped probe and exits.
The optional `--out` must be a new directory. Otherwise logs and generated files
are retained in a printed unique temporary directory.

| ID | Robot | Individual launcher | Existing mission wiring (not a new validation) |
|---|---|---|---|
| C01 | Atlas | [launch.py](../contributions/01_learned_astar/robot/launch.py) | Contribution-native navigation |
| C02 | Sigma | [launch.py](../contributions/02_uncertainty_calibration/robot/launch.py) | Baseline motion + calibration diagnostic |
| C03 | Aegis | [launch.py](../contributions/03_belief_risk_planning/robot/launch.py) | Contribution-native navigation |
| C04 | Odysseus | [launch.py](../contributions/04_irreversibility_returnability/robot/launch.py) | Contribution-native navigation |
| C05 | Sentinel | [launch.py](../contributions/05_safe_mode_navigation/robot/launch.py) | Scoped diagnostic/policy probe |
| C06 | Relay | [launch.py](../contributions/06_energy_connectivity/robot/launch.py) | Scoped diagnostic/policy probe |
| C07 | Scout | [launch.py](../contributions/07_next_best_view/robot/launch.py) | Contribution-native navigation |
| C08 | Guardian | [launch.py](../contributions/08_security_ids/robot/launch.py) | Scoped diagnostic/policy probe |
| C09 | Convoy | [launch.py](../contributions/09_multi_robot/robot/launch.py) | Baseline motion + passive-peer forecast |
| C10 | Agora | [launch.py](../contributions/10_human_language_ethics/robot/launch.py) | Scoped diagnostic/policy probe |
| C11 | Iris | [launch.py](../contributions/11_vlm_navigation_agent/robot/launch.py) | Live RGB + native VLM transport/validation fixtures |
| C12 | Nimbus | [launch.py](../contributions/12_diffusion_occupancy/robot/launch.py) | Live LiDAR polar-bin untrained diffusion diagnostic |
| C13 | Orion | [launch.py](../contributions/13_latent_world_model/robot/launch.py) | Live LiDAR posterior + untrained RSSM rollouts |
| C14 | Socrates | [launch.py](../contributions/14_causal_risk_attribution/robot/launch.py) | Live scan-change proxy + hypothetical SCM queries |
| C15 | Pulse | [launch.py](../contributions/15_neuromorphic_sensing/robot/launch.py) | Live RGB to frame-derived DVS/SNN diagnostic |
| C16 | Federator | [launch.py](../contributions/16_federated_nav_learning/robot/launch.py) | Frozen MR.CLAM model transfer to simulated wheel odometry |
| C17 | Cartographer | [launch.py](../contributions/17_topological_semantic_maps/robot/launch.py) | Live SLAM geometric graph connectivity diagnostic |
| C18 | Shield | [launch.py](../contributions/18_formal_safety_shields/robot/launch.py) | Live LiDAR point-velocity CBF shadow diagnostic |
| C19 | Hermes | [launch.py](../contributions/19_llm_mission_planner/robot/launch.py) | Live SLAM geometric zones + offline mission parser |
| C20 | Clarity | [launch.py](../contributions/20_multimodal_failure_explainer/robot/launch.py) | Synchronized simulated LiDAR/odometry/RGB and declared missing-input explanation |
| C21 | Pioneer | [launch.py](../contributions/21_ppo_navigation_agent/robot/launch.py) | Bounded on-policy PPO simulation pilot with exclusive command bridge |
| C22 | Mentor | [launch.py](../contributions/22_curriculum_rl/robot/launch.py) | Matched-budget goal-distance curriculum and fixed-target PPO pilot |
| C23 | Splat | [launch.py](../contributions/23_gaussian_splatting_mapper/robot/launch.py) | Live RGB-D Gaussian geometry diagnostic |
| C24 | Radiance | [launch.py](../contributions/24_nerf_uncertainty/robot/launch.py) | Live RGB-D small volumetric field training and pixel uncertainty diagnostic |
| C25 | Resilient | [launch.py](../contributions/25_adversarial_attack_simulator/robot/launch.py) | Passive scan health and offline recovery gate diagnostic |
| C26 | Harmonia | [launch.py](../contributions/26_swarm_consensus/robot/launch.py) | Four-model passive DDS ring average-consensus diagnostic |

C01 selects native ERGO; C03/C04/C07 submit contribution-native paths to
FollowPath in mission mode. C02/C05/C06/C08/C09/C10 run existing scoped
diagnostic or evaluation probes, not a proof of closed-loop research efficacy.
All C01–C26 now have scoped mission routes; readiness and implementation do not constitute scientific validation.
The base stack uses baseline Nav2 for C02–C26. Missing algorithm integrations,
sensor-specific validity and physical hardware remain open. No new runtime results
are asserted by adding these launchers. See [existing evidence and scope](../scripts/dedicated_robot/README.md).

The same shared test suite checks all 26 launcher identities and generated
model contracts. CI runtime evidence is separate: [dedicated robot workflow](../.github/workflows/dedicated-robot-nav2.yml).

## Additional live research adapters (candidate, not validated yet)

C15 consumes actual simulated RGB messages, converts them to grayscale and invokes the original DVS simulator and untrained SNN. Zero events on a static scene are valid; no native event sensor or latency/accuracy claim. C17 extracts observed-free connected tile components from live SLAM, calls the native topological graph planner, and checks every component against independent grid connectivity; labels are geometric, no semantic or collision-free navigation claim. C18 transforms live LiDAR returns into the base frame, evaluates the native CBF on a reduced set of measured points and independently checks the instantaneous inequalities for hypothetical commands; no command is published or safety guarantee made. Raw/derived observations and JSON are retained. The wrapper and CI expose these probes; they are not yet runtime-verified.

## Per-robot Gazebo research scenes

Each robot has a checked `robot/scenario.json` containing named static scene fixtures,
unique world name, identity and research scope. Use `--scenario` with the individual
launcher to generate that scene, URDF, bridge and complete Nav2/SLAM parameters.
The original commissioning world remains the default; existing evidence and mission
thresholds are unchanged. Existing `--mission` checks reject the scenario option
until independent scene-specific protocols are defined. The new scenes do not imply
moving obstacles, working semantic models, communication simulation or swarm control.

```bash
python3 contributions/01_learned_astar/robot/launch.py --scenario
python3 contributions/17_topological_semantic_maps/robot/launch.py --scenario --headless --check-only
python3 contributions/26_swarm_consensus/robot/launch.py --scenario --prepare-only --out /tmp/harmonia-scene
```

| Robot | Scene configuration |
|---|---|
| C01 Atlas | [c01_warehouse](../contributions/01_learned_astar/robot/scenario.json) |
| C02 Sigma | [c02_localization_landmarks](../contributions/02_uncertainty_calibration/robot/scenario.json) |
| C03 Aegis | [c03_risk_corridor](../contributions/03_belief_risk_planning/robot/scenario.json) |
| C04 Odysseus | [c04_return_route](../contributions/04_irreversibility_returnability/robot/scenario.json) |
| C05 Sentinel | [c05_stopping_course](../contributions/05_safe_mode_navigation/robot/scenario.json) |
| C06 Relay | [c06_resource_stations](../contributions/06_energy_connectivity/robot/scenario.json) |
| C07 Scout | [c07_viewpoint_exploration](../contributions/07_next_best_view/robot/scenario.json) |
| C08 Guardian | [c08_monitoring_course](../contributions/08_security_ids/robot/scenario.json) |
| C09 Convoy | [c09_crossing_aisles](../contributions/09_multi_robot/robot/scenario.json) |
| C10 Agora | [c10_social_zones](../contributions/10_human_language_ethics/robot/scenario.json) |
| C11 Iris | [c11_visual_landmarks](../contributions/11_vlm_navigation_agent/robot/scenario.json) |
| C12 Nimbus | [c12_occupancy_prediction](../contributions/12_diffusion_occupancy/robot/scenario.json) |
| C13 Orion | [c13_rollout_course](../contributions/13_latent_world_model/robot/scenario.json) |
| C14 Socrates | [c14_intervention_fixtures](../contributions/14_causal_risk_attribution/robot/scenario.json) |
| C15 Pulse | [c15_contrast_course](../contributions/15_neuromorphic_sensing/robot/scenario.json) |
| C16 Federator | [c16_client_scene](../contributions/16_federated_nav_learning/robot/scenario.json) |
| C17 Cartographer | [c17_mapping_rooms](../contributions/17_topological_semantic_maps/robot/scenario.json) |
| C18 Shield | [c18_safety_envelope](../contributions/18_formal_safety_shields/robot/scenario.json) |
| C19 Hermes | [c19_mission_landmarks](../contributions/19_llm_mission_planner/robot/scenario.json) |
| C20 Clarity | [c20_diagnostic_scene](../contributions/20_multimodal_failure_explainer/robot/scenario.json) |
| C21 Pioneer | [c21_policy_obstacles](../contributions/21_ppo_navigation_agent/robot/scenario.json) |
| C22 Mentor | [c22_curriculum_course](../contributions/22_curriculum_rl/robot/scenario.json) |
| C23 Splat | [c23_multiview_objects](../contributions/23_gaussian_splatting_mapper/robot/scenario.json) |
| C24 Radiance | [c24_neural_field_scene](../contributions/24_nerf_uncertainty/robot/scenario.json) |
| C25 Resilient | [c25_defensive_monitoring](../contributions/25_adversarial_attack_simulator/robot/scenario.json) |
| C26 Harmonia | [c26_swarm_scene](../contributions/26_swarm_consensus/robot/scenario.json) |

The manual dedicated robot CI workflow supports a `research_scene` input for
readiness-only checks; results retain the generated bundle and logs. These are
candidate scene definitions, not newly observed simulation outcomes.

## Configuration owned by each contribution

Each `robot/` now includes `stack.json` (Nav2, SLAM and sensor contract),
`robot.rviz`, `simulation.launch.py`, `prepare.py` and `STACK.md`.
The build reads local parameters and preserves the existing commissioning values.
The native ROS 2 entry point rejects another robot's bundle, stale source hashes,
and corrupted generated files before including the shared launch. Generated files
are placed in each robot's own `generated/research/` or `generated/commissioning/`
when using `prepare.py`; they are not checked into Git. This is a source-tree
launch, not a separate installed ROS package for each robot.

| ID | Robot | Local stack instructions |
|---|---|---|
| C01 | Atlas | [STACK.md](../contributions/01_learned_astar/robot/STACK.md) |
| C02 | Sigma | [STACK.md](../contributions/02_uncertainty_calibration/robot/STACK.md) |
| C03 | Aegis | [STACK.md](../contributions/03_belief_risk_planning/robot/STACK.md) |
| C04 | Odysseus | [STACK.md](../contributions/04_irreversibility_returnability/robot/STACK.md) |
| C05 | Sentinel | [STACK.md](../contributions/05_safe_mode_navigation/robot/STACK.md) |
| C06 | Relay | [STACK.md](../contributions/06_energy_connectivity/robot/STACK.md) |
| C07 | Scout | [STACK.md](../contributions/07_next_best_view/robot/STACK.md) |
| C08 | Guardian | [STACK.md](../contributions/08_security_ids/robot/STACK.md) |
| C09 | Convoy | [STACK.md](../contributions/09_multi_robot/robot/STACK.md) |
| C10 | Agora | [STACK.md](../contributions/10_human_language_ethics/robot/STACK.md) |
| C11 | Iris | [STACK.md](../contributions/11_vlm_navigation_agent/robot/STACK.md) |
| C12 | Nimbus | [STACK.md](../contributions/12_diffusion_occupancy/robot/STACK.md) |
| C13 | Orion | [STACK.md](../contributions/13_latent_world_model/robot/STACK.md) |
| C14 | Socrates | [STACK.md](../contributions/14_causal_risk_attribution/robot/STACK.md) |
| C15 | Pulse | [STACK.md](../contributions/15_neuromorphic_sensing/robot/STACK.md) |
| C16 | Federator | [STACK.md](../contributions/16_federated_nav_learning/robot/STACK.md) |
| C17 | Cartographer | [STACK.md](../contributions/17_topological_semantic_maps/robot/STACK.md) |
| C18 | Shield | [STACK.md](../contributions/18_formal_safety_shields/robot/STACK.md) |
| C19 | Hermes | [STACK.md](../contributions/19_llm_mission_planner/robot/STACK.md) |
| C20 | Clarity | [STACK.md](../contributions/20_multimodal_failure_explainer/robot/STACK.md) |
| C21 | Pioneer | [STACK.md](../contributions/21_ppo_navigation_agent/robot/STACK.md) |
| C22 | Mentor | [STACK.md](../contributions/22_curriculum_rl/robot/STACK.md) |
| C23 | Splat | [STACK.md](../contributions/23_gaussian_splatting_mapper/robot/STACK.md) |
| C24 | Radiance | [STACK.md](../contributions/24_nerf_uncertainty/robot/STACK.md) |
| C25 | Resilient | [STACK.md](../contributions/25_adversarial_attack_simulator/robot/STACK.md) |
| C26 | Harmonia | [STACK.md](../contributions/26_swarm_consensus/robot/STACK.md) |

New launch and bundle identity tests are provided; runtime results are pending.

## Contribution-owned diagnostics C11–C14 and C19

- [C11 Iris](../contributions/11_vlm_navigation_agent/robot/research.py): Live RGB + native VLM transport/validation fixtures.
- [C12 Nimbus](../contributions/12_diffusion_occupancy/robot/research.py): Live LiDAR polar-bin untrained diffusion diagnostic.
- [C13 Orion](../contributions/13_latent_world_model/robot/research.py): Live LiDAR posterior + untrained RSSM rollouts.
- [C14 Socrates](../contributions/14_causal_risk_attribution/robot/research.py): Live scan-change proxy + hypothetical SCM queries.
- [C19 Hermes](../contributions/19_llm_mission_planner/robot/research.py): Live SLAM geometric zones + offline mission parser.

These are read-only simulation diagnostics, not successful research-efficacy gates. C11 uses real simulated RGB and declared response fixtures, not a VLM. C12 uses a historical untrained score stub known to ignore conditioning; no dynamic prediction claim. C13 uses random weights and hypothetical actions. C14 uses a declared scalar proxy and modeled, not actual, interventions. C19 uses declared geometric zone names and keyword fallback, not LLM inference or execution. Each retains observation arrays, timestamps and JSON. Runtime validation is pending.

For C11, the native validator imports the DynNav researcher package (Pydantic 2). Use a Jazzy-compatible system Python virtual environment with ROS system packages visible: `python3 -m venv --system-site-packages .venv`, `source .venv/bin/activate`, then `python -m pip install 'pydantic>=2.7,<3'`. Install `python3-venv` and `python3-pil` if absent. No external VLM service is contacted by this diagnostic.

## Real datasets and physical calibration gates

Every C01–C26 robot owns `dataset.json`, `calibration.json`, `dataset.py` and `DATASET.md`.
The 20 distinct historical Actions runs covering the 26 tracks were checked as completed/successful;
shared run IDs do not denote independent experiments. Retained reports are not necessarily exact run artifacts.
The local entry point verifies identities and evidence blob hashes; it does not execute the original dataset.
Use the observed workflow at its recorded revision for acquisition/replay, and review publisher data terms.
Physical calibration is explicitly missing; simulation parameters are not measured hardware values.
The optional `--calibration-manifest` checks original measurement artifact hashes and metadata, not calibration accuracy.
The manifest must include id, physical_robot_id, operator, ISO measurement_date, and measurements with role (exact required string), measurement, method, units, uncertainty and artifacts with relative path and SHA-256.
C06 independently reproduced four SHA-256 verified original MiR100 recordings; see its local report.

| Robot | Dataset documentation |
|---|---|
| C01 Atlas | [DATASET.md](../contributions/01_learned_astar/robot/DATASET.md) |
| C02 Sigma | [DATASET.md](../contributions/02_uncertainty_calibration/robot/DATASET.md) |
| C03 Aegis | [DATASET.md](../contributions/03_belief_risk_planning/robot/DATASET.md) |
| C04 Odysseus | [DATASET.md](../contributions/04_irreversibility_returnability/robot/DATASET.md) |
| C05 Sentinel | [DATASET.md](../contributions/05_safe_mode_navigation/robot/DATASET.md) |
| C06 Relay | [DATASET.md](../contributions/06_energy_connectivity/robot/DATASET.md) |
| C07 Scout | [DATASET.md](../contributions/07_next_best_view/robot/DATASET.md) |
| C08 Guardian | [DATASET.md](../contributions/08_security_ids/robot/DATASET.md) |
| C09 Convoy | [DATASET.md](../contributions/09_multi_robot/robot/DATASET.md) |
| C10 Agora | [DATASET.md](../contributions/10_human_language_ethics/robot/DATASET.md) |
| C11 Iris | [DATASET.md](../contributions/11_vlm_navigation_agent/robot/DATASET.md) |
| C12 Nimbus | [DATASET.md](../contributions/12_diffusion_occupancy/robot/DATASET.md) |
| C13 Orion | [DATASET.md](../contributions/13_latent_world_model/robot/DATASET.md) |
| C14 Socrates | [DATASET.md](../contributions/14_causal_risk_attribution/robot/DATASET.md) |
| C15 Pulse | [DATASET.md](../contributions/15_neuromorphic_sensing/robot/DATASET.md) |
| C16 Federator | [DATASET.md](../contributions/16_federated_nav_learning/robot/DATASET.md) |
| C17 Cartographer | [DATASET.md](../contributions/17_topological_semantic_maps/robot/DATASET.md) |
| C18 Shield | [DATASET.md](../contributions/18_formal_safety_shields/robot/DATASET.md) |
| C19 Hermes | [DATASET.md](../contributions/19_llm_mission_planner/robot/DATASET.md) |
| C20 Clarity | [DATASET.md](../contributions/20_multimodal_failure_explainer/robot/DATASET.md) |
| C21 Pioneer | [DATASET.md](../contributions/21_ppo_navigation_agent/robot/DATASET.md) |
| C22 Mentor | [DATASET.md](../contributions/22_curriculum_rl/robot/DATASET.md) |
| C23 Splat | [DATASET.md](../contributions/23_gaussian_splatting_mapper/robot/DATASET.md) |
| C24 Radiance | [DATASET.md](../contributions/24_nerf_uncertainty/robot/DATASET.md) |
| C25 Resilient | [DATASET.md](../contributions/25_adversarial_attack_simulator/robot/DATASET.md) |
| C26 Harmonia | [DATASET.md](../contributions/26_swarm_consensus/robot/DATASET.md) |

## C16 recorded-model transfer

C16 now has a local read-only diagnostic using exact frozen MR.CLAM model parameters on timestamped simulated wheel odometry. It checks the source Git blob and reports source SHA-256, nonoverlapping one-second prediction windows, baselines, and odometry errors. This is not a deployed federation or a dynamic robot trial; runtime validation remains pending.

C20 Clarity: `--mission` is a read-only synchronized sensor-context and declared missing-input explainer diagnostic. It abstains on actual failure and cause labels, disables VLM and SCM, and retains raw observations and JSON. It is not a recorded-data model transfer, a genuine failure event, or a physical validation; CI runtime is pending.

C21 Pioneer uses a C21-only exclusive simulation command bridge in mission mode. A short on-policy PPO rollout and genuine CPU gradient update are attempted with LiDAR, wheel odometry and Gazebo world pose; no Nav2 goal is sent. The initial/trained/heuristic comparison is shadow-only on training observations. No independent held-out or physical navigation result is claimed. See the C21 stack guide for dependency installation. Runtime validation is pending.

C22 Mentor runs two fresh simulation arms with the same initial PPO weights and 24 training transitions / three update calls each; the fixed scheduler changes only goal distance, not world geometry. Both have eight deterministic evaluation transitions at a new relative heading, but different resulting start states and no held-out world. See C22 STACK.md for local runs and comparison. Runtime validation pending.

C23 Splat: `--mission` collects synchronized simulated RGB and metric depth, applies the nominal SDF camera model and baseline, integrates a sparse training pixel set into the original Gaussian geometry mapper and measures same-frame withheld-pixel nearest-neighbour geometry against the raw point cloud. It does not train a differentiable renderer, validate novel views or publish navigation goals. Runtime validation pending.

C24 Radiance: `--mission` passively collects one synchronized RGB-D pair with nominal SDF camera offsets, trains two instances of the existing small depth-supervised volumetric Field on disjoint RGB pixel sets, and records same-frame held-out RGB/depth errors, constant baselines and MC-dropout dispersion. It is not multiview NeRF SLAM, calibrated spatial uncertainty, transfer from TUM, or physical validation. CPU PyTorch is needed in the Python environment that can import ROS 2. Runtime validation pending.

C25 Resilient: `--mission` records 12 distinct live simulated LiDAR scans, evaluates a fail-closed data-health gate and replays separate declared missing/stale observation fixtures in memory. Recovery requires three consecutive healthy observations, compared with immediate release. No network traffic, sensor modification, command publication or actual fault recovery is performed. Measured observations are not independently labeled normal or faulty. Runtime validation pending.

C26 Harmonia: `--mission` generates four distinct stationary models, disables all ROS-to-Gazebo motion command bridges and connects only their separate simulated world pose streams. Four independent ROS 2 Python processes initialize from their own pose and exchange round-tagged estimates with their ring neighbors through DDS. After 20 rounds, a supervisor audits every received estimate, arithmetic recurrence, mean preservation, timestamps and convergence. No radio-link measurement, Byzantine consensus, fault injection, coordinated motion or physical validation. Runtime validation pending.

Validation follow-up: the failed C22 fixed-target artifact (run 49568291313, artifact 16901334910) retained eight completed transitions and one PPO update before the combined feedback/clearance guard failed. The revised pilot preserves the original 2 s freshness, 350 ms synchronization, clearance + 0.20 m and travel bounds, logs separate gate reasons, and waits stationary for fresh feedback after an optimizer block before the next block. This is a proposed robustness fix, not a confirmed diagnosis or successful rerun. CI apt installation now retries with freshly updated package indices and reports failures without bypassing them.
