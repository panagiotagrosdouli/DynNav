# Whole-repository DynNav audit — 2026-12-14

Immutable inspected main: [364683a](https://github.com/panagiotagrosdouli/DynNav/tree/364683a1a5acef39e3f17cbc11be8af109c9f8f5).
Scope: complete recursive Git tree (not truncated), **3,671 tracked files,
485 directory entries, 87,020,266 tracked blob bytes, 113 workflows, nine ROS 2
packages**. Selective reading of core code/docs, evidence index, and actual CI
job logs. This is not a line-by-line security audit, execution of all files,
or a claim of publication or fabrication readiness. The [machine-readable
inventory](FULL_DYNNAV_AUDIT_2026-12-14.json) preserves exact counts and run IDs.

## A. Canonical C00 research and publication

The core claim is history-conditioned safe-return planning under action-triggered
topology hazards. The augmented state is standard Markovization; the contribution
is the specific information-loss mechanism, exact oracle, controlled evidence
and approximation boundary, not a first-ever history-aware planner.
[Core](../../CORE_CONTRIBUTION.md) · [claim matrix](../../CLAIM_EVIDENCE_MATRIX.md) ·
[manuscript](../../paper/dynnav_r/main.tex) · [evidence manifest](../../paper/dynnav_r/evidence_manifest.json).

- Retained controlled phase-boundary test: 75/75 predicted route switches.
  Repeated-module paired execution supports the synthetic mechanism; hard return
  constraints can match the history objective. Joint cuts can invalidate the cut approximation.
- G1–G5: dependence ambiguity is the primary extension; G2 calibrated belief
  has misspecification failures; G3 policy-dependent data lockout remains open;
  G4 causal identification depends on intervention assumptions; G5 exact
  compression has modest early-goal A* gains. [Frozen-study review](../../POST_FULL_STUDY_FINDINGS_G1_G5.md).
- V4 O2: retained 96 scenarios, seven methods, 168,000 rows, scenario-level
  intervals; belief vs fixed marginal reduced operational failure by 8.679 pp
  (95% interval -12.388 to -5.267), but no operational superiority over prior-only
  or detector-as-truth. [Post-outcome review](../../V4_HELDOUT_O2_POSTOUTCOME_REVIEW.md).
- Native C++ history/Nav2 integration is separate from the C01 ERGO plugin.
  Gazebo integration does not establish stable comparative efficacy or physical safety.
- Release gate: frozen main tag, full CI, bibliography and number-to-manifest
  review, paper compilation, and explicit release boundary; no submission
  readiness claim. [Publication readiness](../../PUBLICATION_READINESS.md).

## B. All contribution tracks: evidence and remaining gates

The dataset programme is the source of the following retained-evidence
descriptions (not a newly repeated dataset audit). Existing registry categories
are historical maturity labels; they should not erase later actual data replay,
nor should a replay automatically promote a contribution to validated autonomy.
The C01–C26 dedicated simulation run
[49356219608](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49356219608) passed base
readiness for all 26: 22 base-only jobs passed, four mission jobs failed after
readiness and before motion. The later 1080-ray run
[49357881361](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49357881361) had three
completed base-stack successes (C02/C05/C06) when inspected; other jobs pending.

| ID | Tracked files | Existing evidence/evaluation | Next scientific gate |
|---|---:|---|---|
| C01 | 293 | [LILocBench + IntelX](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/) — Real maps and recorded bags; learned tie-break vs Dijkstra/A*/ALT; train/test swapped by site. | C01 cross-site training rerun in new dataset-program workflow; two known sites, no external-site confirmation. |
| C02 | 116 | [MR.CLAM + LILocBench/Dingo](https://asrl.utias.utoronto.ca/datasets/mrclam/) — Recorded pose/odometry; fit and evaluate calibration; coverage, NLL, sharpness. | Clock/extrinsic alignment and independent covariance labels; simulator calibration worsened. |
| C03 | 93 | [LILocBench/Dingo LiDAR + occupancy](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/) — Replay observed ranges with native risk/belief planner; route and risk scores. | Independent dynamic obstacle/hazard labels, safety ground truth absent. |
| C04 | 90 | [LILocBench scene changes + IntelX](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/) — Actual recorded changes; native returnability paths and minimax comparisons. | No controlled action-triggered closure labels or actual physical return trials. |
| C05 | 103 | [LILocBench Dingo full-rate LiDAR](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/) — Evaluate 2400 actual scans with safe-mode controller; retain all states and missing-sector cases. | Physical stop latency and interventions absent. |
| C06 | 58 | [MiR100 multimodal RSSI + Dingo motion](https://github.com/GiovanniPettorru/multimodal-RSSI-localization-dataset) — Cross-day RSSI prediction; separate recorded resource-motion proxy. | Energy and radio are not jointly measured; synchronized current/voltage needed. |
| C07 | 30 | [LILocBench + IntelX LiDAR novelty](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/) — Replay partial and later recorded observations, score novelty. | Executed NBV on live unknown map with return not established. |
| C08 | 74 | [NAVBOT25 + Dingo odometry](https://zenodo.org/records/18210878) — Offline defensive alarms, actual labeled flows and separately declared counterfactual faults. | Capture/session-disjoint labels and live defensive recovery missing. |
| C09 | 44 | [UTIAS MR.CLAM](https://asrl.utias.utoronto.ca/datasets/mrclam/) — Recorded robot ranges, chronology split; proximity prediction and independent replay. | No deployed multi-robot coordination or collision ground truth. |
| C10 | 58 | [EWAP + NavWareSet](https://anr-navware.github.io/navwareset/) — Recorded pedestrian trajectories/context; evaluate proximity and ethical policy separately. | Independent consented human-interaction policy and ethical annotations needed. |
| C11 | 30 | [R2R annotations; licensed RGB required](https://bringmeaspoon.org/) — Replay actual human language annotations; prior separate CLIP marker pilot on simulated RGB. | R2R text is not VLM input; licensed paired images and visual goal truth required. |
| C12 | 21 | [LILocBench map + NavWareSet / recorded scans](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/) — Fit actual denoiser on office geometry; compare recorded sparse occupancy prediction to persistence. | Temporal dynamic occupancy targets and independent sessions missing; geometry-only training is limited. |
| C13 | 20 | [Dingo dynamics + MR.CLAM](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/) — Actual recorded action-conditioned dynamics training and held-out rollout comparison. | Independent longer-horizon stochastic world-model validation missing. |
| C14 | 24 | [Dingo odometry + RoboNar candidate](https://huggingface.co/datasets/robonar/robonar) — Real motion context with explicitly hypothetical SCM contrasts. | Real interventions and independent causal labels absent. |
| C15 | 24 | [DAVIS native event sample](https://rpg.ifi.uzh.ch/davis_data.html) — Decode native asynchronous event timestamps and activity; compare separate simulator benchmark. | Native event-based control and labeled latency/accuracy still needed. |
| C16 | 24 | [Dingo four sessions + MR.CLAM](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/) — FedAvg fit on three sessions, evaluate fourth; cross-robot diagnostic separate. | Physical distributed client network/privacy and independent site absent. |
| C17 | 31 | [LILocBench office; Matterport connectivity](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/) — Build topology from actual occupancy, validate route integrity; semantic labels separate. | Calibrated RGB-D and independent semantic labels needed; stub labels not visual grounding. |
| C18 | 23 | [MR.CLAM groundtruth + Dingo/LiDAR](https://asrl.utias.utoronto.ca/datasets/mrclam/) — Recorded instantaneous point-velocity CBF diagnostic; new original Python replay requested. | Physical dynamics, obstacle velocity and actuator bounds not established. |
| C19 | 19 | [R2R human route instructions](https://bringmeaspoon.org/) — New actual 783-query paraphrase retrieval on 11 unseen buildings; additional bounded Qwen generation job. | Text-only known catalog; no image/metric waypoint grounding or deployed LLM. |
| C20 | 18 | [Dingo + UCI execution failures; RoboNar candidate](https://doi.org/10.24432/C5M89N) — Actual recorded command-motion discrepancies and labeled manipulation episodes; separate simulator failure capture. | No independently reviewed multimodal navigation causal labels; manipulation domain differs. |
| C21 | 18 | [Dingo offline trajectories; live Gazebo rollout](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/) — Offline supervised comparison and separate actual on-policy simulation PPO, not offline PPO. | Both prior live policies failed all three evaluation episodes; real offline RL/reward data needed. |
| C22 | 19 | [Dingo offline trajectories; curriculum rollout](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/) — Matched-budget supervised curriculum and separate on-policy simulation scheduling. | No measured advantage; independent difficulty labels and resets needed. |
| C23 | 18 | [TUM RGB-D freiburg1_xyz](https://cvg.cit.tum.de/data/datasets/rgbd-dataset) — Native incremental Gaussian geometry, held-out frames; separate learned simulated RGB-D splats. | Production differentiable multi-view 3DGS and independent scene tests not established. |
| C24 | 16 | [TUM RGB-D freiburg1_xyz](https://cvg.cit.tum.de/data/datasets/rgbd-dataset) — Actual depth-supervised volumetric field training, held-out color/depth; dropout uncertainty diagnostic. | No calibration guarantee or online NeRF SLAM; independent scenes required. |
| C25 | 16 | [NAVBOT25](https://zenodo.org/records/18210878) — Offline defensive detection with source checksum; no external traffic generation. | Recall limited, capture split not independently documented, no live mitigation. |
| C26 | 17 | [MR.CLAM five robot pose streams](https://asrl.utias.utoronto.ca/datasets/mrclam/) — New genuine group-motion prediction diagnostic; compare mean vs median/MAD; native algorithm scalar replay requested. | Natural heterogeneity is not fault labels; network consensus and independently labeled faults absent. |
| C27 | 2 | [MR.CLAM five robot pose streams](https://asrl.utias.utoronto.ca/datasets/mrclam/) — New observed-return logistic pilot, disjoint robot identities, actual later observations. | Held-out zero positive returns; no meaningful positive-class validation, causal closure labels or theory proof. |

Full evidence links: [dataset execution programme](../DATASET_EXECUTION_PROGRAM.md).
C27 is theory, not a separate robot; its observed-return pilot has no positive
held-out returns. Do not equate any contribution with a peer-reviewed paper.

## C. Engineering and product surfaces

| Area | Canonical/observed path | Current audit decision |
|---|---|---|
| Python scientific core | [dynnav](../../dynnav/) | preserve canonical imports and evidence semantics; general CI passed at PR 429 head, not this exact main |
| ROS 2 | [ros2_ws/src](../../ros2_ws/src/) | nine packages; separate core planner, ERGO, resource/NBV/multi-agent packages and adapters; validate each against actual sensor contracts |
| Dedicated simulation | [scripts/dedicated_robot](../../scripts/dedicated_robot/) | 26 SDF/URDF-derived models; baseline commissioning is not algorithm integration; four full mission gates remain open |
| Mechanical | [robots/mechanical](../../robots/mechanical/) | preliminary CadQuery STEP/STL round-trip passed all 26; hardware envelopes not release drawings |
| Electrical | [PR 432](https://github.com/panagiotagrosdouli/DynNav/pull/432) | analytic sizing job passed; separate pending PR at snapshot; not schematic, firmware or physical prototype |
| Dataset assets | [evidence](../../evidence/), [results](../../results/), [datasets](../../datasets/) | preserve checksums, license, split identity, actual vs synthetic distinction; not all data can be redistributed |
| Experiment orchestration | [scripts](../../scripts/), [configs](../../configs/), [tests](../../tests/) | freeze before outcomes; retain failures; no outcome-based exclusions |
| API | [apps/api](../../apps/api/), [dynnav/researcher](../../dynnav/researcher/) | FastAPI runtime must be independently started and tested; static site does not provide API |
| Researcher frontend | [apps/web](../../apps/web/) | Next.js build passed on PR 429; exercise browser-to-API workflows separately |
| Public site | [website](../../website/) | build passed; synchronize evidence and claim wording with immutable manifest |
| Other interfaces | [app](../../app/), [vercel_app](../../vercel_app/) | Streamlit and separate Vercel surface; avoid claiming all are deployed or interchangeable |
| Security | [SECURITY.md](../../SECURITY.md), C08/C25 | defensive controlled/offline testing, dependency and provenance review; no unauthorized external tests |
| Legacy | [core](../../core/), [modules](../../modules/), [nav_research](../../nav_research/), split C07 paths | preserve until import graph and call-site/regression checks establish safe migration |
| Publication | [paper](../../paper/), [pdfs](../../pdfs/) | verify manuscript build and exact numerical provenance; historical artifacts remain scoped |

## D. Concrete CI failures found and repaired in this audit PR

Three recorded-data ROS 2 jobs failed at git rev-parse, before dataset replay,
because Git rejected the container checkout ownership (exit 128). C07 and C09
had already passed eight local core tests each. C06's separate native resource
audit passed.

| Job | Actual failing run | Fix |
|---|---|---|
| C06 RSSI | [49356220970](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49356220970/job/151890632545) | command-local safe.directory for the exact checkout |
| C07 frontier | [49356221233](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49356221233/job/151890632519) | same |
| C09 proximity | [49356219427](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49356219427/job/151890628030) | same |

No broad safe.directory wildcard, no bypass of dataset checks, and no new PASS
claim until the updated jobs complete. Old PR #213 and #240 are broad conflicting
historical changes; compare individual diffs against current main rather than force merge.

## E. Prioritized completion programme

1. **P0 evidence/release:** maintain exact-source CI status; reconcile stale STATUS.yaml
   and registry documentation without rewriting historical claims; rerun C06/C07/C09
   replays; independently verify the full dedicated matrix and MCAPs; pin toolchains.
2. **P1 central C00:** confirm frozen paper tables/bibliography and compile; preserve
   negative results; pre-register new correlation, delayed observation and
   calibration tests before collecting outcomes; separate publication freeze from fleet work.
3. **P1 robotics:** close C01/C03/C04/C07 observed-free-map mission gates without
   lowering clearance or treating unknown as free; integrate appropriate adapters
   for remaining tracks, with diagnostic-only paths for C02/C06/C08 etc. where
   direct actuation is not the research task. Add measured cross-module contracts.
4. **P1 physical platform:** review motor/battery/compute ratings and redesign
   mounts; select actual components; independent hardware emergency power cutoff;
   firmware watchdog, encoder calibration, power and thermal tests, bench/idle
   shadow checks with local operator; no remote physical actuation or safety claim.
5. **P2 research evidence:** per-track dataset gates in section B, independent
   held-out sessions, negative controls and uncertainty; multi-agent experiments
   require separate agents, not one robot renamed; vision/event studies require
   the actual appropriate observations.
6. **P2 product:** exercise API contracts, end-to-end UI flows and reproducible
   deployment configuration; consolidate duplicate surfaces only after compatibility
   audit; show evidence status and failed/pending states, not fabricated demo results.
7. **P3 maintainability:** map old imports and duplicated experiment families,
   document canonical paths, freeze migration tests, archive rather than delete
   historical raw results; review dependencies, provenance, and license obligations.

## F. Full root-level tracked file inventory

| Root | Files |
|---|---:|
| `_misc` | 3 |
| `.github` | 116 |
| `.streamlit` | 1 |
| `.v4` | 2 |
| `(root files)` | 51 |
| `analysis` | 40 |
| `app` | 28 |
| `apps` | 14 |
| `assets` | 30 |
| `benchmarks` | 45 |
| `code_scripts` | 1 |
| `configs` | 23 |
| `contributions` | 1536 |
| `core` | 26 |
| `cpp_extension` | 4 |
| `cybersecurity_ros2` | 11 |
| `data` | 3 |
| `data_curriculum` | 3 |
| `datasets` | 9 |
| `debug` | 1 |
| `docs` | 128 |
| `dynnav` | 153 |
| `evidence` | 93 |
| `experiments` | 30 |
| `figures` | 5 |
| `generators` | 14 |
| `ig_explorer` | 8 |
| `launch` | 2 |
| `logs_ablation` | 2 |
| `logs_benchmark` | 4 |
| `logs_calibration` | 7 |
| `logs_calibration_ensemble` | 6 |
| `logs_ood` | 4 |
| `logs_real_world` | 6 |
| `modules` | 71 |
| `nav_research` | 18 |
| `neural_uncertainty` | 74 |
| `paper` | 27 |
| `pdfs` | 26 |
| `photogrammetry_module` | 6 |
| `research_experiments` | 83 |
| `research_results` | 1 |
| `resource` | 2 |
| `results` | 193 |
| `robots` | 32 |
| `ros2` | 1 |
| `ros2_ws` | 252 |
| `scripts` | 161 |
| `src` | 56 |
| `test` | 3 |
| `tests` | 185 |
| `tools` | 7 |
| `utils` | 29 |
| `vercel_app` | 9 |
| `website` | 26 |

This audit intentionally does not change scientific labels, old result bytes,
hardware safety assumptions, or benchmark thresholds. The inventory counts
describe the inspected revision, not the subsequent audit PR itself.
