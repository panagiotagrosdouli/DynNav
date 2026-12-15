# Real-data execution ledger — 2026-12-15

All 28 contributions have a successful scoped execution using real-data inputs.
This is a run-level inventory, **not** a claim of full real-world validation,
independent datasets for every track, or physical DynNav trials. Several
workflows use proxy targets, synthetic transformations, or hypothetical causal
models alongside authentic inputs. Shared run IDs are intentionally repeated.
The whole-programme PR [#442](https://github.com/panagiotagrosdouli/DynNav/pull/442) passed 33/33
workflows at head `40c4e988401ec4b7a24b8358c8c125fdd62d2526`. C03 [#443](https://github.com/panagiotagrosdouli/DynNav/pull/443)
passed 9/9. Scope and remaining gaps are retained from the real-data register.
Only the four marked archives were independently downloaded and inspected for
the exact runs listed here; the other rows assert workflow success only.

| ID | Successful run | Scoped evaluation | Archive independently inspected |
|---|---|---|---|
| C00 | [49394147471](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49394147471) | observational history prediction; original planner not executed | Yes |
| C01 | [49397310407](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49397310407) | frozen production C++ A* on third published derived map | Yes |
| C02 | [49477155148](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155148) | relative displacement interval session holdout | Yes |
| C03 | [49477501636](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477501636) | paired route scores against later scan observations | Yes |
| C04 | [49477155302](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155302) | recorded scene topology comparison | Not in this ledger review |
| C05 | [49477155058](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155058) | full-rate recorded LiDAR safety diagnostics | Not in this ledger review |
| C06 | [49477155195](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155195) | cross-day recorded RSSI prediction | Not in this ledger review |
| C07 | [49477154940](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477154940) | recorded LiDAR novelty | Not in this ledger review |
| C08 | [49477155132](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155132) | offline defensive labeled flow evaluation | Not in this ledger review |
| C09 | [49477155115](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155115) | recorded MR.CLAM ranges | Not in this ledger review |
| C10 | [49477155260](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155260) | recorded pedestrian context | Not in this ledger review |
| C11 | [49477155172](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155172) | frozen CLIP real photos, recognition only | Not in this ledger review |
| C12 | [49477155054](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155054) | diffusion denoising with real-map geometry and synthetic corruption | Not in this ledger review |
| C13 | [49477154812](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477154812) | recorded action-conditioned dynamics training | Not in this ledger review |
| C14 | [49477155231](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155231) | real odometry context with hypothetical SCM | Not in this ledger review |
| C15 | [49477155128](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155128) | native DAVIS event audit | Not in this ledger review |
| C16 | [49477154953](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477154953) | offline cross-session FedAvg | Not in this ledger review |
| C17 | [49477154822](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477154822) | exact static connectivity on real office map | Not in this ledger review |
| C18 | [49477154893](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477154893) | native recorded pose diagnostic, no actuator validation | Not in this ledger review |
| C19 | [49477154893](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477154893) | Qwen/R2R generation, text only | Not in this ledger review |
| C20 | [49477155084](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155084) | offline Dingo recorded failure proxy | Not in this ledger review |
| C21 | [49477155084](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155084) | offline Dingo imitation, not physical RL | Not in this ledger review |
| C22 | [49477155084](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155084) | offline Dingo curriculum, no superiority established | Not in this ledger review |
| C23 | [49477155248](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155248) | real RGB-D mapping/field training, limited scenes | Not in this ledger review |
| C24 | [49477155248](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155248) | real RGB-D field training, limited scenes | Not in this ledger review |
| C25 | [49477155132](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155132) | offline defensive labeled flow evaluation | Not in this ledger review |
| C26 | [49477154893](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477154893) | native recorded MR.CLAM pose diagnostic, no consensus actuation | Not in this ledger review |
| C27 | [49477155172](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49477155172) | two-session observed revisit logistic pilot, sparse positives | Not in this ledger review |

See [machine-readable ledger](REAL_DATA_REPLAY_2026-12-15.json) for source
names, historical reports and open scientific gates. The C04 new temporal
protocol is separately under review in [#444](https://github.com/panagiotagrosdouli/DynNav/pull/444).
No dataset or algorithm superiority claim follows from workflow success.
