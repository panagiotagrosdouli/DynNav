# Research progress by contribution

[Updated bilingual contribution documentation and simulation index](CONTRIBUTION_PORTFOLIO.md). Scoped mission and scientific validation remain separate.

[Audit scope](archive/FULL_REPOSITORY_AUDIT.md) · [Ten separate status fields](research_tasks.json) · [Pilot measurements](SCIENTIFIC_GAPS.md)

All tracks remain partially implemented. Prior simulation refers to a separate fleet branch. Physical validation and fresh CI verification remain blocked in this review.

## C01

Learned A* Search · 127 source files · 9 flagged for review.

[atlas](../experiments/recorded_pilots/atlas.json) · [c01_c04_offline_intel_trials_2026-12-11](../evidence/c01_c04_offline_intel_trials_2026-12-11.json) · [c01_c04_offline_mit_trials_2026-12-11](../evidence/c01_c04_offline_mit_trials_2026-12-11.json) · [c01_c04_offline_summary_2026-12-11](../evidence/c01_c04_offline_summary_2026-12-11.json) · [c01_c04_source_and_contract_audit_2026-12-11](../evidence/c01_c04_source_and_contract_audit_2026-12-11.json) · [c01_c04_transfer_intel_trials_2026-12-11](../evidence/c01_c04_transfer_intel_trials_2026-12-11.json) · [c01_c04_transfer_mit_trials_2026-12-11](../evidence/c01_c04_transfer_mit_trials_2026-12-11.json) · [c01_c04_transfer_summary_2026-12-11](../evidence/c01_c04_transfer_summary_2026-12-11.json) · [c01_real_map_verified_2026-12-10](../evidence/c01_real_map_verified_2026-12-10.json)

Prior fleet records include measured commissioning, native mission observed, native mission wheel imu, gazebo rendered evidence.

Train on independently sourced real maps; evaluate disjoint sites, cost optimality, expansions and latency.

## C02

Uncertainty Calibration · 49 source files · 4 flagged for review.

[c02_mrclam_cross_robot_coverage_2026-12-10](../evidence/c02_mrclam_cross_robot_coverage_2026-12-10.json) · [c02_real_dingo_intervals_2026-12-10](../evidence/c02_real_dingo_intervals_2026-12-10.json)

Prior fleet records include measured commissioning.

Validate clocks and extrinsics, obtain independent sequences and covariance outputs; assess coverage and sharpness.

## C03

Belief and Risk Planning · 40 source files · 5 flagged for review.

[c03_two_site_lidar_risk_2026-12-10](../evidence/c03_two_site_lidar_risk_2026-12-10.json)

Prior fleet records include measured commissioning, native mission observed, native mission wheel imu.

Acquire independent occupancy and hazard labels, validate frame/time calibration and evaluate safety separately.

## C04

Irreversibility and Returnability · 41 source files · 0 flagged for review.

[c01_c04_offline_intel_trials_2026-12-11](../evidence/c01_c04_offline_intel_trials_2026-12-11.json) · [c01_c04_offline_mit_trials_2026-12-11](../evidence/c01_c04_offline_mit_trials_2026-12-11.json) · [c01_c04_offline_summary_2026-12-11](../evidence/c01_c04_offline_summary_2026-12-11.json) · [c01_c04_source_and_contract_audit_2026-12-11](../evidence/c01_c04_source_and_contract_audit_2026-12-11.json) · [c01_c04_transfer_intel_trials_2026-12-11](../evidence/c01_c04_transfer_intel_trials_2026-12-11.json) · [c01_c04_transfer_mit_trials_2026-12-11](../evidence/c01_c04_transfer_mit_trials_2026-12-11.json) · [c01_c04_transfer_summary_2026-12-11](../evidence/c01_c04_transfer_summary_2026-12-11.json) · [c04_native_contract_tests_2026-12-11](../evidence/c04_native_contract_tests_2026-12-11.json) · [c04_real_recorded_changes_2026-12-10](../evidence/c04_real_recorded_changes_2026-12-10.json) · [c04_secondary_eligibility_audit_2026-12-11](../evidence/c04_secondary_eligibility_audit_2026-12-11.json) · [c04_two_site_returnability_2026-12-10](../evidence/c04_two_site_returnability_2026-12-10.json) · [c04_two_site_route_minimax_2026-12-11](../evidence/c04_two_site_route_minimax_2026-12-11.json)

