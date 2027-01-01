# DynNav · Research Robot Fleet

## Simulation platforms for autonomous navigation research

[Project home](../README.md) · [Research programme](../contributions/README.md) · [Mechanical CAD](mechanical/README.md) · [Technical record](FLEET_TECHNICAL_RECORD.md)

| Atlas · C01 | Sentinel · C05 | Scout · C07 |
|---|---|---|
| ![Atlas](../assets/contributions/C01_overview.svg) | ![Sentinel](../assets/contributions/C05_overview.svg) | ![Scout](../assets/contributions/C07_overview.svg) |

## 1. Platform architecture

The fleet comprises 26 dedicated Gazebo SDF models for the registered research tracks. These are simulation platforms, not a claim that 26 physical robots have been manufactured.

```mermaid
flowchart LR
 A[SDF robot model] --> B[Gazebo dynamics]
 B --> C[Sensor messages]
 C --> D[ROS 2 bridge]
 D --> E[Controller / Nav2]
 E --> B
 B --> F[Independent world-pose evaluation]
```

## 2. Robot catalogue

Chassis dimensions refer to the collision box, not the external envelope. Sensor types are extracted from the retained SDF audit.

| Robot | Chassis L × W × H (m) | Sensors | Documentation |
|---|---|---|---|
| C01 · Atlas | 0.44 × 0.30 × 0.10 | imu, gpu_lidar | [Model](../contributions/01_learned_astar/robot/model.sdf) · [Platform](../contributions/01_learned_astar/robot/README.md) |
| C02 · Sigma | 0.46 × 0.30 × 0.10 | imu, gpu_lidar | [Model](../contributions/02_uncertainty_calibration/robot/model.sdf) · [Platform](../contributions/02_uncertainty_calibration/robot/README.md) |
| C03 · Aegis | 0.48 × 0.30 × 0.10 | imu, gpu_lidar | [Model](../contributions/03_belief_risk_planning/robot/model.sdf) · [Platform](../contributions/03_belief_risk_planning/robot/README.md) |
| C04 · Odysseus | 0.50 × 0.30 × 0.10 | imu, gpu_lidar | [Model](../contributions/04_irreversibility_returnability/robot/model.sdf) · [Platform](../contributions/04_irreversibility_returnability/robot/README.md) |
| C05 · Sentinel | 0.52 × 0.30 × 0.10 | imu, gpu_lidar | [Model](../contributions/05_safe_mode_navigation/robot/model.sdf) · [Platform](../contributions/05_safe_mode_navigation/robot/README.md) |
| C06 · Relay | 0.44 × 0.32 × 0.10 | imu, gpu_lidar | [Model](../contributions/06_energy_connectivity/robot/model.sdf) · [Platform](../contributions/06_energy_connectivity/robot/README.md) |
| C07 · Scout | 0.46 × 0.32 × 0.10 | imu, gpu_lidar, camera | [Model](../contributions/07_next_best_view/robot/model.sdf) · [Platform](../contributions/07_next_best_view/robot/README.md) |
| C08 · Guardian | 0.48 × 0.32 × 0.10 | imu, gpu_lidar | [Model](../contributions/08_security_ids/robot/model.sdf) · [Platform](../contributions/08_security_ids/robot/README.md) |
| C09 · Convoy | 0.50 × 0.32 × 0.10 | imu, gpu_lidar | [Model](../contributions/09_multi_robot/robot/model.sdf) · [Platform](../contributions/09_multi_robot/robot/README.md) |
| C10 · Agora | 0.52 × 0.32 × 0.10 | imu, gpu_lidar, camera | [Model](../contributions/10_human_language_ethics/robot/model.sdf) · [Platform](../contributions/10_human_language_ethics/robot/README.md) |
| C11 · Iris | 0.44 × 0.34 × 0.10 | imu, camera, depth_camera | [Model](../contributions/11_vlm_navigation_agent/robot/model.sdf) · [Platform](../contributions/11_vlm_navigation_agent/robot/README.md) |
| C12 · Nimbus | 0.46 × 0.34 × 0.10 | imu, gpu_lidar, depth_camera | [Model](../contributions/12_diffusion_occupancy/robot/model.sdf) · [Platform](../contributions/12_diffusion_occupancy/robot/README.md) |
| C13 · Orion | 0.48 × 0.34 × 0.10 | imu, gpu_lidar | [Model](../contributions/13_latent_world_model/robot/model.sdf) · [Platform](../contributions/13_latent_world_model/robot/README.md) |
| C14 · Socrates | 0.50 × 0.34 × 0.10 | imu, gpu_lidar, camera | [Model](../contributions/14_causal_risk_attribution/robot/model.sdf) · [Platform](../contributions/14_causal_risk_attribution/robot/README.md) |
| C15 · Pulse | 0.52 × 0.34 × 0.10 | imu, camera | [Model](../contributions/15_neuromorphic_sensing/robot/model.sdf) · [Platform](../contributions/15_neuromorphic_sensing/robot/README.md) |
| C16 · Federator | 0.44 × 0.30 × 0.10 | imu, gpu_lidar | [Model](../contributions/16_federated_nav_learning/robot/model.sdf) · [Platform](../contributions/16_federated_nav_learning/robot/README.md) |
| C17 · Cartographer | 0.46 × 0.30 × 0.10 | imu, gpu_lidar, camera, depth_camera | [Model](../contributions/17_topological_semantic_maps/robot/model.sdf) · [Platform](../contributions/17_topological_semantic_maps/robot/README.md) |
| C18 · Shield | 0.48 × 0.30 × 0.10 | imu, gpu_lidar | [Model](../contributions/18_formal_safety_shields/robot/model.sdf) · [Platform](../contributions/18_formal_safety_shields/robot/README.md) |
| C19 · Hermes | 0.50 × 0.30 × 0.10 | imu, camera | [Model](../contributions/19_llm_mission_planner/robot/model.sdf) · [Platform](../contributions/19_llm_mission_planner/robot/README.md) |
| C20 · Clarity | 0.52 × 0.30 × 0.10 | imu, gpu_lidar, camera | [Model](../contributions/20_multimodal_failure_explainer/robot/model.sdf) · [Platform](../contributions/20_multimodal_failure_explainer/robot/README.md) |
| C21 · Pioneer | 0.44 × 0.32 × 0.10 | imu, gpu_lidar | [Model](../contributions/21_ppo_navigation_agent/robot/model.sdf) · [Platform](../contributions/21_ppo_navigation_agent/robot/README.md) |
| C22 · Mentor | 0.46 × 0.32 × 0.10 | imu, gpu_lidar | [Model](../contributions/22_curriculum_rl/robot/model.sdf) · [Platform](../contributions/22_curriculum_rl/robot/README.md) |
| C23 · Splat | 0.48 × 0.32 × 0.10 | imu, camera, depth_camera | [Model](../contributions/23_gaussian_splatting_mapper/robot/model.sdf) · [Platform](../contributions/23_gaussian_splatting_mapper/robot/README.md) |
| C24 · Radiance | 0.50 × 0.32 × 0.10 | imu, camera, depth_camera | [Model](../contributions/24_nerf_uncertainty/robot/model.sdf) · [Platform](../contributions/24_nerf_uncertainty/robot/README.md) |
| C25 · Resilient | 0.52 × 0.32 × 0.10 | imu, gpu_lidar | [Model](../contributions/25_adversarial_attack_simulator/robot/model.sdf) · [Platform](../contributions/25_adversarial_attack_simulator/robot/README.md) |
| C26 · Harmonia | 0.44 × 0.34 × 0.10 | imu, gpu_lidar | [Model](../contributions/26_swarm_consensus/robot/model.sdf) · [Platform](../contributions/26_swarm_consensus/robot/README.md) |

Full masses, wheel radii, source revision and model-audit details: [technical record](FLEET_TECHNICAL_RECORD.md).

## 3. Experimental protocol

| Stage | Acceptance evidence |
|---|---|
| Static model audit | Geometry, inertial parameters and sensor configuration |
| Motion commissioning | Independent world-pose traces and sensor messages |
| Contribution-specific mission | Declared algorithm, scenario and acceptance threshold |
| Physical validation | Separate calibrated hardware experiments |

A commissioning pass does not imply mission success. Schematic images are not simulator screenshots. Retain failed runs and report independent position errors rather than relying solely on wheel odometry.

## Run one or more robots

Follow the [original execution commands](FLEET_TECHNICAL_RECORD.md#run-one-or-more-robots), [dedicated ROS 2 bringup](../scripts/dedicated_robot/README.md) and [fleet CI workflow](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

## 5. Experimental results

The [fleet technical record](FLEET_TECHNICAL_RECORD.md) retains the full commissioning tables, rendered pilot evidence, contribution-specific missions, provenance and limitations. Individual platform pages link to their measured traces and SDF models.

---

## Navigation

- [DynNav project root](../README.md)
