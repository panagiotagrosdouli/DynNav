# Contribution catalogue

What each contribution takes in, what it returns and how to try it. Results are in the [study in simulation](../results/replicated_c01_c26/RESULTS.md) and the [drives in Gazebo](../results/closed_loop/RESULTS.md).

Try one, for example C05. This runs a small synthetic experiment and writes a CSV file:

```bash
python scripts/run_contribution_suite.py --only C05 --output-dir /tmp/dynnav-demo
```

| ID | Contribution | Kind | Input | Output | Also needs |
|---|---|---|---|---|---|
| C01 | [Learned A* Search](../contributions/01_learned_astar/README.md) | [implementation](../contributions/01_learned_astar/code/astar_learned_heuristic.py) | occupancy grid, start, goal, trained network | heuristic values for A*, and a path | PyTorch |
| C02 | [Uncertainty Calibration](../contributions/02_uncertainty_calibration/README.md) | [implementation](../contributions/02_uncertainty_calibration/code/uncertainty_calibrator.py) | predictions with their claimed spread, and true values | corrected spread and coverage | – |
| C03 | [Belief and Risk Planning](../contributions/03_belief_risk_planning/README.md) | [implementation](../contributions/03_belief_risk_planning/code/risk_tradeoff_analyzer.py) | candidate routes with samples of their risk | route that limits the worst cases | – |
| C04 | [Irreversibility and Returnability](../contributions/04_irreversibility_returnability/README.md) | [implementation](../contributions/04_irreversibility_returnability/code/returnability_planner.py) | occupancy grid, irreversibility and returnability maps, start, goal | path that avoids places with no way back | – |
| C05 | [Safe-Mode Navigation](../contributions/05_safe_mode_navigation/README.md) | [implementation](../contributions/05_safe_mode_navigation/code/safe_mode_controller.py) | risk between 0 and 1, once per step | mode and speed factor | – |
| C06 | [Energy and Connectivity](../contributions/06_energy_connectivity/README.md) | [implementation](../contributions/06_energy_connectivity/code/recharge_planner.py) | grid, start, goal, charging stations, battery | path with charging stops | – |
| C07 | [Next-Best View](../contributions/07_next_best_view/README.md) | [implementation](../contributions/07_next_best_view/code/nbv_scoring.py) | candidate views with information gain, distance and return chance | ranked views | – |
| C08 | [Security IDS](../contributions/08_security_ids/README.md) | [implementation](../contributions/08_security_ids/code/cusum_detector.py) | stream of sensor residuals | alarm | – |
| C09 | [Multi-Robot Navigation](../contributions/09_multi_robot/README.md) | [implementation](../contributions/09_multi_robot/code/decentralized_nav.py) | grid, and start, goal and priority of each robot | moves of each robot without conflicts | – |
| C10 | [Human, Language, and Ethics](../contributions/10_human_language_ethics/README.md) | [implementation](../contributions/10_human_language_ethics/code/human_ethics_policy.py) | distance to people and context | speed limit, with its reason | – |
| C11 | [VLM Navigation Agent](../contributions/11_vlm_navigation_agent/README.md) | [implementation](../contributions/11_vlm_navigation_agent/vlm_goal_validator.py) | goal proposed by a vision-language model, and the map | accept, ask again or reject | an external model for real proposals |
| C12 | [Diffusion Occupancy](../contributions/12_diffusion_occupancy/README.md) | [implementation](../contributions/12_diffusion_occupancy/trained_predictor.py) | three past occupancy frames | probability of occupancy three frames ahead | PyTorch |
| C13 | [Latent World Model](../contributions/13_latent_world_model/README.md) | [implementation](../contributions/13_latent_world_model/learned_motion.py) | log of poses and commands | motion model for planning | – |
| C14 | [Causal Risk Attribution](../contributions/14_causal_risk_attribution/README.md) | [implementation](../contributions/14_causal_risk_attribution/causal_risk.py) | causal graph and measured values | causes, ranked by how unusual each one is | – |
| C15 | [Neuromorphic Sensing](../contributions/15_neuromorphic_sensing/README.md) | [implementation](../contributions/15_neuromorphic_sensing/neuromorphic_sensing.py) | image stream, turned into events | obstacle detection in each block | – |
| C16 | [Federated Navigation Learning](../contributions/16_federated_nav_learning/README.md) | [implementation](../contributions/16_federated_nav_learning/federated_nav.py) | driving logs that stay on each robot | shared steering model | – |
| C17 | [Topological Semantic Maps](../contributions/17_topological_semantic_maps/README.md) | [implementation](../contributions/17_topological_semantic_maps/topo_semantic_map.py) | rooms, doors and labels | route through rooms | – |
| C18 | [Formal Safety Shields](../contributions/18_formal_safety_shields/README.md) | [implementation](../contributions/18_formal_safety_shields/formal_safety_shields.py) | velocity command, position, obstacles | corrected command | – |
| C19 | [LLM Mission Planner](../contributions/19_llm_mission_planner/README.md) | [implementation](../contributions/19_llm_mission_planner/llm_mission_planner.py) | written order | checked list of stops | an external model; without one it uses its own parser |
| C20 | [Multimodal Failure Explainer](../contributions/20_multimodal_failure_explainer/README.md) | [implementation](../contributions/20_multimodal_failure_explainer/multimodal_failure_explainer.py) | failure event with measurements | report with ranked causes and actions | – |
| C21 | [PPO Navigation Agent](../contributions/21_ppo_navigation_agent/README.md) | [implementation](../contributions/21_ppo_navigation_agent) | 13 distances and goal values | forward and turning speed | – |
| C22 | [Curriculum RL](../contributions/22_curriculum_rl/README.md) | [implementation](../contributions/22_curriculum_rl/curriculum_rl.py) | success rate on the current stage | difficulty of the next training stage | – |
| C23 | [Gaussian Splatting Mapper](../contributions/23_gaussian_splatting_mapper/README.md) | [implementation](../contributions/23_gaussian_splatting_mapper/gaussian_splatting_map.py) | 3D points from a depth camera | Gaussian map and occupancy grid | – |
| C24 | [NeRF Uncertainty](../contributions/24_nerf_uncertainty/README.md) | [implementation](../contributions/24_nerf_uncertainty/trained_field.py) | camera rays with colours | colour, depth and uncertainty of new views | PyTorch |
| C25 | [Adversarial Attack Simulator](../contributions/25_adversarial_attack_simulator/README.md) | [simulation](../contributions/25_adversarial_attack_simulator/adversarial_attacks.py) | clean sensor data | attacked sensor data, and a detector's alarm | – |
| C26 | [Swarm Consensus](../contributions/26_swarm_consensus/README.md) | [implementation](../contributions/26_swarm_consensus/swarm_consensus.py) | route proposals, some of them false | one agreed route | – |
| C27 | [Recoverability Theory](../contributions/27_Recoverability_Theory/README.md) | [theory](../contributions/27_Recoverability_Theory/README.md) | grid, hazards and safe cells | definitions and statements about the chance to return | – |

**Kinds**

- **implementation**: Runs its own method
- **simulation**: Produces test conditions
- **theory**: Definitions and proofs, no robot program

No contribution has been tested on a physical robot by this project.

This page is written by `scripts/contribution_catalogue.py` from `configs/contributions/interfaces.yaml`.