Prior fleet records include measured commissioning, native mission observed, native mission wheel imu.

Compare verified recorded changes, independent map truth and controlled physical interventions; measure actual return success.

## C05

Safe-Mode Navigation · 37 source files · 8 flagged for review.

[c05_recorded_lidar_verified_2026-12-10](../evidence/c05_recorded_lidar_verified_2026-12-10.json) · [c05_two_site_lidar_supervisor_2026-12-10](../evidence/c05_two_site_lidar_supervisor_2026-12-10.json)

Prior fleet records include measured commissioning, lidar safety mission, gazebo rendered evidence.

Measure actual supervisor command/odometry stop latency with calibrated sensors and commissioned hardware.

## C06

Energy and Connectivity · 18 source files · 1 flagged for review.

[c06_four_day_mir100_rssi_2026-12-10](../evidence/c06_four_day_mir100_rssi_2026-12-10.json) · [c06_mir100_rssi_holdout_2026-12-10](../evidence/c06_mir100_rssi_holdout_2026-12-10.json)

Prior fleet records include measured commissioning.

Acquire synchronized current, voltage and wireless telemetry; compare joules and link availability.

## C07

Next-Best View · 6 source files · 2 flagged for review.

[c07_intel_recorded_novelty_2026-12-10](../evidence/c07_intel_recorded_novelty_2026-12-10.json) · [c07_two_site_recorded_novelty_2026-12-10](../evidence/c07_two_site_recorded_novelty_2026-12-10.json)

Prior fleet records include measured commissioning, native mission observed, native mission wheel imu.

Replay real partial scans and held-out observations; measure information gain, coverage and executed return.

## C08

Security IDS · 23 source files · 4 flagged for review.

[c08_c25_real_navbot25_2026-12-14](../evidence/c08_c25_real_navbot25_2026-12-14.json)

Prior fleet records include measured commissioning.

Acquire authorized isolated labeled fault traces; measure false alarms, detection delay and recovery.

## C09

Multi-Robot Navigation · 20 source files · 1 flagged for review.

[c09_c13_mrclam_alignment_excerpt_2026-12-14](../evidence/c09_c13_mrclam_alignment_excerpt_2026-12-14.json) · [c09_mrclam_proximity_forecast_2026-12-10](../evidence/c09_mrclam_proximity_forecast_2026-12-10.json) · [c09_mrclam_recorded_ranges_2026-12-10](../evidence/c09_mrclam_recorded_ranges_2026-12-10.json)

Prior fleet records include measured commissioning.

Acquire synchronized multi-robot poses and messages; evaluate collisions, deadlocks and coordination latency.

## C10

Human, Language, and Ethics · 39 source files · 4 flagged for review.

[c10_ewap_pedestrian_context_2026-12-10](../evidence/c10_ewap_pedestrian_context_2026-12-10.json) · [c10_navwareset_proximity_2026-12-10](../evidence/c10_navwareset_proximity_2026-12-10.json)

Prior fleet records include measured commissioning.

Use licensed or consented human-motion/instruction data, independent annotations and appropriate approval.

## C11

VLM Navigation Agent · 9 source files · 2 flagged for review.

[c11_r2r_annotation_context_2026-12-10](../evidence/c11_r2r_annotation_context_2026-12-10.json) · [c11_touchdown_text_baseline_2026-12-10](../evidence/c11_touchdown_text_baseline_2026-12-10.json)

Prior fleet records include measured commissioning, gazebo rendered evidence.

Acquire licensed RGB and goal labels; run identified VLM and report grounding and rejection accuracy.

## C12

Diffusion Occupancy · 7 source files · 2 flagged for review.

[c12_navwareset_conditional_diffusion_2026-12-10](../evidence/c12_navwareset_conditional_diffusion_2026-12-10.json)

Prior fleet records include measured commissioning.

Train actual diffusion model using recorded scans and independent later targets; retain checkpoints and calibration metrics.

## C13

Latent World Model · 6 source files · 0 flagged for review.

[c09_c13_mrclam_alignment_excerpt_2026-12-14](../evidence/c09_c13_mrclam_alignment_excerpt_2026-12-14.json) · [c13_mrclam_cross_robot_rollout_2026-12-10](../evidence/c13_mrclam_cross_robot_rollout_2026-12-10.json)

Prior fleet records include measured commissioning.

