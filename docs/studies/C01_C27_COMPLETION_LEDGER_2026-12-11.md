# C01–C27 completion ledger — 2026-12-11

Scope includes all 27 numbered contributions in repository, including C27 Recoverability Theory and canonical C07 next-best-view directory. Earlier inventory only covered C01–C26. **No contribution is marked fully accepted by this audit.** Current partial evidence is not erased; exact-head CI and contribution-specific missing measurements remain required. This is a new supplemental ledger, not replacement of historical evidence.

## Executed new diagnostics

- C07: 1,316 pinned preprocessed LiDAR scans; 132 later candidate groups, 630 eligible candidates, all groups with at least two eligible. Mean new cells first vs optimistic 29.56→77.37 Intel and 57.44→115.44 MIT; hindsight oracle 84.34/133.78. Distance-adjusted policy 41.22/56.61, not uniformly better. All candidates frozen prior map, all actual recorded scans assimilated after each group; no deployed NBV.
- C09/C18/C26: five complete MR.CLAM GT streams, 435,114 pose rows, 1,488 common eligible timestamps and 10 skipped, 14,880 pair samples. One-second center-distance MAE .041329→.008100 m for current vs velocity proxy; at 1 m 51→6 missed sampled alerts, 49→11 false alerts. Nearest numeric reference timestamps (within 50 ms), not certified synchronized live causality. C18 r=1 m 1,331 negative h and 1,343 negative barrier residuals, including 56 with nonnegative h; sampled model diagnostic only. C26 hypothetical graph radii 1/2/5 m connected in 0/354/1,413 of 1,488 snapshots; mean max centroid deviation after 20 Metropolis iterations 2.8267/2.3519/.2502 m versus 2.8477 m initially. Component means preserved within 1.4e-15 m. No actual messaging, movement or physical convergence.
- C17/C27: 13 pinned Matterport reference graphs, exact prior baseline replay; 1,226 vertex and 2,582 edge deletion diagnostics; 274 articulation vertices and 206 bridges. Worst single-edge deletion disconnects 4,900 previously connected unordered pairs. Hypothetical static removal, not observed intervention or semantic recognition. C27 dynamic history-conditioned theorem not validated by static graph.
- All new computations actually executed as JS functions in connector runtime; source Git blob metadata verified; standalone CLI and full native/ROS CI not run. No raw-data redistribution, no physical trials. Reused previously inspected datasets, no independent confirmatory holdout.

## Contribution-specific acceptance gates

| Contribution | Available evidence | Required to close |
|---|---|---|
| C01 | Actual real-map search and native model replay; shared native runner prepared | Native independent LILocBench replay, source identity/terms, efficiency and synchronized integration |
| C02 | MR.CLAM real pose data; Dingo nominal 95% coverage 39.77% | Native independent pose coverage and validated frames/clocks; recalibration with true synchronized data |
| C03 | Actual real LiDAR map CVaR and exact finite graph certificates | Independent risk/occupancy truth; native full shared-data replay and physical outcomes |
| C04 | Official recorded scene changes, exact graph contract tests, integrated offline proxy | Original common ROS bag replay; independently measured dynamic return and interventions |
| C05 | 1,316 scans and 26,320 recorded-time supervisor outputs; native historical Dingo replay | Native full-rate sensor-clock/bag-clock replay; independently measured stop latency, braking and footprint |
| C06 | 69,138 received packets; four chronological radio-date evaluation groups | Measured synchronized electrical joules, radio TX/RX denominators, native resource planner |
| C07 | New 132 recorded candidate blocks, 630 eligible candidates on frozen prior graph | Independent actual NBV acquisition with pose and footprint/return validation; entropy or coverage under deployed policy |
| C08 | Historical benign Dingo and injected-fault software checks; NAVBOT25 parser prepared | Official complete labeled capture bytes, capture-disjoint evaluation, native defensive detection/recovery |
| C09 | New 1,488 eligible multi-robot timestamps, 14,880 pair comparisons | Independent synchronized actual communications, deployed coordination, collision/deadlock outcomes |
| C10 | Actual NavWareSet human/robot positions and geometric prediction | Independent consented/licensed data with social comfort and instruction labels; original ethical/language planner |
| C11 | Actual Touchdown instruction and annotation data; no RGB inference | Licensed matched images and labels, original VLM inference, grounded task success |
| C12 | Actual human-center occupancy data, exploratory learned diffusion diagnostic | Native occupancy diffusion training with independent map targets and calibrated uncertainty |
| C13 | Actual MR.CLAM and recorded Dingo motion; prior residual rollout diagnostic | Native latent dynamics/RSSM, held-out independent sessions with commands and uncertainty |
| C14 | Actual robot failure annotations; observational association only | Identified interventions, verified causal assumptions and independent outcome labels |
| C15 | 50,000 real DAVIS events; explicit event-driven LIF plus learned readout, four horizons; Markov Brier better at every horizon | Native trained C15 SNN, independent event sequences with depth/obstacle truth and hardware timing |
| C16 | Real MR.CLAM pose/odometry; emulated FedAvg | Distinct independent clients, native federated training and measured communications |
| C17 | New 13 building reference graphs, 1,226 vertices, 2,582 edges, 274 articulation vertices, 206 bridges | Independent calibrated RGB/depth and semantic labels; original mapper and navigation |
| C18 | New real-pose CBF residual calculation; 1,343 negative residuals at r=1m | Verified continuous dynamics, actuation bounds/disturbances, native shield intervention and safety outcomes |
| C19 | 569 SCOUT annotated dialogue utterances, 13 participant-ID prefix groups; NB 96.84% root-command accuracy and 95.77% oracle-gated simple action accuracy. One-pass GPT-6.2 blind-label subset 58/60 command and 19/20 simple action end-to-end | Independent full ordered mission and waypoint grounding, real scene map constraints, actual C19 planner integration and identified reproducible model execution; no actuation |
| C20 | 463 actual UCI robot wrench examples in five separate tasks; 251 unique sequences, 162 shared across tasks; 461 eligible, 2 conflicting labels excluded. Force-only 3NN accuracy 55.32–97.44%; selective abstention evaluated | Independent synchronized navigation failure logs and reviewed cause labels; native multimodal explainer factual attribution and abstention; wrench classifier is not causal explanation |
| C21 | Synthetic PPO training only, no real task success | Actual real navigation observation/action/reward episodes; use suitable offline RL comparator, actual PPO requires interactive on-policy environment |
| C22 | Synthetic curriculum training only, no held-out success | Real trajectories and difficulty labels, matched budgets, disjoint groups, actual curriculum evaluation |
| C23 | No verified real-image native 3DGS training | Licensed calibrated multiview RGB, GPU/native training, checkpoints and held-out rendering/geometry |
| C24 | No verified real-image native NeRF training | Licensed calibrated RGB/poses, native training and independent uncertainty coverage |
| C25 | Synthetic fault tests, no verified real incident replay | Authorized isolated actual labeled captures, defensive analysis/recovery only; no external attacks |
| C26 | New actual pose driven hypothetical Metropolis consensus; 1,488 timestamps | Actual messages, network topology and distributed agent convergence/fault recovery |
| C27 | New static reference graph deletion diagnostic, not history-conditioned recoverability proof | Validate theorem assumptions, history-conditioned action-triggered changes and independent physical safe return |

