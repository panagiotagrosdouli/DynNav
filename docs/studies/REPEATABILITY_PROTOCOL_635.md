# ROS2/Nav2 repeatability pilot

Status: proposed protocol; no new experimental results. Tracking: #635.

## Design
For C01, C03, C04 and C07, target 30 independent simulator restarts per applicable policy pair. This is a feasibility pilot, not a powered confirmatory study. Freeze the source SHA, container digest, map, initial pose, goal, timeout, policy configuration and seed schedule before execution. Match exogenous random inputs across policies; action-dependent hazards may differ. Alternate policy order across pairs. Do not invent a comparator for scenarios without one.

## Attempt ledger
Store one record per attempt, including failed startup and retry attempts. Required fields: scenario, pair_id, policy, seed, attempt_id, retry_of, source_sha, environment_digest, map_id, config_digest, startup_status, mission_status, termination_reason, elapsed_s, raw_log_path. Record path_length_m, final_goal_error_m, predicted_safe_set_connectivity and physical_return_completed only where measured; otherwise use null. Never substitute predicted connectivity for physical return.

## Analysis
Report readiness rate over all attempts, mission success over all initial attempts, and conditional mission success among ready attempts. Report retries separately. For applicable paired policies report discordant outcome counts and paired risk difference with uncertainty intervals; report missing pairs and reasons. Use pair-level resampling for continuous paired differences, not individual trajectory samples. Treat pilot comparisons as exploratory. Freeze primary endpoint, effect size of interest and sample-size justification before a confirmatory study.

## Release gate
Archive the ledger, raw logs, seed manifest, frozen configurations and analysis code with source SHA and digests. Report negative results and failures. No claim of physical robot efficacy, universal superiority or repeatability until corresponding evidence exists.