Train on recorded command-motion pairs and evaluate held-out sequences and rollout error by horizon.

## C14

Causal Risk Attribution · 8 source files · 3 flagged for review.

[c14_robonar_annotation_audit_2026-12-10](../evidence/c14_robonar_annotation_audit_2026-12-10.json)

Prior fleet records include measured commissioning.

Acquire documented interventions and independent outcome labels; state identification assumptions and test confounding.

## C15

Neuromorphic Sensing · 8 source files · 1 flagged for review.

[c15_davis_event_activity_2026-12-10](../evidence/c15_davis_event_activity_2026-12-10.json)

Prior fleet records include measured commissioning.

Acquire native events with timestamps and reference labels; measure latency and accuracy.

## C16

Federated Navigation Learning · 8 source files · 1 flagged for review.

[c16_mrclam_fedavg_robot_holdout_2026-12-10](../evidence/c16_mrclam_fedavg_robot_holdout_2026-12-10.json)

Prior fleet records include measured commissioning.

Acquire distinct client recordings; measure actual training updates, communication and held-out generalization.

## C17

Topological Semantic Maps · 7 source files · 1 flagged for review.

[matterport_connectivity](../contributions/17_topological_semantic_maps/results/matterport_connectivity.json)

Prior fleet records include measured commissioning.

Acquire RGB/depth, calibrated poses and independent semantic labels; evaluate graph edges and geometry.

## C18

Formal Safety Shields · 7 source files · 0 flagged for review.

[c18_mrclam_recorded_cbf_2026-12-14](../evidence/c18_mrclam_recorded_cbf_2026-12-14.json)

Prior fleet records include measured commissioning, lidar safety mission.

Measure dynamics, actuator bounds and disturbances; validate assumptions and feasibility in commissioned tests.

## C19

LLM Mission Planner · 4 source files · 0 flagged for review.

No matching report under the evidence naming convention.

Prior fleet records include measured commissioning.

Use real operator commands with independently reviewed labels and identified model; no direct actuation.

## C20

Multimodal Failure Explainer · 4 source files · 1 flagged for review.

[clarity](../experiments/recorded_pilots/clarity.json) · [c20_c22_real_dingo_training_2026-12-14](../evidence/c20_c22_real_dingo_training_2026-12-14.json) · [c20_uci_recorded_failure_2026-12-14](../evidence/c20_uci_recorded_failure_2026-12-14.json)

Prior fleet records include measured commissioning.

Use recorded failure logs with independent cause review; evaluate factual attribution and abstention.

## C21

PPO Navigation Agent · 5 source files · 0 flagged for review.

No matching report under the evidence naming convention.

Prior fleet records include measured commissioning.

Acquire real observation/action/reward trajectories; offline or commissioned physical RL with held-out episodes.

## C22

Curriculum RL · 6 source files · 2 flagged for review.

[c20_c22_real_dingo_training_2026-12-14](../evidence/c20_c22_real_dingo_training_2026-12-14.json)

Prior fleet records include measured commissioning.

Acquire real trajectories and task difficulty labels; compare matched training budgets and disjoint recordings.

## C23

Gaussian Splatting Mapper · 3 source files · 2 flagged for review.

[c23_c24_real_tum_training_2026-12-14](../evidence/c23_c24_real_tum_training_2026-12-14.json)

Prior fleet records include measured commissioning, gazebo rendered evidence.

Acquire licensed multiview RGB and poses; train actual 3DGS, retain checkpoint and evaluate held-out rendering/geometry.

## C24

NeRF Uncertainty · 3 source files · 1 flagged for review.

[c23_c24_real_tum_training_2026-12-14](../evidence/c23_c24_real_tum_training_2026-12-14.json)

Prior fleet records include measured commissioning.

Acquire calibrated multiview imagery; train actual NeRF and evaluate held-out uncertainty versus error.

## C25

Adversarial Attack Simulator · 3 source files · 0 flagged for review.

[c08_c25_real_navbot25_2026-12-14](../evidence/c08_c25_real_navbot25_2026-12-14.json)

Prior fleet records include measured commissioning.

Acquire authorized isolated recordings and evaluate detection and safe recovery; no external attacks.

## C26

Swarm Consensus · 3 source files · 0 flagged for review.

No matching report under the evidence naming convention.

Prior fleet records include measured commissioning.

Acquire real distributed message and robot traces; evaluate agreement, convergence and fault recovery.
