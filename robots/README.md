# DynNav research robot fleet — C01–C26

## Static model specifications / Στατικές προδιαγραφές μοντέλων

At the pinned revision `d30311f9627a68a01fcbfdcab26ecbe8fc26f185`, all 26 dedicated SDF files were retrieved and their chassis box dimensions, explicit link masses, wheel radius, model sensors, topics and differential-drive plugin fields were extracted. The registry agrees with chassis length/width, wheel radius and the first (base) link mass in all 26 files. The registry's `mass_kg` is **chassis/base-link mass**, not total simulated mass. Each model includes additional wheel and caster inertial masses. Chassis collision-box dimensions are not the robot's overall external envelope. These are simulation model parameters, not measured manufactured-robot specifications.

Στο συγκεκριμένο commit, τα πεδία και των 26 μοντέλων SDF ελέγχθηκαν στατικά. Η μάζα του μητρώου αφορά το πλαίσιο (base link), όχι τη συνολική μάζα του μοντέλου· οι διαστάσεις αφορούν το κουτί σύγκρουσης του πλαισίου, όχι τις εξωτερικές διαστάσεις. Δεν πρόκειται για μετρήσεις κατασκευασμένων ρομπότ.

| Robot / Ρομπότ | Chassis L × W × H (m) | Base mass (kg) | Sum of explicit link masses (kg) | Wheel radius (m) | SDF sensor types | Model |
|---|---|---:|---:|---:|---|---|
| C01 · Atlas | 0.44 × 0.30 × 0.10 | 3.00 | 3.56 | 0.085 | imu, gpu_lidar | [SDF](../contributions/01_learned_astar/robot/model.sdf) |
| C02 · Sigma | 0.46 × 0.30 × 0.10 | 3.20 | 3.76 | 0.090 | imu, gpu_lidar | [SDF](../contributions/02_uncertainty_calibration/robot/model.sdf) |
| C03 · Aegis | 0.48 × 0.30 × 0.10 | 3.40 | 3.96 | 0.095 | imu, gpu_lidar | [SDF](../contributions/03_belief_risk_planning/robot/model.sdf) |
| C04 · Odysseus | 0.50 × 0.30 × 0.10 | 3.60 | 4.16 | 0.085 | imu, gpu_lidar | [SDF](../contributions/04_irreversibility_returnability/robot/model.sdf) |
| C05 · Sentinel | 0.52 × 0.30 × 0.10 | 3.80 | 4.36 | 0.090 | imu, gpu_lidar | [SDF](../contributions/05_safe_mode_navigation/robot/model.sdf) |
| C06 · Relay | 0.44 × 0.32 × 0.10 | 4.00 | 4.56 | 0.095 | imu, gpu_lidar | [SDF](../contributions/06_energy_connectivity/robot/model.sdf) |
| C07 · Scout | 0.46 × 0.32 × 0.10 | 4.20 | 4.76 | 0.085 | imu, gpu_lidar, camera | [SDF](../contributions/07_next_best_view/robot/model.sdf) |
| C08 · Guardian | 0.48 × 0.32 × 0.10 | 3.00 | 3.56 | 0.090 | imu, gpu_lidar | [SDF](../contributions/08_security_ids/robot/model.sdf) |
| C09 · Convoy | 0.50 × 0.32 × 0.10 | 3.20 | 3.76 | 0.095 | imu, gpu_lidar | [SDF](../contributions/09_multi_robot/robot/model.sdf) |
| C10 · Agora | 0.52 × 0.32 × 0.10 | 3.40 | 3.96 | 0.085 | imu, gpu_lidar, camera | [SDF](../contributions/10_human_language_ethics/robot/model.sdf) |
| C11 · Iris | 0.44 × 0.34 × 0.10 | 3.60 | 4.16 | 0.090 | imu, camera, depth_camera | [SDF](../contributions/11_vlm_navigation_agent/robot/model.sdf) |
| C12 · Nimbus | 0.46 × 0.34 × 0.10 | 3.80 | 4.36 | 0.095 | imu, gpu_lidar, depth_camera | [SDF](../contributions/12_diffusion_occupancy/robot/model.sdf) |
| C13 · Orion | 0.48 × 0.34 × 0.10 | 4.00 | 4.56 | 0.085 | imu, gpu_lidar | [SDF](../contributions/13_latent_world_model/robot/model.sdf) |
| C14 · Socrates | 0.50 × 0.34 × 0.10 | 4.20 | 4.76 | 0.090 | imu, gpu_lidar, camera | [SDF](../contributions/14_causal_risk_attribution/robot/model.sdf) |
| C15 · Pulse | 0.52 × 0.34 × 0.10 | 3.00 | 3.56 | 0.095 | imu, camera | [SDF](../contributions/15_neuromorphic_sensing/robot/model.sdf) |
| C16 · Federator | 0.44 × 0.30 × 0.10 | 3.20 | 3.76 | 0.085 | imu, gpu_lidar | [SDF](../contributions/16_federated_nav_learning/robot/model.sdf) |
| C17 · Cartographer | 0.46 × 0.30 × 0.10 | 3.40 | 3.96 | 0.090 | imu, gpu_lidar, camera, depth_camera | [SDF](../contributions/17_topological_semantic_maps/robot/model.sdf) |
| C18 · Shield | 0.48 × 0.30 × 0.10 | 3.60 | 4.16 | 0.095 | imu, gpu_lidar | [SDF](../contributions/18_formal_safety_shields/robot/model.sdf) |
| C19 · Hermes | 0.50 × 0.30 × 0.10 | 3.80 | 4.36 | 0.085 | imu, camera | [SDF](../contributions/19_llm_mission_planner/robot/model.sdf) |
| C20 · Clarity | 0.52 × 0.30 × 0.10 | 4.00 | 4.56 | 0.090 | imu, gpu_lidar, camera | [SDF](../contributions/20_multimodal_failure_explainer/robot/model.sdf) |
| C21 · Pioneer | 0.44 × 0.32 × 0.10 | 4.20 | 4.76 | 0.095 | imu, gpu_lidar | [SDF](../contributions/21_ppo_navigation_agent/robot/model.sdf) |
| C22 · Mentor | 0.46 × 0.32 × 0.10 | 3.00 | 3.56 | 0.085 | imu, gpu_lidar | [SDF](../contributions/22_curriculum_rl/robot/model.sdf) |
| C23 · Splat | 0.48 × 0.32 × 0.10 | 3.20 | 3.76 | 0.090 | imu, camera, depth_camera | [SDF](../contributions/23_gaussian_splatting_mapper/robot/model.sdf) |
| C24 · Radiance | 0.50 × 0.32 × 0.10 | 3.40 | 3.96 | 0.095 | imu, camera, depth_camera | [SDF](../contributions/24_nerf_uncertainty/robot/model.sdf) |
| C25 · Resilient | 0.52 × 0.32 × 0.10 | 3.60 | 4.16 | 0.085 | imu, gpu_lidar | [SDF](../contributions/25_adversarial_attack_simulator/robot/model.sdf) |
| C26 · Harmonia | 0.44 × 0.34 × 0.10 | 3.80 | 4.36 | 0.090 | imu, gpu_lidar | [SDF](../contributions/26_swarm_consensus/robot/model.sdf) |

