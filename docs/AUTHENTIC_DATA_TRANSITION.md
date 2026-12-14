# Repository-wide authentic-data transition

[Bilingual contribution status / Δίγλωσση κατάσταση C01–C26](AUTHENTIC_CONTRIBUTION_INDEX.md)

The 2026-12-10 audit now documents every contribution's evidence and outstanding data acquisition in both languages; the individual READMEs and website research pages link to this status without changing the registered synthetic smoke evidence level.


Policy proposed 2026-12-10. Scientific evaluation and training must use genuine
recorded observations or newly collected physical measurements wherever data
are required. Never generate substitute observations when the source is missing.
Simulation, mathematical examples, and synthetic regression fixtures remain
separately labeled engineering controls and historical evidence, not acceptance
evidence for the authentic-data track. Do not delete historical negative results.

For each dataset retain source URI, license, byte hash, recording/sequence identity,
sensor and frame provenance, timestamps, split identity, actual command and source
revision. Reject missing modalities rather than manufacture labels, actions, energy,
radio quality, images, or outcomes. Train and evaluate on disjoint recordings/sites
when available; distinguish temporal holdout within one recording. Recorded
counterfactual outcomes must not be inferred as executed missions.

## Required data for every contribution

The table is an acquisition and evaluation plan, not a certificate of completion.
Existing workflows or reports are starting points; each requires verified current
execution and scope-specific evidence.

| ID | Authentic input required | Existing route or remaining acquisition |
|---|---|---|
| C01 | Measured occupancy maps, trained checkpoint provenance | LILocBench; independent maps and training groups |
| C02 | Recorded odometry, independent reference poses, uncertainty outputs | LILocBench bag and ground truth; new residual interval diagnostic; calibrated sensor covariance still missing |
| C03 | Recorded scans, observed occupancy and independently labeled hazards | Existing real-office risk workflow; observed risk labels still required |
| C04 | Actual topology changes and executed interventions | Existing real-office returnability workflow; recorded action-triggered closures not established |
| C05 | Recorded scans and actual supervisor stop traces | Existing recorded Dingo LiDAR workflow; physical stop timing required |
| C06 | Measured battery current/voltage and wireless telemetry | Dingo odometry is real but energy/link proxies not measurements |
| C07 | Recorded partial observations and observed frontiers | Existing real-office NBV workflow; executed acquisition/return required |
| C08 | Recorded normal observations and labeled authorized physical fault events | Existing recorded Dingo IDS workflow; isolated fault collection needed |
| C09 | Actual multi-robot messages, trajectories and conflicts | Acquire multi-robot recordings; no invented agents |
| C10 | Consented/licensed human-motion and instruction labels | Acquire appropriately annotated recordings; no invented participants |
| C11 | Licensed real RGB images and independent instruction/goal labels | Acquire actual images and run real VLM |
| C12 | Measured occupancy or scan sequences with independent target observations | Existing real-map denoiser; genuine temporal forecasting labels and diffusion training required |
| C13 | Recorded commands and motion | Existing real Dingo action dynamics workflow; independent recording holdout needed |
| C14 | Documented interventions and outcome labels | Acquire controlled intervention logs; no causal claims from correlations |
| C15 | Actual event-camera recordings | Acquire sensor-native events, not synthetic conversions |
| C16 | Real observations from distinct clients | Existing Dingo FedAvg workflow; independent physical clients and transport required |
| C17 | Real RGB/depth/semantic annotations and calibrated poses | Acquire annotated observations and validate topology |
| C18 | Measured robot dynamics and disturbances for assumptions | Formal proof is separate from data; validate bounds with hardware |
| C19 | Real operator commands and reviewed mission labels | Actual model inference with fail-closed validation; no direct actuation |
| C20 | Real recorded failures and independently reviewed causes | Use retained run evidence; no invented explanations |
| C21 | Recorded action/observation/reward trajectories or physical training | Synthetic PPO execution remains historical; offline/physical RL protocol needed |
| C22 | Real task demonstrations/trajectories and difficulty labels | Real-data matched-budget learning required; preserve negative synthetic comparison |
| C23 | Calibrated multiview real RGB and pose data | Actual 3DGS training; independent held-out views |
| C24 | Calibrated multiview real RGB and pose data | Actual NeRF training and uncertainty/error evaluation |
| C25 | Authorized isolated actual fault/security recordings | Physical or recorded defensive test data; no external attacks |
| C26 | Actual distributed message and robot traces | Acquire multi-agent observations and validate agreement |

No missing resource may be treated as passed. Physical trials, licensed data
access, computational budgets and appropriate participant consent remain separate
requirements. The prior smoke suite may be executed as software tests only;
it is not a scientific data substitute.
