# DynNav · Research Programme

[Ελληνικά](README_GR.md) · [Project home](../README.md) · [Detailed evidence](PROGRAMME_RECORD_EN.md)

![Research landscape](../assets/readme/dynnav_living_map.svg)

## Scientific scope

The programme connects planning, perception, learning and cooperative robotics. Its focused publication track, DynNav-R, studies history-conditioned returnability under action-triggered topology changes. The 26 registered modules are not 26 equally validated scientific claims.

## Research catalogue

| ID | Research direction | Platform |
|---|---|---|
| C01 | [Learned A*](01_learned_astar/README.md) | [Robot](01_learned_astar/robot/README.md) |
| C02 | [Uncertainty calibration](02_uncertainty_calibration/README.md) | [Robot](02_uncertainty_calibration/robot/README.md) |
| C03 | [Belief-space risk planning](03_belief_risk_planning/README.md) | [Robot](03_belief_risk_planning/robot/README.md) |
| C04 | [Irreversibility and returnability](04_irreversibility_returnability/README.md) | [Robot](04_irreversibility_returnability/robot/README.md) |
| C05 | [Safe-mode navigation](05_safe_mode_navigation/README.md) | [Robot](05_safe_mode_navigation/robot/README.md) |
| C06 | [Energy and connectivity](06_energy_connectivity/README.md) | [Robot](06_energy_connectivity/robot/README.md) |
| C07 | [Next-best-view exploration](07_next_best_view/README.md) | [Robot](07_next_best_view/robot/README.md) |
| C08 | [Intrusion detection](08_security_ids/README.md) | [Robot](08_security_ids/robot/README.md) |
| C09 | [Multi-robot coordination](09_multi_robot/README.md) | [Robot](09_multi_robot/robot/README.md) |
| C10 | [Human-aware navigation](10_human_language_ethics/README.md) | [Robot](10_human_language_ethics/robot/README.md) |
| C11 | [Vision-language navigation](11_vlm_navigation_agent/README.md) | [Robot](11_vlm_navigation_agent/robot/README.md) |
| C12 | [Diffusion occupancy](12_diffusion_occupancy/README.md) | [Robot](12_diffusion_occupancy/robot/README.md) |
| C13 | [Latent world models](13_latent_world_model/README.md) | [Robot](13_latent_world_model/robot/README.md) |
| C14 | [Causal risk attribution](14_causal_risk_attribution/README.md) | [Robot](14_causal_risk_attribution/robot/README.md) |
| C15 | [Neuromorphic sensing](15_neuromorphic_sensing/README.md) | [Robot](15_neuromorphic_sensing/robot/README.md) |
| C16 | [Federated learning](16_federated_nav_learning/README.md) | [Robot](16_federated_nav_learning/robot/README.md) |
| C17 | [Topological semantic maps](17_topological_semantic_maps/README.md) | [Robot](17_topological_semantic_maps/robot/README.md) |
| C18 | [Formal safety shields](18_formal_safety_shields/README.md) | [Robot](18_formal_safety_shields/robot/README.md) |
| C19 | [LLM mission planning](19_llm_mission_planner/README.md) | [Robot](19_llm_mission_planner/robot/README.md) |
| C20 | [Multimodal failure explanation](20_multimodal_failure_explainer/README.md) | [Robot](20_multimodal_failure_explainer/robot/README.md) |
| C21 | [PPO navigation](21_ppo_navigation_agent/README.md) | [Robot](21_ppo_navigation_agent/robot/README.md) |
| C22 | [Curriculum reinforcement learning](22_curriculum_rl/README.md) | [Robot](22_curriculum_rl/robot/README.md) |
| C23 | [Gaussian splatting](23_gaussian_splatting_mapper/README.md) | [Robot](23_gaussian_splatting_mapper/robot/README.md) |
| C24 | [NeRF uncertainty](24_nerf_uncertainty/README.md) | [Robot](24_nerf_uncertainty/robot/README.md) |
| C25 | [Adversarial robustness](25_adversarial_attack_simulator/README.md) | [Robot](25_adversarial_attack_simulator/robot/README.md) |
| C26 | [Swarm consensus](26_swarm_consensus/README.md) | [Robot](26_swarm_consensus/robot/README.md) |
| C27 | [Recoverability theory](27_Recoverability_Theory/README.md) | Theory proposal |

## Evaluation methodology

Separate synthetic software controls, recorded-data replay, simulated execution and physical validation. Consult the [detailed evidence record](PROGRAMME_RECORD_EN.md) and [bilingual evidence index](../docs/AUTHENTIC_CONTRIBUTION_INDEX.md) for results, negative outcomes and open validation requirements.

## Reproduce the registered suite

```bash
python scripts/run_contribution_suite.py --output-dir results/contribution_suite/c01-c26
```

C27 is a theory proposal outside the executable registry. [Registry](../configs/contributions/registry.yaml) · [Maturity matrix](../docs/CONTRIBUTION_MATURITY_MATRIX.md).