[Machine-readable extraction with per-model blob SHA and topic names](../docs/audits/AGENT_04_ROBOT_MODEL_CHECKS.json) · [Standalone launch and ROS 2 interface guide](../docs/STANDALONE_ROBOT_PLATFORMS.md).

Static inspection does not establish XML schema validity, launch success, calibration, actual actuator performance, computing requirements, mechanical tolerances or physical construction. SDF topics are Gazebo-side declarations, not proof of working ROS 2 bridging. See each contribution and run-specific evidence before claiming integration or mission success.

[Contribution portfolio (EN)](../README.md#research-contributions--c01c26) · [Ελληνικά](../README_GR.md) · [Original rendered archives](rendered_archives.json). Each contribution README embeds its own actual Gazebo clip and describes the separate algorithm-specific result and limitations.

26 dedicated simulated robot models with separate ROS 2 topics and contribution-specific mission designs. Shared differential drive is deliberately reused; chassis dimensions, sensor complements and commissioning profiles vary. These are models, not 26 manufactured robots.

| ID | Robot | Intended mission | Model and visual |
|---|---|---|---|
| C01 | **Atlas** | A* route selection in a maze | [Robot](../contributions/01_learned_astar/robot/README.md) |
| C02 | **Sigma** | Calibrate localization uncertainty | [Robot](../contributions/02_uncertainty_calibration/robot/README.md) |
| C03 | **Aegis** | Plan around uncertain obstacles | [Robot](../contributions/03_belief_risk_planning/robot/README.md) |
| C04 | **Odysseus** | Preserve a route back to base | [Robot](../contributions/04_irreversibility_returnability/robot/README.md) |
| C05 | **Sentinel** | Switch speed and stop under risk | [Robot](../contributions/05_safe_mode_navigation/robot/README.md) |
| C06 | **Relay** | Balance energy and link availability | [Robot](../contributions/06_energy_connectivity/robot/README.md) |
| C07 | **Scout** | Explore informative viewpoints | [Robot](../contributions/07_next_best_view/robot/README.md) |
| C08 | **Guardian** | Detect anomalous robot telemetry offline | [Robot](../contributions/08_security_ids/robot/README.md) |
| C09 | **Convoy** | Coordinate with a second mobile robot | [Robot](../contributions/09_multi_robot/robot/README.md) |
| C10 | **Agora** | Navigate around human zones | [Robot](../contributions/10_human_language_ethics/robot/README.md) |
| C11 | **Iris** | Ground a visual navigation goal | [Robot](../contributions/11_vlm_navigation_agent/robot/README.md) |
| C12 | **Nimbus** | Predict future occupancy | [Robot](../contributions/12_diffusion_occupancy/robot/README.md) |
| C13 | **Orion** | Predict action-conditioned motion | [Robot](../contributions/13_latent_world_model/robot/README.md) |
| C14 | **Socrates** | Attribute failure causes | [Robot](../contributions/14_causal_risk_attribution/robot/README.md) |
| C15 | **Pulse** | Process asynchronous visual events | [Robot](../contributions/15_neuromorphic_sensing/robot/README.md) |
| C16 | **Federator** | Train local client and aggregate models | [Robot](../contributions/16_federated_nav_learning/robot/README.md) |
| C17 | **Cartographer** | Build a semantic topological map | [Robot](../contributions/17_topological_semantic_maps/robot/README.md) |
| C18 | **Shield** | Enforce a formal command safety gate | [Robot](../contributions/18_formal_safety_shields/robot/README.md) |
| C19 | **Hermes** | Convert instructions to reviewed missions | [Robot](../contributions/19_llm_mission_planner/robot/README.md) |
| C20 | **Clarity** | Explain an observed failure | [Robot](../contributions/20_multimodal_failure_explainer/robot/README.md) |
| C21 | **Pioneer** | Learn a navigation policy with PPO | [Robot](../contributions/21_ppo_navigation_agent/robot/README.md) |
| C22 | **Mentor** | Learn over progressively harder worlds | [Robot](../contributions/22_curriculum_rl/robot/README.md) |
| C23 | **Splat** | Collect calibrated views for 3DGS | [Robot](../contributions/23_gaussian_splatting_mapper/robot/README.md) |
| C24 | **Radiance** | Estimate neural-map uncertainty | [Robot](../contributions/24_nerf_uncertainty/robot/README.md) |
| C25 | **Resilient** | Evaluate defensive fault recovery | [Robot](../contributions/25_adversarial_attack_simulator/robot/README.md) |
| C26 | **Harmonia** | Estimate shared state by consensus | [Robot](../contributions/26_swarm_consensus/robot/README.md) |

Each robot has a distinct SDF, sensor configuration and ROS namespace. The visual assets describe the intended contribution architecture, not simulated or physical evidence. The first experiment verifies Gazebo motion and ROS topic isolation using bounded profiles; C05 also exercises its original state machine on declared synthetic risk inputs. Other original algorithms are not silently replaced or claimed integrated.

## Run one or more robots

On Ubuntu 24.04 with ROS 2 Jazzy and Gazebo Harmonic, on an isolated simulation host with no physical robot drivers. Set the same ROS discovery environment in **all three terminals**. The commissioning script rejects absent explicit simulation intent, domains other than 43/45, remote ROS discovery and configured static peers/discovery servers. This configuration guard is not a physical safety system.

```bash
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=43 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
unset ROS_STATIC_PEERS ROS_DISCOVERY_SERVER
python3 scripts/research_fleet/build_world.py --ids C01 --out /tmp/c01-fleet
# Terminal 1, use generated world; remove -s for GUI inspection
gz sim -r -s /tmp/c01-fleet/world.sdf
# Terminal 2, same ROS and Gazebo environment
ros2 run ros_gz_bridge parameter_bridge --ros-args -p config_file:=/tmp/c01-fleet/bridge.yaml
# Terminal 3
python3 scripts/research_fleet/commission.py --simulation-only --ids C01 --out /tmp/c01-fleet/results
```

Add `--render-sensors` to world generation and `--headless-rendering` to Gazebo server for optional camera/LiDAR sensor streaming; commissioning requires real world pose, wheel odometry and IMU only. For multiple robots, use comma-separated IDs. The workflow retains raw ROS-observed traces and per-robot SVG trajectory plots, not screenshots. Use simulator ground truth only for evaluation. Never treat simulation as real sensor data from a physical robot.

[Workflow runs and artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml) · [Real-data matrix](../configs/contributions/research_to_reality_matrix.json)

## Observed commissioning results — 2026-12-14

All 26 named models passed the bounded actual Gazebo / ROS 2 motion and telemetry check on the exact source revision `f7f8b4ec4c8e1d27caa84d7075e6b39c2fb7da7a`. Each linked robot README now includes an observed trajectory/speed plot and trace JSON. These are simulator measurements and not proof of contribution-specific mission efficacy or physical robot deployment.

[Machine-readable results](MEASURED_COMMISSIONING_2026-12-14.json) · [Successful run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965).

| Robot | Displacement (m) | World pose messages | Visual result |
|---|---:|---:|---|
| C01 Atlas | 0.470 | 101 | [Observed plot](../contributions/01_learned_astar/robot/measured_commissioning.svg) |
| C02 Sigma | 0.512 | 101 | [Observed plot](../contributions/02_uncertainty_calibration/robot/measured_commissioning.svg) |
| C03 Aegis | 0.554 | 101 | [Observed plot](../contributions/03_belief_risk_planning/robot/measured_commissioning.svg) |
| C04 Odysseus | 0.596 | 101 | [Observed plot](../contributions/04_irreversibility_returnability/robot/measured_commissioning.svg) |
| C05 Sentinel | 0.302 | 101 | [Observed plot](../contributions/05_safe_mode_navigation/robot/measured_commissioning.svg) |
| C06 Relay | 0.685 | 101 | [Observed plot](../contributions/06_energy_connectivity/robot/measured_commissioning.svg) |
| C07 Scout | 0.470 | 101 | [Observed plot](../contributions/07_next_best_view/robot/measured_commissioning.svg) |
| C08 Guardian | 0.512 | 101 | [Observed plot](../contributions/08_security_ids/robot/measured_commissioning.svg) |
| C09 Convoy | 0.554 | 101 | [Observed plot](../contributions/09_multi_robot/robot/measured_commissioning.svg) |
| C10 Agora | 0.595 | 101 | [Observed plot](../contributions/10_human_language_ethics/robot/measured_commissioning.svg) |
| C11 Iris | 0.642 | 101 | [Observed plot](../contributions/11_vlm_navigation_agent/robot/measured_commissioning.svg) |
| C12 Nimbus | 0.684 | 101 | [Observed plot](../contributions/12_diffusion_occupancy/robot/measured_commissioning.svg) |
| C13 Orion | 0.469 | 101 | [Observed plot](../contributions/13_latent_world_model/robot/measured_commissioning.svg) |
| C14 Socrates | 0.511 | 101 | [Observed plot](../contributions/14_causal_risk_attribution/robot/measured_commissioning.svg) |
| C15 Pulse | 0.552 | 101 | [Observed plot](../contributions/15_neuromorphic_sensing/robot/measured_commissioning.svg) |
| C16 Federator | 0.598 | 101 | [Observed plot](../contributions/16_federated_nav_learning/robot/measured_commissioning.svg) |
| C17 Cartographer | 0.641 | 101 | [Observed plot](../contributions/17_topological_semantic_maps/robot/measured_commissioning.svg) |
| C18 Shield | 0.682 | 101 | [Observed plot](../contributions/18_formal_safety_shields/robot/measured_commissioning.svg) |
| C19 Hermes | 0.468 | 101 | [Observed plot](../contributions/19_llm_mission_planner/robot/measured_commissioning.svg) |
| C20 Clarity | 0.510 | 101 | [Observed plot](../contributions/20_multimodal_failure_explainer/robot/measured_commissioning.svg) |
| C21 Pioneer | 0.556 | 101 | [Observed plot](../contributions/21_ppo_navigation_agent/robot/measured_commissioning.svg) |
| C22 Mentor | 0.598 | 101 | [Observed plot](../contributions/22_curriculum_rl/robot/measured_commissioning.svg) |
| C23 Splat | 0.640 | 101 | [Observed plot](../contributions/23_gaussian_splatting_mapper/robot/measured_commissioning.svg) |
| C24 Radiance | 0.681 | 101 | [Observed plot](../contributions/24_nerf_uncertainty/robot/measured_commissioning.svg) |
| C25 Resilient | 0.468 | 101 | [Observed plot](../contributions/25_adversarial_attack_simulator/robot/measured_commissioning.svg) |
| C26 Harmonia | 0.513 | 101 | [Observed plot](../contributions/26_swarm_consensus/robot/measured_commissioning.svg) |

## Actual rendered pilot — 4 robots

### C11 Iris

![Actual simulated robot camera frame](../contributions/11_vlm_navigation_agent/robot/gazebo_scene.png)

[ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299634657/artifacts/16757656729)

### C23 Splat

![Actual simulated robot camera frame](../contributions/23_gaussian_splatting_mapper/robot/gazebo_scene.png)

[ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299634657/artifacts/16757656729)

### C01 Atlas

![Actual simulated robot camera frame](../contributions/01_learned_astar/robot/gazebo_scene.png)

[ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299634657/artifacts/16759785742)

### C05 Sentinel

![Actual simulated robot camera frame](../contributions/05_safe_mode_navigation/robot/gazebo_scene.png)

[ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299634657/artifacts/16759785742)

[Verified provenance](RENDERED_PILOT_2026-12-14.json). Simulated imagery, not physical robot data.

## Six executed contribution-specific missions — 2026-12-14

- **C01 Atlas — PASS**, final world error 0.061 m: [observed plot](../contributions/01_learned_astar/robot/native_mission_wheel_imu.svg).
- **C03 Aegis — PASS**, final world error 0.076 m: [observed plot](../contributions/03_belief_risk_planning/robot/native_mission_wheel_imu.svg).
- **C04 Odysseus — PASS**, final world error 0.053 m: [observed plot](../contributions/04_irreversibility_returnability/robot/native_mission_wheel_imu.svg).
- **C07 Scout — PASS**, final world error 0.061 m: [observed plot](../contributions/07_next_best_view/robot/native_mission_wheel_imu.svg).
- **C05 Sentinel — PASS**, conservative body clearance 0.317 m: [observed plot](../contributions/05_safe_mode_navigation/robot/lidar_safety_mission.svg).
- **C18 Shield — PASS**, conservative body clearance 0.271 m: [observed plot](../contributions/18_formal_safety_shields/robot/lidar_safety_mission.svg).

[Verified results](EXECUTED_NATIVE_AND_LIDAR_MISSIONS_2026-12-14.json). Prior failures retained; no physical validation.