## Infrastructure and acquisition

Direct local DNS checks failed for Bonn, github.com, raw.githubusercontent.com and Zenodo. Local torch, NumPy and SciPy available; rosbags/rclpy absent. GitHub Actions #298 remains unresolved. Candidate primary datasets: [NAVBOT25](https://zenodo.org/records/18210878) for C08/C25, [RECON](https://rail.eecs.berkeley.edu/datasets/recon-navigation/) for C21/C22 (offline, not on-policy PPO), [SPARF dataset documentation](https://github.com/google-research/sparf) for C23/C24 real RGB/poses. These are acquisition candidates, not claimed executed. Human reviewer must verify license, provenance, independent splits, exact input hashes and relevant outcome definitions. No claim that these datasets close every gate.

Machine-readable: [completion ledger](../c01_c27_completion_ledger_2026-12-11.json).

## Additional executed follow-up

- C15: [LIF evaluation](../../evidence/c15_davis_lif_2026-12-11.json), prior DAVIS archive exact match, 50,000 real events and 66,528 cell-window evaluations across four overlapping window sizes. Markov beats LIF Brier at every horizon; not trained native SNN or physical latency.
- C19: [SCOUT full text baselines](../../evidence/c19_scout_dialogue_2026-12-11.json), 569 utterances, 13 participant-prefix groups, 196 root commands of which 189 have one of four direct predicates. [Frozen GPT-6.2 predictions](../../evidence/c19_scout_gpt62_frozen_predictions_2026-12-11.json) and [blind-label scoring](../../evidence/c19_scout_gpt62_blind_results_2026-12-11.json), 60 fixed examples, 58/60 binary and 19/20 end-to-end simple action. One false command, one missed command; no composite commands in subset. Model pretraining exposure unknown, chat inference not independently reproducible API or native C19 planner. Dataset is mixed physical/simulated human-robot dialogue, CC0.
- C20: [wrench diagnosis](../../evidence/c20_wrench_diagnosis_2026-12-11.json), 463 measured examples, 251 unique sequences, 162 shared across tasks; 2 contradictory-label rows excluded, all remaining within-task duplicates grouped. Force-only 3NN accuracy 55.32–97.44%; no causal or multimodal navigation explanation.
- C08/C25: ROSIDS23 is a documented real laboratory capture source (DOI 10.1016/j.dib.2023.109662). NAVBOT25 mirror file located at 100,616,844 bytes, not retrieved; complete capture provenance is not established, do not split arbitrary rows or claim actual detection. C21/C22 require appropriate real observation/action/reward trajectories; C23/C24 require licensed calibrated images and model training. No new raw bytes from those sources. DNS still fails for Bonn, Zenodo, GitHub raw and Hugging Face. Local focused acquisition/contract tests repeated: 12 passed in 0.24 s, not full CI. No native ROS or physical experiment.
