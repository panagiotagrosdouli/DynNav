# DynNav research robot fleet — C01–C26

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

On Ubuntu 24.04 with ROS 2 Jazzy and Gazebo Harmonic:

```bash
source /opt/ros/jazzy/setup.bash
python3 scripts/research_fleet/build_world.py --ids C01 --out /tmp/c01-fleet
# Terminal 1, use generated world; remove -s for GUI inspection
gz sim -r -s /tmp/c01-fleet/world.sdf
# Terminal 2, same ROS and Gazebo environment
ros2 run ros_gz_bridge parameter_bridge --ros-args -p config_file:=/tmp/c01-fleet/bridge.yaml
# Terminal 3
python3 scripts/research_fleet/commission.py --ids C01 --out /tmp/c01-fleet/results
```

Add `--render-sensors` to world generation and `--headless-rendering` to Gazebo server for optional camera/LiDAR sensor streaming; commissioning requires real world pose, wheel odometry and IMU only. For multiple robots, use comma-separated IDs. The workflow retains raw ROS-observed traces and per-robot SVG trajectory plots, not screenshots. Use simulator ground truth only for evaluation. Never treat simulation as real sensor data from a physical robot.

[Workflow runs and artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml) · [Real-data matrix](../configs/contributions/research_to_reality_matrix.json)
