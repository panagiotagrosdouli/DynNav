# Repository-wide authentic-data audit — 2026-12-10

Pinned main `1f5b6498ecbad8ad5037e2cf2a35f9d1458dbddf`. Inspected recursive repository tree (3060 entries, not truncated), all 26 registered contribution statuses and C27 theoretical track, recent merged PR descriptions. This is not a line-by-line code audit or a full execution of every module. Existing synthetic experiments remain explicitly historical controls. The 15 recent merged diagnostics are distinct from original module validation; CI and raw-data terms remain incomplete. C17 new cross-building experiment was executed in isolated JavaScript; standalone replay not independently run. C18 has a new executed MR.CLAM empirical motion-envelope diagnostic (7,351 windows; held-out violations of training sample maxima), but physical shield validation remains pending. C08 and C19–C26 still need authentic claim-specific acquisition/validation. C27 mathematical results retain their separate evidence category.

| ID | Current authentic-data status | Evidence / next gate |
|---|---|---|
| C01 | recorded_data_diagnostic_retained | [PR #309](https://github.com/panagiotagrosdouli/DynNav/pull/309); Train on independently sourced real maps; evaluate disjoint sites, cost optimality, expansions and latency. |
| C02 | recorded_data_diagnostic_retained | [PR #310](https://github.com/panagiotagrosdouli/DynNav/pull/310); Validate clocks and extrinsics, obtain independent sequences and covariance outputs; assess coverage and sharpness. |
| C03 | recorded_data_diagnostic_retained | [PR #311](https://github.com/panagiotagrosdouli/DynNav/pull/311); Acquire independent occupancy and hazard labels, validate frame/time calibration and evaluate safety separately. |
| C04 | recorded_data_diagnostic_retained | [PR #312](https://github.com/panagiotagrosdouli/DynNav/pull/312); Compare verified recorded changes, independent map truth and controlled physical interventions; measure actual return success. |
| C05 | recorded_data_diagnostic_retained | [PR #313](https://github.com/panagiotagrosdouli/DynNav/pull/313); Measure actual supervisor command/odometry stop latency with calibrated sensors and commissioned hardware. |
| C06 | recorded_data_diagnostic_retained | [PR #314](https://github.com/panagiotagrosdouli/DynNav/pull/314); Acquire synchronized current, voltage and wireless telemetry; compare joules and link availability. |
| C07 | recorded_data_diagnostic_retained | [PR #315](https://github.com/panagiotagrosdouli/DynNav/pull/315); Replay real partial scans and held-out observations; measure information gain, coverage and executed return. |
| C08 | acquisition_required | Acquire authorized isolated labeled fault traces; measure false alarms, detection delay and recovery. |
| C09 | recorded_data_diagnostic_retained | [PR #316](https://github.com/panagiotagrosdouli/DynNav/pull/316); Acquire synchronized multi-robot poses and messages; evaluate collisions, deadlocks and coordination latency. |
| C10 | recorded_data_diagnostic_retained | [PR #317](https://github.com/panagiotagrosdouli/DynNav/pull/317); Use licensed or consented human-motion/instruction data, independent annotations and appropriate approval. |
| C11 | recorded_data_diagnostic_retained | [PR #318](https://github.com/panagiotagrosdouli/DynNav/pull/318); Acquire licensed RGB and goal labels; run identified VLM and report grounding and rejection accuracy. |
| C12 | recorded_data_diagnostic_retained | [PR #319](https://github.com/panagiotagrosdouli/DynNav/pull/319); Train actual diffusion model using recorded scans and independent later targets; retain checkpoints and calibration metrics. |
| C13 | recorded_data_diagnostic_retained | [PR #320](https://github.com/panagiotagrosdouli/DynNav/pull/320); Train on recorded command-motion pairs and evaluate held-out sequences and rollout error by horizon. |
| C14 | recorded_data_diagnostic_retained | [PR #321](https://github.com/panagiotagrosdouli/DynNav/pull/321); Acquire documented interventions and independent outcome labels; state identification assumptions and test confounding. |
| C15 | recorded_data_diagnostic_retained | [PR #322](https://github.com/panagiotagrosdouli/DynNav/pull/322); Acquire native events with timestamps and reference labels; measure latency and accuracy. |
| C16 | recorded_data_diagnostic_retained | [PR #323](https://github.com/panagiotagrosdouli/DynNav/pull/323); Acquire distinct client recordings; measure actual training updates, communication and held-out generalization. |
| C17 | new_recorded_geometry_diagnostic | [new geometry evidence](../contributions/17_topological_semantic_maps/MATTERPORT_CONNECTIVITY_EVIDENCE.md); Acquire RGB/depth, calibrated poses and independent semantic labels; evaluate graph edges and geometry. |
| C18 | new_recorded_motion_envelope_diagnostic | [new motion evidence](../contributions/18_formal_safety_shields/MRCLAM_EMPIRICAL_ENVELOPE_EVIDENCE.md);  Measure dynamics, actuator bounds and disturbances; validate assumptions and feasibility in commissioned tests. |
| C19 | required_authentic_validation_not_established | Use real operator commands with independently reviewed labels and identified model; no direct actuation. |
| C20 | required_authentic_validation_not_established | Use recorded failure logs with independent cause review; evaluate factual attribution and abstention. |
| C21 | required_authentic_validation_not_established | Acquire real observation/action/reward trajectories; offline or commissioned physical RL with held-out episodes. |
| C22 | required_authentic_validation_not_established | Acquire real trajectories and task difficulty labels; compare matched training budgets and disjoint recordings. |
| C23 | required_authentic_validation_not_established | Acquire licensed multiview RGB and poses; train actual 3DGS, retain checkpoint and evaluate held-out rendering/geometry. |
| C24 | required_authentic_validation_not_established | Acquire calibrated multiview imagery; train actual NeRF and evaluate held-out uncertainty versus error. |
| C25 | required_authentic_validation_not_established | Acquire authorized isolated recordings and evaluate detection and safe recovery; no external attacks. |
| C26 | required_authentic_validation_not_established | Acquire real distributed message and robot traces; evaluate agreement, convergence and fault recovery. |
| C27 | theory_separate_from_empirical_validation | Retain proof and controlled falsification; acquire action-triggered closure and return outcomes. |

## Evidence acceptance

A dataset citation alone is not data acquisition. Store source revision, exact file identity, license and modality, sensor provenance, evaluation split, executable command and numerical report. Do not generate substitutes or present offline inference as physical intervention. Keep mathematical proof, simulated controls, recorded data and physical execution distinct. Native GitHub Actions remains blocked per [issue #298](https://github.com/panagiotagrosdouli/DynNav/issues/298); no test bypass or billing changes.

## Documentation coverage

Updated all 54 English/Greek READMEs for C01–C27, preserving earlier evidence. C17 geometry and C18 motion diagnostics were executed; no module-wide replacement or full CI run is claimed. Robot@Home, NAVBOT25 and Dryad swarm datasets are acquisition candidates, not newly executed here.
