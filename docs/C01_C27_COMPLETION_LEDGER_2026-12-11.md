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
| C15 | 50,000 DAVIS events in a 170 ms excerpt, activity forecast only | Native SNN, independent sequences with depth/obstacle truth and hardware timing |
| C16 | Real MR.CLAM pose/odometry; emulated FedAvg | Distinct independent clients, native federated training and measured communications |
| C17 | New 13 building reference graphs, 1,226 vertices, 2,582 edges, 274 articulation vertices, 206 bridges | Independent calibrated RGB/depth and semantic labels; original mapper and navigation |
| C18 | New real-pose CBF residual calculation; 1,343 negative residuals at r=1m | Verified continuous dynamics, actuation bounds/disturbances, native shield intervention and safety outcomes |
| C19 | Hardened input rejection, no grounded live model evidence | Actual operator instructions and independent labels, named model execution; no actuation |
| C20 | Historical actual failure annotations available via C14, no validated multimodal attribution | Original synchronized failure logs/video, independent reviewed causal labels, actual explainer with abstention |
| C21 | Synthetic PPO training only, no real task success | Actual real navigation observation/action/reward episodes; use suitable offline RL comparator, actual PPO requires interactive on-policy environment |
| C22 | Synthetic curriculum training only, no held-out success | Real trajectories and difficulty labels, matched budgets, disjoint groups, actual curriculum evaluation |
| C23 | No verified real-image native 3DGS training | Licensed calibrated multiview RGB, GPU/native training, checkpoints and held-out rendering/geometry |
| C24 | No verified real-image native NeRF training | Licensed calibrated RGB/poses, native training and independent uncertainty coverage |
| C25 | Synthetic fault tests, no verified real incident replay | Authorized isolated actual labeled captures, defensive analysis/recovery only; no external attacks |
| C26 | New actual pose driven hypothetical Metropolis consensus; 1,488 timestamps | Actual messages, network topology and distributed agent convergence/fault recovery |
| C27 | New static reference graph deletion diagnostic, not history-conditioned recoverability proof | Validate theorem assumptions, history-conditioned action-triggered changes and independent physical safe return |

## Infrastructure and acquisition

Direct local DNS checks failed for Bonn, github.com, raw.githubusercontent.com and Zenodo. Local torch, NumPy and SciPy available; rosbags/rclpy absent. GitHub Actions #298 remains unresolved. Candidate primary datasets: [NAVBOT25](https://zenodo.org/records/18210878) for C08/C25, [RECON](https://rail.eecs.berkeley.edu/datasets/recon-navigation/) for C21/C22 (offline, not on-policy PPO), [SPARF dataset documentation](https://github.com/google-research/sparf) for C23/C24 real RGB/poses. These are acquisition candidates, not claimed executed. Human reviewer must verify license, provenance, independent splits, exact input hashes and relevant outcome definitions. No claim that these datasets close every gate.

Machine-readable: [completion ledger](c01_c27_completion_ledger_2026-12-11.json).
