# DynNav C01 — Learned Heuristics for Optimal A* Search

[Ελληνικά](README_GR.md) · [Project README](../../README.md)

## Evidence update — 2026-12-16

The [C01 controller repeat](../../docs/audits/C01_CONTROLLER_REPEAT_2026-12-16.md) records a failed shared-TurtleBot3 simulation mission (Nav2 status 6, error 105; final position error 0.115835 m; displacement 0.617872 m). Passing the separate 0.15 m position gate did not satisfy the active 0.10 m XY goal tolerance or the action-success gate. The conservative controller-path adaptation in PR #510 preserves the native planner result and is a candidate correction, not an accepted mission outcome. The December 16 C03 repeat passed on a straight route with identical native/controller points (0.550000 m); it does not demonstrate a causal benefit on turning routes or establish C01 success. See the [C03 evidence receipt](../../evidence/c03_verified_live_repeat_2026-12-16.json). No physical trial or general safety guarantee follows. [Evidence audit and scope](../../docs/audits/AGENT_04_INITIAL_AUDIT_2026-12-16.md).

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [LILocBench + IntelX](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/).
- **Evaluation:** Real maps and recorded bags; learned tie-break vs Dijkstra/A*/ALT; train/test swapped by site.
- **Retained evidence:** [report](../../experiments/recorded_pilots/transfer.json) · [replay workflow](../../.github/workflows/c01-real-rosbag.yml).
- **Open scientific gate:** C01 cross-site training rerun in new dataset-program workflow; two known sites, no external-site confirmation.
- **Boundary:** Recorded-data replay and generated Gazebo observations are separate; neither is a new physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C01 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16932339002) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->


## C01 Atlas — native ROS 2 / Nav2 integration (2026-12-14)

[![C01 native ROS 2 evidence](https://img.shields.io/badge/C01_native_ROS_2-10%2F10_action_checks_passed-22863a)](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670615)

The C01 ERGO learned tie-break planner is now merged through [PR #424](https://github.com/panagiotagrosdouli/DynNav/pull/424) as a separate native C++ Nav2 GlobalPlanner, not a C00 substitute. It embeds the existing LILocBench Atlas MLP (seed 11), with Manhattan primary ordering, and provides a matched Manhattan baseline.

| Evidence gate | Verified result |
|---|---|
| ROS 2 Jazzy native build / plugin load / regression suite | PASS — 30 tests, zero errors, failures or skips |
| Actual planner-server ComputePathToPose on fixed 5 × 3 synthetic costmap | PASS — 10/10 checks; six successful paths, four expected NO_VALID_PATH rejections |
| Independent grid-cost reference | Both modes matched BFS costs 6, 6, 0; learned and baseline log identities present |
| Live SLAM / Gazebo / full Nav2 C01 navigation | Separate commissioning run; C01 outcomes not yet verified |
| Physical Atlas / TurtleBot3 trials | 0 verified; no hardware efficacy or safety certification |

[Exact-head run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670615) (source `e95dcad151507ba895a094e84f5aee0394fd7b4e`) · [JSON and planner-server logs](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670615/artifacts/16784791163) · [Gazebo commissioning](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670692) · [Native implementation and commissioning](NATIVE_NAV2_COMMISSIONING.md) · [Physical protocol](PHYSICAL_ROBOT_PROTOCOL.md).

The synthetic action test starts only the planner server; no motion controller or physical robot is involved. No runtime advantage is claimed. The previous Atlas 8/8 waypoint result is a separate bounded Gazebo experiment. Full navigation and actual hardware trials remain distinct gates.


**Native shadow update:** [Jazzy CI](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49344765007) passed 30 native tests, 10 action checks, three costmap tests and the actual shadow client on a synthetic fixed grid. [Native Gazebo ERGO readiness](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49339670692/artifacts/16786421757) failed before any goal: the plugin configured, but lifecycle manager failed to transition the controller and planner_server / bt_navigator remained inactive. The [separate Python FollowPath repeat](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49343704651/artifacts/16785677194) also failed (controller progress). No successful C01 full-stack motion or physical trial is asserted.

## Shadow planning with raw costmap evidence

[Commissioning guide](NATIVE_NAV2_COMMISSIONING.md) — proposed external master-costmap capture, SHA-256 and independent BFS verification around both planning requests; no movement or internal snapshot identity claim. The isolated live Jazzy shadow-client test passed; physical commissioning remains open.

## Native paired archived-map benchmark

[Protocol and reproduction](docs/NATIVE_PAIRED_MAP_BENCHMARK.md) — a separate production C++ search-core comparison on retained Gazebo rasters, with independent BFS, 64 paired queries per unique grid and six timing repetitions per method. [Executed paired benchmark](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49342205127/artifacts/16783918277): 128 paired queries on two distinct grids (the archived static and dynamic TurtleBot3 rasters are identical), 1,536 timed searches; all BFS cost/path checks passed. Median learned-minus-Manhattan latency was +4.5185 µs on TurtleBot3 and +9.1795 µs on G1, with zero median expansion difference on both. No speed advantage is demonstrated.

## Cross-site neural training on authentic LiDAR

New executed [cross-site evidence](CROSS_SITE_NEURAL_EVIDENCE.md): 1,316 recorded scans across Intel and MIT CSAIL, 2,560 computed training labels, 96 held-out generated queries. The independent 11–16–16–1 neural primary heuristic was suboptimal on 32/96; Manhattan-primary neural tie-breaking matched all 96 BFS costs. The original PyTorch network was not executed. No measured latency, physical robot trials or verified footprint clearance.

## Freiburg and native timing follow-up

[Recorded Freiburg 079 raw-pose pilot](docs/FREIBURG079_RAW_POSE.md): 96 tasks, 1,152 searches; all costs and paths checked. Euclidean reduces expansions 10.32% versus classic ALT-16; learned models 2.16% and 1.71%. Uncalibrated raw-pose reconstruction, not confirmation. [Native Örebro benchmark](docs/NATIVE_OREBRO_BENCHMARK.md): two real Node runs with exact planner, derived grid and frozen weights, both classical methods faster than eager/lazy learned methods. [Four-site synthesis](docs/FOUR_SITE_SYNTHESIS.md) and [prior-art audit](docs/PRIOR_ART_AUDIT.md). No validated release.

## Actual ROS 2 Jazzy / Gazebo / RViz2 / SLAM / Nav2 experiment

[Actual C01 Gazebo/RViz2 recording and ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49329282324/artifacts/16786100679): exact Dijkstra cost 10, 11 expansions, 0.543135 m odometry displacement, 0.118683 m final map error. Nav2 FollowPath aborted (status 6, error 105; controller log: Failed to make progress). Strict gate FAILED. This is the earlier Python Atlas checkpoint/FollowPath integration, not the new C++ GlobalPlanner closed-loop gate. This uses the shared TurtleBot3 platform, not the dedicated fleet SDF. [Method](../../scripts/live_nav2/README.md) · [Evidence](../../docs/LIVE_NAV2_VIDEO_EVIDENCE.md).


## Recorded Gazebo motion · C01

![C01 Gazebo](robot/rendered.gif)

### What was implemented and measured — Atlas

| Stage | Evidence |
|---|---|
| Method | Optimal A* with learned tie-breaking: train a LILocBench MLP, retain admissible primary search ordering, batch 76 free-cell scores and validate cost against Dijkstra. |
| Execution and result | 8/8 waypoints; terminal error 0.0574 m; exact cost 8; 12 expansions, one inference batch and 23 lookups. On IntelX/Bonn, neural ranking was slower than ALT (17.649 vs 11.417 ms; 0.678 vs 0.322 ms). |
| Limitations | No demonstrated cross-site latency advantage or independent physical run. |

**Files:** [execution code](../../scripts/research_missions/atlas_checkpoint.py) · [measured report](../../robots/atlas_run_49312365680.json) · [run 49312365680](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49312365680) · [SDF](robot/model.sdf) · [assets](assets/) · [code](code/) · [dataset](dataset/) · [docs](docs/) · [experiments](experiments/) · [models](models/) · [results](results/) · [tests](tests/).

**Data and reproduction:** [atlas.json](../../experiments/recorded_pilots/atlas.json) · [c01_c04_offline_intel_trials_2026-12-11.json](../../evidence/c01_c04_offline_intel_trials_2026-12-11.json) · [c01_c04_offline_mit_trials_2026-12-11.json](../../evidence/c01_c04_offline_mit_trials_2026-12-11.json). [Run the fleet](../../robots/README.md#run-one-or-more-robots) · [verify the recordings](../../scripts/rendered_fleet/extract_verified.py). The GIF contains five original frames from motion commissioning, not a video of the separate algorithm-specific mission. Full validation remains open.


Independent verification of all 5 original frames, SHA-256 digests and MCAP messages: [fleet verification report](../../robots/rendered_verification_49300308130.json). Rendering evidence does not certify a complete research mission or physical robot.

Five observed camera frames. Motion commissioning recorded scan × 28. The shared batch MCAP contains 4015 messages. This simulation checks motion and sensors only.

[Frame](robot/rendered.png) · [Trajectory](robot/rendered.csv) · [Metadata](robot/rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16759591702)

[Neural ERGO reached 8/8 waypoints with 0.0574 m final error](../../robots/atlas_run_49312365680.json) · [Run 49312365680](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49312365680)

### Executed native research mission in Gazebo — 2026-12-14

![Observed Gazebo mission](robot/native_mission_wheel_imu.svg)

**PASS** — 8/8 waypoints; independent final position error 0.061 m with unchanged 0.250 m gate. Wheel/IMU feedback and revised tracker; prior failure retained.

[Observed evidence](robot/native_mission_wheel_imu.json) · [ROS 2/Gazebo run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299735764)


### Actual Gazebo Harmonic rendering and ROS bag — 2026-12-14

![Atlas actual Gazebo overhead camera frame](robot/gazebo_scene.png)

**PASS — rendered sensor commissioning.** Sensor counts during the motion check: scan: 27. MCAP bag: 2739 messages for the batch. The PNG is from an independent simulator observer camera, with SHA-256 verified on decoded bytes. Not a physical robot photograph or validation of the full autonomous mission.

[Image and sensor provenance](robot/gazebo_rendered_evidence.json) · [ROS bag and full artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299634657/artifacts/16759785742)


## Atlas — dedicated C01 research robot

![Atlas robot design and intended function](robot/overview.svg)

**Intended mission:** A* route selection in a maze. Sensors: imu, lidar. Dedicated Gazebo model and ROS 2 topics `/model/c01/...`.

[Robot architecture, operation and limits](robot/README.md) · [SDF](robot/model.sdf) · [ROS 2/Gazebo runs and trajectory artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

The image is a design schematic. Initial commissioning measures simulator motion and messages, not validation of the intended mission or a physical robot.

### Measured ROS 2 / Gazebo execution — 2026-12-14

![Measured Atlas trajectory and speed](robot/measured_commissioning.svg)

**PASS — motion commissioning:** displacement 0.470 m, 101 world pose samples, 101 wheel odometry messages and 107 IMU messages. This is executed simulation, not physical robot data. The motion check does not establish contribution mission efficacy.

[Measured JSON](robot/measured_commissioning.json) · [Raw run artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16753839005)

![Native planned route and observed Gazebo trajectory](robot/native_mission_observed.svg)

**Native mission: FAIL.** Wheel-odometry waypoints 8/8; independent final error 0.267 m (0.250 m acceptance threshold). [Observed evidence](robot/native_mission_observed.json).



**Author:** Panagiota Grosdouli  
**Research programme:** DynNav — Integrated Research Framework for Autonomous, Adaptive, Risk-Aware and Recoverability-Aware Robotics  
**Living research dossier · Evidence snapshot: 13 December 2026**

[Ελληνικά](README_GR.md) · [Publication guide](docs/PUBLICATION_GUIDE.md) · [Prospective protocol](docs/CONFIRMATORY_PROTOCOL_DRAFT.md) · [RealSLAM dataset](dataset/README.md) · [Manuscript supplement](docs/MANUSCRIPT_RECORDED_TRANSFER_2026-12-13.md) · [Historical README](https://github.com/panagiotagrosdouli/DynNav/blob/15965a1597f7b2e325bbdeae388a0af73eb29ab2/contributions/01_learned_astar/README.md)

> **Research status:** exploratory offline research with authentic recorded LiDAR-derived occupancy maps and computed planning tasks. Static graph optimality has been tested; general learned superiority, end-to-end speedup, independent-site confirmation, physical safety and submission readiness have not been established. Negative findings are part of the scientific record.

## 1. Executive summary

C01 asks when machine learning is worth its computational and memory cost in optimal graph search. The research begins with admissible A* and strong landmark-based bounds (ALT), then isolates the effect of learned tie-breaking, query-specific landmark ordering, exact progressive evaluation, lossless distance storage, static landmark selection, graph-conditioned models, joint attention pooling and budgeted combinatorial verification.

The strongest evidence to date is not a universal neural advantage. It is a combination of scoped mathematical guarantees, reproducible negative comparisons, exact storage savings, reduced bound evaluations and a promising hybrid shortlist mechanism. Classical controls remain competitive or superior in many settings.

**Σύντομη ελληνική περίληψη:** Η C01 μελετά πότε η μηχανική μάθηση μπορεί να επιταχύνει τον A* χωρίς να χάσει τη βέλτιστη λύση. Χρησιμοποιούμε καταγεγραμμένες μετρήσεις LiDAR, ανακατασκευασμένους χάρτες, υπολογισμένες διαδρομές και ισχυρά κλασικά baselines. Η μείωση έως 87,5% αφορά συγκεκριμένα είτε τη μνήμη των πινάκων landmarks είτε το πλήθος εκτελέσεων A* στη βαθμονόμηση, όχι τη συνολική RAM ή τον χρόνο εκτέλεσης. Δεν υπάρχουν ακόμη νέα δικά μας φυσικά πειράματα. Το README αποτελεί ενιαίο ζωντανό επιστημονικό αρχείο, όχι δήλωση ολοκλήρωσης.

### Key retained findings

| Finding | Evidence scope |
|---|---|
| Static oracle-free A* exact cost | 331,776 small-grid search checks, with an earlier native Node replay; later regression executions separately recorded |
| Progressive exact ALT | 38.76% / 43.34% fewer evaluated landmark bounds on MIT third floor / Örebro, unchanged expansion trace in the instrumented experiment |
| Lossless adaptive integer storage | 50% fewer resident landmark table bytes at both sites; no quantization |
| Four narrow landmark tables | 87.5% fewer table bytes than 16 Int32 tables on these two maps, with a potential expansion penalty |
| Graph-conditioned learning | Geodesic GNN beat the best prior matched-budget control on MIT-4 descriptively; not confirmed across conditions |
| Joint subset optimization | Direct calibration search achieved 390.02 mean expansions on MIT-4, versus 498.39 for the prior geodesic GNN in the 24-candidate study |
| NGCO | Top-4 fusion and classical gap both recovered the calibration winner of a 32-candidate pool in 4/4 site-budget conditions, 96 vs 768 A* calls |
| Certified finite-pool selection | All 32 policy/condition runs reproduce the exhaustive calibration winner; capped fusion reduces calibration expansions 61.15–69.08% and calls 62.63–78.13% | 
| Physical C01 trials | No newly verified own physical trials; RealSLAM pipeline exists but capture and native validation remain open |

## 2. Contents

- [Research questions](#3-research-questions-and-scope)
- [Mathematical formulation](#4-mathematical-formulation)
- [Algorithmic architecture](#5-algorithmic-architecture)
- [Real data and provenance](#6-real-data-and-provenance)
- [Research chronology and integration](#7-research-chronology-and-integration)
- [Experiments and results](#8-experiments-and-results)
- [Training and ablations](#9-learning-models-and-ablation-design)
- [Statistics and correctness](#10-statistical-analysis-and-correctness)
- [Reproduction and code map](#11-reproduction-and-code-map)
- [ROS 2 / SLAM](#12-dynnav-realslam-and-physical-robotics)
- [Literature](#13-literature-and-novelty-boundary)
- [Roadmap and publication gates](#14-roadmap-and-publication-gates)
- [Living documentation policy](#15-living-documentation-policy)
- [Earlier evidence](#16-retained-earlier-evidence)

## 3. Research questions and scope

| ID | Research question | Current answer |
|---|---|---|
| RQ1 | How much headroom remains after a strong consistent heuristic? | Diagnostic oracle and plateau studies quantify scoped headroom, not deployable inference. |
| RQ2 | Does learned tie-breaking beat strong cheap deterministic controls? | Not established; Euclidean and high-degree controls frequently win. |
| RQ3 | Can learned selection improve active bounds at equal evaluation budget? | Small exploratory gains in query-specific selection; all candidate tables remain stored. |
| RQ4 | Can exact evaluation avoid unnecessary work? | Progressive ALT preserves the full priority in the scoped graph and reduces bound evaluations. |
| RQ5 | Can retained memory be reduced without changing exact distances? | Yes, adaptive signed integer width; 50% table-byte reduction at two evaluated sites. |
| RQ6 | Can learning select a better static subset at equal retained memory? | Mixed. Local MLP generally loses to strong controls; geodesic GNN has one descriptive win. |
| RQ7 | Does joint subset prediction beat direct search calibration? | Not established; attention and mean pooling select equal-performing subsets in tested conditions. |
| RQ8 | Can learning reduce exact selection effort? | Fusion shortlists save calls vs full sampled-pool verification, but classical gap matches selection quality here. |
| RQ9 | Does improvement survive all computation and transfer to new sites? | Open: native end-to-end latency, full memory, independent sites, modern baseline reproduction. |
| RQ10 | Does the method work on a physical robot with calibrated changing maps? | Open; distinct dynamic-graph and physical-safety contracts required. |

The primary mathematical contract is a finite static undirected four-neighbor grid with unit edge costs, free cells as vertices and blocked/unknown cells excluded. The query returns a path, cost and status. It is not a claim about continuous-space robot dynamics, collision clearance, uncertainty, recoverability or safe return. These require additional DynNav components and separate experiments.

## 4. Mathematical formulation

### 4.1 A* and ALT

Let G=(V,E), s be a start, t a goal and d(u,v) the exact shortest-path distance. A* uses:

```text
f(u) = g(u) + h(u)
h_ALT(u,t;S) = max(h_Manhattan(u,t), max_{l in S} |d(l,u)-d(l,t)|)
```

For landmarks in the same reachable component, the triangle inequality gives each differential bound <= d(u,t). The individual bounds and Manhattan are consistent on the fixed unit-cost graph; their maximum remains consistent. A fixed subset selected before a query therefore preserves admissibility and consistency. The empty subset falls back to Manhattan. Exactness assumes correct distances, valid graph/edge costs and correct search implementation.

For unreachable landmark entries, the implementation skips the term instead of subtracting sentinel values.

### 4.2 Learned plateau ranking

A bounded learned tie-break keeps the primary f priority and preserves the ordering of distinct integer h values in the scoped setting:

```text
key(u) = (g(u)+h(u), h(u)+0.25*tanh(score_theta(u)), insertion_serial)
```

The learned score changes ordering inside equal integer (f,h) buckets. The offline exact-distance diagnostic oracle is a separate reference, never a deployment input. Exact cost does not imply fewer expansions or faster execution. Lazy rank scoring reduces some inference calls but incurs queue/group management overhead.

### 4.3 Progressive exact ALT and certificates

For an evaluated prefix P of the landmark set S:

```text
L_P = max(Manhattan, max_{l in P} |d(l,u)-d(l,t)|)
U_P = min_{l in P} [d(l,u)+d(l,t)]
L_P <= h_ALT <= d(u,t) <= U_P
```

For finite reachable terms, equality L_P=U_P certifies that further landmark terms cannot increase the full heuristic. Otherwise, refine the partial key on pop, reinsert when the key increases, and expand only once the full key is known or certified. Retaining the serial and monotone Euclidean tertiary priority allows the instrumented implementation to preserve full ALT expansion order. The proof does not cover arbitrary dynamic or inconsistent heuristics.

### 4.4 Lossless storage and explicit subsets

If D_l is the maximum finite distance in a table, use signed Int8 for D_l<=127, Int16 for D_l<=32767, otherwise Int32. The unreachable sentinel remains -1. With N grid cells and b_l bytes per entry:

```text
M_tables = N * sum_{l in S} b_l
```

The representation is exact; converting table widths cannot alter heuristic values. For explicit static subsets, only chosen tables are constructed at deployment. The model and candidate tables used during selection need not be resident during query execution. Peak preprocessing memory is a different metric; narrow conversion can temporarily hold two representations.

### 4.5 Learning under a memory budget

With nonnegative per-query utility U(q,l), a greedy coverage surrogate is:

```text
maximize  sum_{q in Q_cal} max_{l in S} U(q,l)
subject to  sum_{l in S} M_l <= B
```

The coverage objective is monotone submodular with empty-set value zero. Standard greedy approximation applies to the cardinality-constrained surrogate with equal table sizes, not directly to A* expansions and not automatically to unequal byte costs.

For whole-subset selection the actual calibration objective is:

```text
J(S) = sum_{q in Q_cal} E(S,q)
```

E is the measured number of expansions. No assumption is made that J is submodular or that expansion counts always decrease when more landmarks are added; tie order can change.

### 4.6 NGCO shortlist

The frozen attention score and classical maximum-gap score are ranked over a shared candidate pool C. Equal-weight rank fusion proposes a shortlist of size b, then actual A* selects the lowest J with deterministic ties.

```text
rank_fusion(S) = rank_attention(S) + rank_gap(S)
S_selected = argmin_{S in Top_b(C)} J(S)
```

The chosen exact tables preserve shortest-path optimality. Selection optimality is a separate question: no guarantee yet that the shortlist contains the globally best subset. The full comparator in #348 enumerates 32 sampled candidates, not all 1,820 four-element or 12,870 eight-element subsets of 16.

### 4.7 Certified finite-pool combinatorial ALT

For the reachable unit-cost queries in the scoped planner, every vertex on a returned shortest path is expanded, including the goal, so E(S,q) >= d(s_q,t_q)+1. One fully evaluated candidate supplies exact query costs and an incumbent U, without a deployment BFS oracle. For candidate i and incumbent index j, set threshold T=U-1 when i>j and T=U otherwise, preserving lower-index tie-breaking. With completed sum P and remaining queries R:

```text
LB = P + sum_{q in R}(d_q+1)
```

Prune only if LB>T. Cap the next query at T-P minus the sum of floors of subsequent queries. If an additional valid expansion would exceed that cap, the planner returns expansion_limit with no path or cost; the uncapped count must be at least cap+1. This yields a second valid pruning certificate. Induction over candidate order preserves the same minimum and tie winner as full evaluation of the supplied finite pool. This is not a guarantee of global optimality over all possible subsets or of net elapsed-time savings.

## 5. Algorithmic architecture

```mermaid
flowchart TD
 A[Recorded LiDAR and poses] --> B[Occupancy grid reconstruction]
 B --> C[Connected components and exact BFS tables]
 C --> D[Candidate landmarks]
 D --> E[Local MLP / graph aggregation / attention]
 D --> F[Classical gap or FPS]
 E --> G[Subset shortlist / rank fusion]
 F --> G
 G --> H[Calibration A* verification]
 H --> I[Fixed exact landmark subset]
 I --> J[Lossless table storage]
 J --> K[Oracle-free A* / progressive exact ALT]
 K --> L[Path and cost]
 L --> M[Independent offline BFS and path audit]
```

The lower-memory deployment path uses selected tables, not an online oracle. The diagram is an architectural synthesis; not every combination has been jointly benchmarked. In particular NGCO results use the Euclidean planner with fixed subsets, while progressive ALT evidence uses the full set of bounds. A full integrated timing comparison remains necessary.

## 6. Real data and provenance

### 6.1 Recorded-derived map experiments

| Recorded source | Scans used | Processed beams | Grid | Free cells | Largest component | Role |
|---|---:|---:|---|---:|---:|---|
| Intel Research Lab | 910 | 81,900 | 310 x 273 | 14,500 | 8,017 | Development |
| MIT CSAIL | 406 | 73,486 | 224 x 214 | 16,514 | 15,592 | Development |
| MIT third floor (2005) | 663 of 1,988 | 120,003 | 221 x 214 | 18,378 | 17,674 | Exposed evaluation |
| Örebro | 237 | 21,567 | 235 x 264 | 10,846 | 10,578 | Exposed evaluation |

The shared reconstruction uses recorded poses, 0.25 m cells, an 8 m range cap, every second beam, conservative unknown blocking and fixed occupancy rules. This is offline reconstruction, not verified ground-truth SLAM. Site, pose, calibration and source rights require independent audit. MIT development and test data share institutional provenance; they are not established independent physical sites.

The later matched-memory studies reuse 24 endpoint-disjoint calibration tasks and 96 evaluation tasks per evaluation map. The same test outcomes have been inspected repeatedly, so these sites are **exposed**. Generated start/goal pairs and exact BFS labels are computed planning data, not recorded physical paths.

| Source file | Pinned Git blob SHA | ASCII bytes |
|---|---|---:|
| Intel JSON | `3017aff0d227860e611cff1370e3d43d3d2488be` | 3,738,613 |
| CSAIL JSON | `70e4652a40b1f28e9f2f221b98655bdeafefc587` | 3,293,303 |
| MIT third-floor CARMEN log | `e6dc6aaceb44eaca7b628e59cfff9646ef15205b` | 8,305,404 |
| Örebro CARMEN log | `377161a5cec7cdb59786646d859eb4b49c02c2fa` | 291,105 |

Mirror revisions and source paths: [provenance and replay](docs/LEARNED_LANDMARK_SELECTION_2026-12-13.md). Connector-reported blob IDs and text lengths matched in the recorded studies; independent native byte-hash replay for the latest chain remains pending. Do not redistribute raw recordings without rights review.

### 6.2 Modern data and acquisition status

| Dataset | Current status in C01 |
|---|---|
| M2DGR / M2DGR-plus (2022–2024) | Three reference trajectory files analyzed, no full new sensor-bag planning evaluation |
| LILocBench (2025) | Earlier exposed pilot, not blind confirmation |
| Freiburg 079 | Exploratory work in PR #338; review and reconcile before final publication |
| LUCID (2025), M2CS (2025), Hilti (2022/2023), ESTS ROS dataset | Acquisition/comparison candidates; not all obtained or evaluated |
| DynNav-RealSLAM | Initial collector/exporter and exact label builder, no newly captured own physical bags |

M2DGR-plus reference trajectory audit: 233 anomaly poses, 11,992 building poses and 5,832 street poses, total 18,057. The reported lengths sum to about 68.45 m across separate 3D reference files; this is not a single continuous route or planning performance measurement. See [retained quality report](dataset/m2dgr_plus_quality.json) and [dataset protocol](dataset/README.md).

## 7. Research chronology and integration

**Git integration snapshot:** PRs #339–#344 are recorded as merged into main. PRs #345–#348 are recorded as merged into their respective research-parent branches; their study files were not present on main at the checked main commit `15965a1597f7b2e325bbdeae388a0af73eb29ab2`. Do not infer main integration from a merged stacked PR badge. The pinned evidence links below deliberately remain accessible independently of branch movement.

| PR | Research step | Evidence and integration |
|---|---|---|
| [#339](https://github.com/panagiotagrosdouli/DynNav/pull/339) | Linear connected-component discovery | [Report](docs/FRAGMENTED_GRID_AND_CLOSURE_2026-12-13.md); main |
| [#340](https://github.com/panagiotagrosdouli/DynNav/pull/340) | RealSLAM and modern data evidence | [Dataset](dataset/README.md); main |
| [#341](https://github.com/panagiotagrosdouli/DynNav/pull/341) | Recorded MIT and Intel-to-MIT training | [Manuscript](docs/MANUSCRIPT_RECORDED_TRANSFER_2026-12-13.md); main |
| [#342](https://github.com/panagiotagrosdouli/DynNav/pull/342) | Query-specific learned landmarks | [Report](docs/LEARNED_LANDMARK_SELECTION_2026-12-13.md); main |
| [#343](https://github.com/panagiotagrosdouli/DynNav/pull/343) | Progressive exact ALT | [Report](docs/PROGRESSIVE_ALT_2026-12-13.md); main |
| [#344](https://github.com/panagiotagrosdouli/DynNav/pull/344) | Adaptive storage | [Report](docs/ADAPTIVE_STORAGE_2026-12-13.md); main |
| [#345](https://github.com/panagiotagrosdouli/DynNav/pull/345) | Fixed neural subset under equal memory | [Report](https://github.com/panagiotagrosdouli/DynNav/blob/e91489d3306fd37b7691b2be7cca199022194a92/contributions/01_learned_astar/docs/NEURAL_MEMORY_BUDGET_2026-12-13.md); research chain |
| [#346](https://github.com/panagiotagrosdouli/DynNav/pull/346) | Graph-conditioned landmarks | [Report](https://github.com/panagiotagrosdouli/DynNav/blob/e91489d3306fd37b7691b2be7cca199022194a92/contributions/01_learned_astar/docs/GRAPH_LANDMARK_BUDGET_2026-12-13.md); research chain |
| [#347](https://github.com/panagiotagrosdouli/DynNav/pull/347) | Joint attention pooling | [Report](https://github.com/panagiotagrosdouli/DynNav/blob/e91489d3306fd37b7691b2be7cca199022194a92/contributions/01_learned_astar/docs/ATTENTION_SUBSET_BUDGET_2026-12-13.md); research chain |
| [#348](https://github.com/panagiotagrosdouli/DynNav/pull/348) | Neural-guided combinatorial shortlist | [Report](https://github.com/panagiotagrosdouli/DynNav/blob/e91489d3306fd37b7691b2be7cca199022194a92/contributions/01_learned_astar/docs/NGCO_2026-12-13.md); research chain |

The new certified-selection work is developed directly from main rather than stacked on the research chain. It reads the pinned #348 candidate report as an external replay input; it does not silently integrate the earlier stacked code.

## 8. Experiments and results

### 8.1 Learned tie-breaking and transfer

MIT third floor, 96 generated tasks, full ALT-16 when applicable:

| Method | Mean expansions |
|---|---:|
| Manhattan A* | 2,060.32 |
| ALT-4 | 653.71 |
| ALT-8 | 396.38 |
| ALT-16 classic | 227.22 |
| Frozen Intel learned rank | 217.28 |
| Frozen MIT learned rank | 215.20 |
| Newly trained Intel linear rank | 222.61 |
| Newly trained Intel MLP-8 rank | 218.86 |
| ALT-16 Euclidean | 205.10 |
| Exact-distance diagnostic oracle | 181.81 |

The oracle is not deployable. Strong classical ALT with Euclidean tie-breaking beats these learned ranks. See [MIT report](docs/MIT_THIRD_FLOOR_2026-12-13.md) and [transfer report](docs/REAL_PLATEAU_TRANSFER_2026-12-13.md).

### 8.2 Query-specific active landmarks (all 16 stored)

| Active bounds | MIT gap | MIT learned | Örebro gap | Örebro learned |
|---|---:|---:|---:|---:|
| 4 | 246.72 | 244.44 | 183.10 | 176.07 |
| 8 | 225.60 | 221.52 | 174.46 | 173.27 |

Exploratory reduction vs same-budget gap: approximately 0.68–3.84%. This is a bound-evaluation budget, not the static memory budget used later. [Report](docs/LEARNED_LANDMARK_SELECTION_2026-12-13.md).

### 8.3 Progressive exact full ALT

| Site | Eager full terms | Certified learned terms | Reduction | Mean expansions (unchanged) |
|---|---:|---:|---:|---:|
| MIT third floor | 654,048 | 400,565 | 38.76% | 205.10 |
| Örebro | 561,808 | 318,329 | 43.34% | 159.81 |

Classical certified gap ordering gives 401,349 and 318,442 terms respectively. Most savings are attributable to progressive evaluation, not exclusively learning. Heap requeues, feature scoring and certificate overhead are separate. [Full report](docs/PROGRESSIVE_ALT_2026-12-13.md).

### 8.4 Stored landmark table memory

| Representation | MIT bytes | Örebro bytes | Reduction vs original Int32-16 |
|---|---:|---:|---:|
| Int32-16 | 3,026,816 | 3,970,560 | 0% |
| Adaptive-16 | 1,513,408 | 1,985,280 | 50% |
| Adaptive-8 | 756,704 | 992,640 | 75% |
| Adaptive-4 | 378,352 | 496,320 | 87.5% |

All selected tables were Int16 on these maps. Dropping tables changes the heuristic and can increase search work; it does not change exact cost under the scoped contract. No claim about total RAM, RSS or peak memory.

### 8.5 Static fixed-subset comparisons (equal table bytes within each column)

| Method | MIT-4 | MIT-8 | Örebro-4 | Örebro-8 |
|---|---:|---:|---:|---:|
| FPS | 632.29 | 379.22 | 320.63 | 193.13 |
| Random (prior seeded subset) | 904.76 | 336.25 | 380.64 | 211.41 |
| Gap greedy | 568.75 | 430.58 | 234.95 | 174.41 |
| Search greedy | 584.53 | 311.97 | 234.95 | 170.05 |
| Local MLP (single seed) | 596.27 | 379.22 | 234.95 | 195.66 |
| Local MLP (ensemble) | 615.21 | 389.81 | 234.95 | 195.66 |
| Euclidean graph model | 561.14 | 369.52 | 234.95 | 195.17 |
| Geodesic graph model | 498.39 | 416.96 | 234.95 | 196.41 |
| Mean pooling | 568.75 | 379.22 | 234.95 | 174.41 |
| Attention pooling | 568.75 | 379.22 | 234.95 | 174.41 |
| Direct calibration (24-candidate pool) | **390.02** | **311.97** | **234.95** | **170.05** |

Metric: mean expansions, lower is better. Full16 reference is 205.10 / 159.81, at higher table memory, so not an equal-budget comparator. Earlier baselines are retained from pinned reports, not all rerun in each extension. The geodesic model reduces MIT-4 expansions vs Gap by 12.37% descriptively; the direct calibration method later improves further. Mean and attention show no outcome advantage over one another here.

### 8.6 NGCO: new 32-candidate pools, separate experiment

Each condition has 24 calibration queries; full verification uses 768 A* calls, top-8 uses 192 and top-4 uses 96. This is a reduction of 75% / 87.5% in verification calls. The candidate pools differ from the 24-candidate study above; do not compare the two as if they were identical candidate sets.

| Top-4 ranking | MIT-4 | MIT-8 | Örebro-4 | Örebro-8 |
|---|---:|---:|---:|---:|
| Random (mean of three rankings) | 691.80 | 335.19 | 271.57 | 193.53 |
| Attention | 530.79 | 284.48 | 243.67 | 193.13 |
| Classical gap | 544.76 | 284.48 | 243.67 | 193.35 |
| Rank fusion | 544.76 | 284.48 | 243.67 | 193.35 |
| Full sampled-pool verification | 544.76 | 284.48 | 243.67 | 193.35 |

Gap and fusion recover the same calibration winner as full verification in 4/4 conditions; attention alone does so in 2/4 at top-4 and 4/4 at top-8. Lower test means for some alternative winners do not justify selecting on test outcomes.

| Condition | Full calibration expansions | Fusion expansions | Reduction | Additional reduction vs Gap |
|---|---:|---:|---:|---:|
| MIT-4 | 529,774 | 42,567 | 91.97% | 3.71% |
| MIT-8 | 252,666 | 23,316 | 90.77% | 0.12% |
| Örebro-4 | 386,091 | 32,181 | 91.66% | 0% |
| Örebro-8 | 234,769 | 20,808 | 91.14% | 10.94% |

These are standalone-policy work counts reconstructed from an audit cache; scoring, graph features, preprocessing and model overhead are not included. There is no established net speed benefit or universal selection guarantee. [NGCO raw report](https://github.com/panagiotagrosdouli/DynNav/blob/e91489d3306fd37b7691b2be7cca199022194a92/contributions/01_learned_astar/results/ngco_2026-12-13.json) · [Work analysis](https://github.com/panagiotagrosdouli/DynNav/blob/e91489d3306fd37b7691b2be7cca199022194a92/contributions/01_learned_astar/results/ngco_effects_2026-12-13.json).

### 8.7 Certified finite-pool selection

[Technical report](docs/CERTIFIED_COMBINATORIAL_ALT_2026-12-13.md) · [Per-candidate certificates and results](results/certified_combinatorial_alt_2026-12-13.json). Re-executed the exact same 32-candidate NGCO pools on both recorded-derived maps; each policy actually runs independently without shared search cache. Classical gap, fusion, frozen attention and random orders each use both whole-query pruning and expansion-capped pruning. All 32 policy/condition runs recover the identical exhaustive winner and objective, including deterministic ties.

| Site / k | Full calls | Fusion capped calls | Full expansions | Fusion capped expansions | Work saved |
|---|---:|---:|---:|---:|---:|
| MIT third floor / 4 | 768 | 287 | 529774 | 205808 | 61.15% |
| MIT third floor / 8 | 768 | 212 | 252666 | 88402 | 65.01% |
| Orebro / 4 | 768 | 168 | 386091 | 119376 | 69.08% |
| Orebro / 8 | 768 | 230 | 234769 | 83947 | 64.24% |

Fusion is tied with classical gap in MIT-4 and Örebro-8, and requires fewer calibration expansions in MIT-8 and Örebro-4. The proof does not depend on learning or the ranking policy. In contrast with the empirical NGCO top-4 shortlist, this method resolves all candidates via evaluation or a valid certificate; the higher cost buys a stronger guarantee. It retains all 16 tables during this main-based replay. No new memory, latency, neural superiority or physical evidence is claimed.

## 9. Learning models and ablation design

| Study | Model | Computed labels | Training design |
|---|---|---:|---|
| Recorded transfer | Linear, MLP-8 plateau rank | 768 pairs | 30 epochs, Intel development |
| Active landmark selection | Standardized ridge | 768 | 400 updates, 8 features |
| Static memory selection | 8–12–1 tanh MLP | 768 reused | 300 epochs, seed 81231 |
| Graph conditioning | Local MLP, Euclidean and geodesic 4-NN aggregation + 12-unit head | 768 reused per fit | Three seeds each, 300 epochs |
| Joint subset prediction | Mean pooling and trainable single-head attention | 960 new subset labels | Three seeds each, 240 epochs |
| NGCO | Frozen mean/attention ensembles | Reused | No new training |

Graph aggregation uses normalized inverse geodesic or Euclidean distance on 16 landmark nodes. It is not a full occupancy-grid GNN. The joint model uses 12 features/token, includes separation and relative-gap information, then predicts log(expansions/(optimal cost+1)). It is not a full Transformer, and no new CNN experiment is established. These distinctions must remain explicit in paper claims.

## 10. Statistical analysis and correctness

Paired within-map comparisons group queries by goal. The latest studies use 10,000 bootstrap resamples per site; recorded transfer uses 20,000. Intervals are exploratory, not multiplicity adjusted or site-population confidence intervals. The independent physical site, not a repeated search or a sensor beam, is the intended independent unit for future confirmation.

Examples:

| Comparison | Expansion saving | Exploratory 95% interval |
|---|---:|---|
| Geodesic vs Gap, MIT-4 | 12.37% | [-16.20%, 39.21%] |
| Direct vs Gap, MIT-4 | 31.42% | [8.81%, 50.44%] |
| Direct vs Gap, MIT-8 | 27.55% | [15.46%, 36.79%] |
| Direct vs Gap, Örebro-8 | 2.50% | [0.66%, 4.49%] |

Correctness controls are not all statistically independent and must not be added as a single sample count:

| Study | Reported checks |
|---|---:|
| Oracle-free exhaustive | 331,776 searches |
| Component preprocessing | 8,000 differential and 8,000 BFS/path checks on overlapping synthetic tasks |
| Query-specific selection | 2,112 BFS/path; 124,416 subset equivalence |
| Progressive ALT | 1,344 recorded-map comparisons; 165,888 synthetic comparisons |
| Adaptive storage | 82,944 synthetic equivalence; 576 recorded-map comparisons; 4 width boundaries |
| Fixed neural selection | 2,880 BFS/path; 124,416 synthetic equivalence |
| Graph selection | 1,152 new BFS/path; graph invariant test |
| Joint attention | 4,800 BFS/path (960 training, 2,304 calibration, 1,536 test) |
| NGCO | 3,072 calibration + 1,632 unique finalist test BFS/path |

| Certified finite-pool selection | 3,072 full matrix + 7,043 completed policy path checks + 467 capped-prefix checks + 384 finalist checks; 61,088 cap semantics checks across 41,472 endpoint cases; 4,000 synthetic selector checks |

BFS validates graph cost independently of learned scores; path endpoint, adjacency and free-cell validity are checked where specified. Equivalence tests compare implementations and are not an independent shortest-path oracle unless explicitly stated. No physical safety inference follows from these checks.

## 11. Reproduction and code map

### Main branch / historical evidence

Use an appropriate Node version (earlier native replay used Node 22.16.0). Run from C01:

```bash
node experiments/verify_paper_evidence.mjs results --self-test
node tests/test_optimal_grid_planner.mjs
node tests/test_fragmented_grid_planner.mjs
node tests/test_landmark_subsets.mjs
node tests/test_progressive_alt.mjs
node tests/test_adaptive_storage.mjs
node tests/test_certified_subset_selection.mjs
```

The latest research chain is available at pinned commit `e91489d3306fd37b7691b2be7cca199022194a92`. Use a separate clone or worktree at that commit, rather than overwriting local work. Run the following **from the C01 directory of that checkout**, not from main unless integration is complete:

```bash
node tests/test_explicit_landmarks.mjs
node experiments/eval_graph_landmark_budget.mjs --self-test
node experiments/eval_attention_subset_budget.mjs --self-test
node experiments/eval_ngco.mjs --self-test

node experiments/eval_ngco.mjs /path/mit.log /path/orebro.log \
  results/attention_subset_budget_2026-12-13.json

node experiments/audit_ngco.mjs results/ngco_2026-12-13.json
```

Certified replay from main-based checkout containing this change (use the pinned #348 NGCO JSON, not an arbitrary updated report):

```bash
node experiments/eval_certified_combinatorial_alt.mjs /path/mit.log /path/orebro.log /path/ngco_2026-12-13.json
```

Full source replay requires the exact pinned, permitted raw source files; scripts check Git blob hashes. See individual study reports for each command. Native execution of the latest chain and full CI is still a gate, not implied by these instructions.

| Artifact | Location |
|---|---|
| Current main static planner | [code/optimal_grid_planner.mjs](code/optimal_grid_planner.mjs) |
| Research-chain planner | [explicit subsets and adaptive storage](https://github.com/panagiotagrosdouli/DynNav/blob/e91489d3306fd37b7691b2be7cca199022194a92/contributions/01_learned_astar/code/optimal_grid_planner.mjs) |
| Fixed memory experiment | [eval_neural_memory_budget.mjs](https://github.com/panagiotagrosdouli/DynNav/blob/e91489d3306fd37b7691b2be7cca199022194a92/contributions/01_learned_astar/experiments/eval_neural_memory_budget.mjs) |
| Graph experiment | [eval_graph_landmark_budget.mjs](https://github.com/panagiotagrosdouli/DynNav/blob/e91489d3306fd37b7691b2be7cca199022194a92/contributions/01_learned_astar/experiments/eval_graph_landmark_budget.mjs) |
| Attention experiment | [eval_attention_subset_budget.mjs](https://github.com/panagiotagrosdouli/DynNav/blob/e91489d3306fd37b7691b2be7cca199022194a92/contributions/01_learned_astar/experiments/eval_attention_subset_budget.mjs) |
| NGCO experiment | [eval_ngco.mjs](https://github.com/panagiotagrosdouli/DynNav/blob/e91489d3306fd37b7691b2be7cca199022194a92/contributions/01_learned_astar/experiments/eval_ngco.mjs) |
| Retained models / per-task results | [neural memory](https://github.com/panagiotagrosdouli/DynNav/blob/e91489d3306fd37b7691b2be7cca199022194a92/contributions/01_learned_astar/results/neural_memory_budget_2026-12-13.json) · [graph](https://github.com/panagiotagrosdouli/DynNav/blob/e91489d3306fd37b7691b2be7cca199022194a92/contributions/01_learned_astar/results/graph_landmark_budget_2026-12-13.json) · [attention](https://github.com/panagiotagrosdouli/DynNav/blob/e91489d3306fd37b7691b2be7cca199022194a92/contributions/01_learned_astar/results/attention_subset_budget_2026-12-13.json) · [NGCO](https://github.com/panagiotagrosdouli/DynNav/blob/e91489d3306fd37b7691b2be7cca199022194a92/contributions/01_learned_astar/results/ngco_2026-12-13.json) |
| Statistical audits | [neural memory](https://github.com/panagiotagrosdouli/DynNav/blob/e91489d3306fd37b7691b2be7cca199022194a92/contributions/01_learned_astar/results/neural_memory_budget_effects_2026-12-13.json) · [graph](https://github.com/panagiotagrosdouli/DynNav/blob/e91489d3306fd37b7691b2be7cca199022194a92/contributions/01_learned_astar/results/graph_landmark_budget_effects_2026-12-13.json) · [attention](https://github.com/panagiotagrosdouli/DynNav/blob/e91489d3306fd37b7691b2be7cca199022194a92/contributions/01_learned_astar/results/attention_subset_budget_effects_2026-12-13.json) · [NGCO](https://github.com/panagiotagrosdouli/DynNav/blob/e91489d3306fd37b7691b2be7cca199022194a92/contributions/01_learned_astar/results/ngco_effects_2026-12-13.json) |

See [issue #298](https://github.com/panagiotagrosdouli/DynNav/issues/298) for the unresolved CI history. No test bypass or unverified production release is endorsed.

## 12. DynNav-RealSLAM and physical robotics

The [dataset pipeline](dataset/README.md) defines a ROS 2 Jazzy / SLAM Toolbox collection workflow, bag export and BFS-labelled task generation. The planned own dataset should capture LaserScan, odometry, IMU, TF, static TF, occupancy maps and permitted velocity/planning/diagnostic topics, with clock synchronization, sensor calibration, site IDs, independent reference where possible and explicit source classification.

- Raw sensor records, reconstructed maps, derived task labels and executed robot trajectories are distinct artifacts.
- The exporter extracts the last recorded map, not a fresh raw-scan SLAM reconstruction. It does not authenticate hardware or validate clocks/TF/calibration.
- Task builder targets 20 goals x 10 reachable starts per suitable map, with exact four-neighbor BFS labels. Only occupancy zero is free; no footprint inflation or clearance guarantee.
- Assign train/development/confirmation splits by physical site before processing; preserve hashes, acquisition metadata, rights and calibration records.
- Run physical capture only on commissioned, supervised hardware with appropriate safety controls and authorization. Never replay velocity commands into a live robot.

Historical recorded ROS 2 replay and kinematic closed-loop evidence are documented separately: [recorded replay](REAL_ROS2_EXECUTION_REPORT.md), [kinematic evidence](ROS2_CLOSED_LOOP_EVIDENCE.md), [physical protocol](PHYSICAL_ROBOT_PROTOCOL.md). These do not establish new physical C01 trials.

## 13. Literature and novelty boundary

The following references are retained from the C01 research notes, not newly reproduced or a systematic final review.

| Reference | Relationship |
|---|---|
| Hart, Nilsson & Raphael (1968), A* | Foundational optimal search |
| Goldberg & Harrelson (2005), ALT | Landmark differential lower bounds |
| Goldberg, Kaplan & Werneck (2006), Reach for A* | Query-specific active landmarks precede DynNav |
| [Tolpin et al. (2013), Rational Lazy A*](https://ijcai.org/proceedings/2013/106) | Prior art in selective heuristic evaluation |
| [Goldenberg et al. (2017), Compressed Differential Heuristic](https://doi.org/10.3233/AIC-170743) | Heuristic compression |
| [Karpas et al. (2018), Rational Deployment of Multiple Heuristics](https://doi.org/10.1016/j.artint.2017.11.001) | Multiple-heuristic cost tradeoffs |
| Corrêa et al. (2018), tie-breaking | Strong classical controls |
| Yonetani et al. (2021), Neural A* | Learned search comparator; official reproduction pending |
| [IJCAI 2024, On Using Admissible Bounds for Learning Forward Search Heuristics](https://ijcai.org/proceedings/2024/747) | Learned admissible bounds |
| [ICLR 2026, Learning Admissible Heuristics for A*: Theory and Practice](https://proceedings.iclr.cc/paper_files/paper/2026/hash/7f3b25e39e0f0330435d1ffc1d6fa193-Abstract-Conference.html) | Modern admissibility comparator |
| [Information Sciences 2026, transformer heuristic learning](https://doi.org/10.1016/j.ins.2026.123149) | Modern transformer comparator |
| [Le & Ngo (2026), AAC preprint](https://arxiv.org/abs/2604.20744) | Differentiable landmark compression; direct matched-memory prior art |

The candidate contribution is the scoped combination and evaluation of learned guidance, exact progressive bounds, memory-aware selection and budgeted verification on recorded-derived robot maps. A*, ALT, lazy evaluation, simple integer width selection and generic attention are not claimed as inventions. AAC/CDH and official Neural A* comparisons must be reproduced or explicitly bounded before any superiority claim.

## 14. Roadmap and publication gates

### Priority A — integrate and reproduce

- [ ] Reconcile stacked merges #345–#348 into main after review; confirm files and pinned reports are present, preserve all negative outcomes.
- [ ] Resolve CI runner/account issue and execute complete audit on integrated commit; do not bypass tests.
- [ ] Independently replay pinned source bytes, verify rights, pose/map conventions, calibration and deterministic report outputs.
- [ ] Measure native end-to-end CPU time, p95, cold/warm latency, total/peak RSS, model inference, preprocessing and setup amortization with fixed hardware/runtime.

### Priority B — scientific advancement

- [x] Certified finite-pool ALT: implement exact query floors and expansion-capped pruning; compare with exhaustive sampled-pool verification on exposed maps.
- [ ] Extend certification to larger or globally enumerated subset spaces, stronger valid bounds, independent sites and native cost accounting. Do not presume expansion monotonicity/submodularity.
- [ ] Adaptive verification budgets and learned marginal utility; compare strong cheap gap and direct calibration baselines under matched total compute.
- [ ] Reproduce AAC, CDH, official Neural A* and relevant 2024–2026 methods under documented matched contracts; separate approximate and exact search.
- [ ] Full CNN / Transformer or full-grid GNN only when tied to a specific testable hypothesis; avoid architecture-count claims.
- [ ] Acquire previously unexamined independent sites, freeze one primary learned and classical method and task manifest, then run prospective confirmation with site-level uncertainty. At least five sites is a proposed design floor, not a power guarantee.

### Priority C — broader robotics research

- [ ] Validate weighted and dynamic graph contracts, cache invalidation when topology changes, footprint-aware costmaps and dynamic replanning.
- [ ] Native ROS 2 / Nav2 integration and supervised own RealSLAM capture; physical trial protocol and independent reference.
- [ ] Separate graph optimality from localization error, dynamic obstacle avoidance, execution safety and DynNav history-conditioned safe return.

### Paper release criteria

The [prospective protocol](docs/CONFIRMATORY_PROTOCOL_DRAFT.md) proposes a primary setup-amortized wall-clock ratio with upper two-sided 95% confidence bound below 0.95 and exact path/cost gates. The 5% margin is proposed, not derived from current results. The [publication guide](docs/PUBLICATION_GUIDE.md) distinguishes a narrowly scoped static-grid paper from broader physical and dynamic robotics work. An honest negative or boundary-of-benefit paper is possible if its novelty and reproducibility are sufficiently established; learned superiority must not be manufactured.

Proposed working title: *When Does Learned Guidance Pay Off in Optimal Robotic Grid Search? A Study of Search Headroom, Landmark Memory and Verification Budgets.*

## 15. Living documentation policy

This file is the canonical consolidated C01 research log and should be updated alongside each future study. Each update should state date, PR and immutable commit, exact source identities, data split, graph contract, model and seed, baselines, metrics, uncertainty, correctness checks, raw artifact paths, reproduction commands, limitations and integration state. Record failed hypotheses and missing evidence explicitly. Never replace measured results with projected results, pool overlapping tests as independent samples, or equate expanded-node counts with speed or table bytes with total memory.

Maintain individual reports and per-task outputs as the source of truth; this overview summarizes rather than replaces them. Keep main vs research-branch status explicit, and preserve the historical README and publication scope. For final submission, audit all claims against the integrated commit and locked independent evaluation.

## 16. Retained earlier evidence

The following earlier overview is retained for its original links, historical context and scoped results. Its statements about "latest" describe the earlier snapshot, not the newest development above.

[Ελληνικά](README_GR.md) · [Publication guide](docs/PUBLICATION_GUIDE.md) · [Full study](PAPER_HEADROOM_STUDY_2026-12-12.md) · [File inventory](docs/file_inventory_2026-12-12.json)

**Status:** exploratory research prototype. Offline results on real recorded LiDAR-derived maps; no verified physical C01 trials, new-method runtime advantage or clean current CI. Not a submission-ready release.

### Latest: anchored and lazy plateau ranking

[Executed plateau ranking study](PLATEAU_RANKING_STUDY_2026-12-12.md): six trained pairwise MLPs, bounded classical-anchored ranking, lazy scoring, six cheap tertiary baselines and randomized warm wall-clock comparison. 16,416 repeated real-map searches on the same 144 exposed queries, plus 72,768 separate exhaustive synthetic controls. Every tested reachable path passed in-memory cost and adjacency checks. Lazy evaluation reduces model calls by 41–57% but remains slower than classical ALT in the isolated timing environment. Cheap deterministic tertiary preferences outperform learned anchored ranking in all six site-budget comparisons. No production timing, physical trials or confirmed learned advantage in that study.

### New external-site pilot: Örebro

[Örebro pilot and replay](docs/OREBRO_EXTERNAL_PILOT.md): 96 queries across 12 goals, 1,152 searches with frozen Intel/MIT rankers. All costs match BFS and paths pass validation. At ALT-16 the models reduce expansions by 7.01% and 8.72% versus classic ALT, but the Euclidean tertiary rule reduces them by 10.05%. One accessible external site is not confirmatory; timing, full source replay and independent site-level inference remain pending.

### Oracle-free planner and selective learning

[Static planner](docs/ORACLE_FREE_PLANNER.md) returns path certificates and explicit unreachable/invalid endpoint statuses without a reference optimum. Its 331,776 small-grid cases passed in isolated JS and an independent Node 22.16.0 replay (byte-identical report); 576 real-map replays matched retained results in isolated JS. [Query gate](docs/OREBRO_QUERY_GATE.md) trained on 144 development queries abstains on every exposed Örebro query; no learned benefit over Euclidean is established. See the [prospective protocol](docs/CONFIRMATORY_PROTOCOL_DRAFT.md), [official comparator audit](docs/NEURAL_ASTAR_COMPARATOR.md), and [manuscript draft](docs/MANUSCRIPT_DRAFT.md).

### Research question

When does learned tie-breaking provide enough additional benefit over strong classical A* heuristics to justify its computation, without sacrificing optimality on a fixed grid?

C01 separates the consistent primary priority `g + h` from the learned secondary rank. The diagnostic oracle measures maximum attainable expansion reduction for the same primary heuristic. ALT, learned heuristics and plateau tie-breaking are established prior art; the specific diagnostic/transfer study is a candidate contribution, not a proven novelty claim.

### Results at a glance

Two preprocessed recorded LiDAR sites (Intel Research Lab: 910 scans; MIT CSAIL: 406 scans), 144 generated queries (72/site), four landmark budgets and four tie rules. All 2,304 search costs match BFS; all 576 oracle expansion floors match the scoped analytical expression. These are repeated exposed queries, not physically executed paths or an independent confirmation dataset.

| ALT-8, mean node expansions | MIT CSAIL | Intel Lab |
|---|---:|---:|
| Classical tie | 295.33 | 116.29 |
| Existing neural tie | 373.00 | 134.86 |
| Residual ridge (earlier study) | 300.96 | 108.94 |
| Diagnostic oracle | 227.97 | 88.71 |

Maximum aggregate tie-break headroom: 22.81% (MIT) and 23.72% (Intel). The old neural rank and learned selection do not establish transferable advantage over ALT. The oracle uses exact BFS information unavailable to deployable inference. Expansion reduction is not runtime acceleration. [Study and limitations](PAPER_HEADROOM_STUDY_2026-12-12.md).

### Reproduce

From this directory, with Node.js available:

```bash
node experiments/verify_paper_evidence.mjs results --self-test
```

This checks retained report arithmetic, matched records and cross-report agreement without downloading data. The verifier function was run in isolated JavaScript (2,304 search records, 576 policy records, five corrupted reports rejected); standalone CLI execution remains pending. [Integrity report](results/paper_evidence_integrity_2026-12-12.json).

For full source replay, acquire the exact pinned mirror data subject to rights and calibration checks, retaining the DataSet/ paths. See [source provenance](SOURCE_REPLAY_VERIFICATION_2026-12-10.md) and [full commands](PAPER_HEADROOM_STUDY_2026-12-12.md#reproduction-and-ci). Native PyTorch is a separate implementation and historical baseline: [native experiment](NATIVE_PYTORCH_CROSS_SITE_2026-12-10.md).

### Repository map

| Path | Purpose |
|---|---|
| [docs/](docs/) | Publication scope, complete inventory, historical scientific notes |
| [code/](code/) | Model and historical search/training implementations |
| [experiments/](experiments/) | Reproduction, evaluation, verification and ROS experiments |
| [results/](results/) | Per-query reports, weights, statistics and historical controls |
| [models/](models/) | Retained checkpoints and training artifacts |
| [tests/](tests/) | Regression and software-contract tests |
| [assets/](assets/) | Conceptual diagrams |

### Evidence and release

- [Research dossier: 14 research questions](RESEARCH_DOSSIER_2026-12-12.md)
- [Supporting LILocBench real-map experiment](REAL_DATA_PROTOCOL.md) and [IntelX pilot](AUTHENTIC_INTELX_SPATIAL_HOLDOUT.md)
- [ROS recorded replay](REAL_ROS2_EXECUTION_REPORT.md), [kinematic closed loop](ROS2_CLOSED_LOOP_EVIDENCE.md) and [physical protocol](PHYSICAL_ROBOT_PROTOCOL.md)
- [Prior full English README](https://github.com/panagiotagrosdouli/DynNav/blob/28ccb12b79b71cf1bf22dbbcd31eb9f6aed4aa72/contributions/01_learned_astar/README.md) (immutable historical snapshot)

Publication gates: external sites, prior-art comparison, prospective locked protocol, plateau ranking and matched strong baselines, measured amortized runtime and independent replay, manuscript audit and clean CI ([issue #298](https://github.com/panagiotagrosdouli/DynNav/issues/298)). No files deleted. See the [publication guide](docs/PUBLICATION_GUIDE.md) for what is necessary versus optional.



## Global certified landmark optimization — 2026-12-13 (synthetic pilot)

Extends #350 from a 32-subset pool to all fixed-cardinality subsets of the candidate landmarks via include/exclude branch-and-bound, a strict-f mandatory expansion bound and a subset-zeta transform. Optional A* expansion budgets preserve explicit unresolved candidates and an objective certificate gap. Ties use the smallest numeric subset mask. See [proof and reproduction](docs/GLOBAL_CERTIFIED_LANDMARKS_2026-12-13.md), [implementation](code/global_certified_landmarks.mjs), [regression](tests/test_global_certified_landmarks.mjs), [synthetic evidence](results/global_certified_landmarks_synthetic_2026-12-13.json) and [LiDAR replay CLI](experiments/eval_global_certified_landmarks.mjs).

Executed in isolated JS on 40 synthetic grids: 30720 bound/route checks, 80 exhaustive-winner checks and 400 budget checks. No MIT/Örebro full-space run, new training, independent site, total RAM or native timing result. Calibration BFS and bound-table memory are additional costs. Neural ordering remains an extension point. This does not close the global real-map publication gate.


## Learned global certified ordering — 2026-12-13 (synthetic pilot)

Adds train-only standardized linear and 10-8-1 MLP ensemble scores as optional landmark permutations for the unchanged certified selector. 192 labels from 24 generated training maps; 14 seed-disjoint synthetic evaluation maps, including full 16-landmark spaces at k=4 and k=8. All 84 policy/condition runs recovered the exhaustive calibration winner; 168 budget audits passed. Total A* expansions by method: index 133650; gap 332212; bound_singleton 211391; bound_greedy 332212; linear 297634; mlp 319614. See [protocol and limitations](docs/LEARNED_GLOBAL_ORDER_2026-12-13.md), [implementation](code/learned_global_order.mjs), [experiment](experiments/eval_learned_global_order.mjs), [result/weights](results/learned_global_order_synthetic_2026-12-13.json) and [regression](tests/test_learned_global_order.mjs). No new real-data, physical, timing or RSS claim; CI remains blocked and no merge has occurred.


## Adaptive branch ordering and tie-aware certificates — 2026-12-13 (synthetic pilot)

Optional dynamic sibling priority and certified lexicographic tie pruning extend the global selector without changing default behavior. Three supervised MLPs trained on 2500 branch labels from 20 generated grids; 12 seed-disjoint generated evaluation grids, 72 exhaustive-winner and 144 budget audits passed. Total expansions: original 24234; tie_only 24234; min_mask 24234; lower_bound 24234; greedy_completion 24234; learned 81615. See [proof and protocol](docs/ADAPTIVE_BRANCH_POLICY_2026-12-13.md), [policy](code/adaptive_branch_policy.mjs), [experiment](experiments/eval_adaptive_branch_policy.mjs), [results and weights](results/adaptive_branch_policy_synthetic_2026-12-13.json), [test](tests/test_adaptive_branch_policy.mjs). No RL/GNN, new LiDAR, physical, timing or RSS claim; CI not verified.


## Reinforcement learning for certified branch ordering — 2026-12-13 (synthetic pilot)

Optional binary branchChoice selects visit order only; certified exclusion is unchanged. Episodic REINFORCE learns from actual search-work reward, with a linear Bernoulli policy, 3 seeds, 768 episodes and 23224 binary decisions. On 12 new generated grids, 72 exhaustive-winner and 144 budget audits passed. Total A* expansions: index 17977; min_mask 17977; lower_bound 17984; greedy_completion 17901; random 21981; rl_frozen 17977. See [protocol and limitations](docs/RL_BRANCH_POLICY_2026-12-13.md), [policy](code/rl_branch_policy.mjs), [experiment](experiments/eval_rl_branch_policy.mjs), [results and weights](results/rl_branch_policy_synthetic_2026-12-13.json), [test](tests/test_rl_branch_policy.mjs). No deep RL/GNN, real-data, physical, timing or RSS claim; native CI unverified.


## Graph actor-critic for certified branch ordering — 2026-12-13 (synthetic pilot)

Trainable one-layer graph message passing and actor/critic heads with terminal reward, compared to a matched no-edge ablation and prior frozen linear RL. 12 training maps, 10 new seed-disjoint evaluation maps, 60 exhaustive-winner and 120 budget audits passed. Total A* expansions: index 176532; lower_bound 176532; greedy_completion 176532; linear_rl 176532; noedge_ac 176532; graph_ac 176532. See [protocol](docs/GRAPH_ACTOR_CRITIC_2026-12-13.md), [policy](code/graph_actor_critic.mjs), [experiment](experiments/eval_graph_actor_critic.mjs), [results and weights](results/graph_actor_critic_synthetic_2026-12-13.json), [test](tests/test_graph_actor_critic.mjs). No learned pruning, multi-layer deep GNN, new LiDAR, physical, timing/RSS or green CI claim.


## Anti-collapse graph policy — 2026-12-13 (synthetic pilot)

Zero-bias graph actor-critic with matched terminal/entropy/cost-to-go arms, frozen read-only search telemetry, and a held-out synthetic rooms generator. 12 training maps, 10 evaluation maps, 80 exact winner and 240 budget audits passed in isolated JS. Total A* expansions: index 14185; greedy_completion 14148; random 15520; old_graph 14185; terminal 53621; entropy 53621; step_entropy 53621; step_sampled 15522. See [protocol](docs/ANTI_COLLAPSE_POLICY_2026-12-13.md), [policy](code/anti_collapse_policy.mjs), [experiment](experiments/eval_anti_collapse_policy.mjs), [results and weights](results/anti_collapse_policy_synthetic_2026-12-13.json), [test](tests/test_anti_collapse_policy.mjs). No new real-data, physical, timing/RSS or green CI claim; entropy and action diversity do not establish superiority.


## Hybrid certified policy selection — 2026-12-13 (synthetic pilot)

Counterfactual paired full-policy executions train four MLP ensembles; empirical one-sided calibration margin and conservative fallback to classical greedy completion. 40 training maps, 16 separate calibration maps, 12 evaluation maps including held-out rooms family. 96 exact comparisons and 288 budget audits passed; full-budget aliases share paired evidence. Total expansions: greedy_completion 57418; index 57451; gap 83308; bound_greedy 83308; reverse 701182; ungated 59638; gated 57418; oracle 57256. Gated switches 0/12; calibration margin 64.558050. See [protocol](docs/HYBRID_CERTIFIED_POLICY_2026-12-13.md), [policy](code/hybrid_certified_policy.mjs), [experiment](experiments/eval_hybrid_certified_policy.mjs), [results and weights](results/hybrid_certified_policy_synthetic_2026-12-13.json), [test](tests/test_hybrid_certified_policy.mjs). No probabilistic confidence or slowdown guarantee, new LiDAR, physical, timing/RSS or green CI claim.


## Cardinality-aware certified bounds and strong branching — 2026-12-13 (synthetic pilot)

New optional integer lower bound from truncated submodular rescue coverage, top-r marginal upper bounds and joint query coupling. Strong branching compares feasible child bounds; default selector behavior unchanged. 12 generated maps, 562 internal branch audits (1 strict increases), 60 exact winner checks, 180 budget audits. Total A* expansions: union_fixed 19644; cardinality_fixed 19644; union_strong 19849; cardinality_strong 19849; cardinality_strong_low 19644. See [proof/protocol](docs/CARDINALITY_BOUND_2026-12-13.md), [implementation](code/global_certified_landmarks.mjs), [experiment](experiments/eval_cardinality_bound.mjs), [results](results/cardinality_bound_synthetic_2026-12-13.json), [test](tests/test_cardinality_bound.mjs). Bound lookups and generated nodes reported separately; no new LiDAR, physical, timing/RSS or green CI claim.


## Lossless memory-efficient certified bound storage — 2026-12-13 (synthetic pilot)

Optional adaptive unsigned-width dense tables, constant path-floor queries, sparse rescue masks with bounded direct-mapped cache, and auto selection; original dense32 default preserved. 12 generated maps, 1649664 exact bound equality checks, 48 winner checks and 144 budget checks. Retained typed-byte sum: dense32 1649664; adaptive 76800; sparse 9648; auto 74339. All selector results match exactly. See [proof/protocol](docs/BOUND_STORAGE_2026-12-13.md), [implementation](code/global_certified_landmarks.mjs), [experiment](experiments/eval_bound_storage.mjs), [results](results/bound_storage_synthetic_2026-12-13.json), [test](tests/test_bound_storage.mjs). Typed payload excludes object/temporary memory and RSS; no new LiDAR, physical, timing or green CI claim.


## Native bound-storage component microbenchmark — 2026-12-13

Native Node v22.16.0 Linux measurements: four generated rescue histogram families, 16 landmarks, 24 tables, 1,024 lookups/table, five repetitions and 80 isolated children. 1,966,080 output evaluations with matching per-family SHA-256 digests. Sparse total median 5.507 ms vs simplified dense32 58.799 ms (8 nonzero masks), 15.899 vs 52.701 ms (128), and 167.562 vs 58.545 ms (2,048); constant auto 1.971 vs 62.920 ms. Actual CPU and whole-child peak RSS measurements retained. Component-only, exact copied makeRescueTable function verified by length/FNV; no full checkout, no full A* timing, no new LiDAR or robot run. Dense32 reference omits production counters. See [protocol and limitations](docs/NATIVE_BOUND_STORAGE_2026-12-13.md), [native benchmark](experiments/benchmark_bound_storage_native.mjs), and [measured samples](results/native_bound_storage_2026-12-13.json). No green GitHub CI claim; production default unchanged.


## Hardware-aware storage cost prediction — 2026-12-13

Native component study with 20 generated conditions, 12 training and 8 held-out, 240 isolated Node workers and 5,873,664 evaluated outputs with matching digests. Three six-coefficient nonnegative cost models predict adaptive/sparse0/sparse64 latency; fixed existing auto separately measured. Held-out sum of median times: learned 138.959 ms, auto 230.897 ms, adaptive 225.729 ms, retrospective oracle 138.316 ms. Learned matches oracle mode 7/8 and retains 64.52% fewer typed bytes than auto across these conditions. See [protocol and limitations](docs/HARDWARE_AWARE_STORAGE_2026-12-13.md), [benchmark](experiments/benchmark_storage_policy_native.mjs), [compact results and weights](results/hardware_aware_storage_2026-12-13.json). Exact component excerpt, one hardware environment, synthetic known workload metadata, offline selection from paired measured costs; not integrated online, not full A*, LiDAR, physical or green CI evidence. Default unchanged.


## Online exact storage adaptation — 2026-12-13

Optional online sparse-to-dense promotion based on observed cache-miss scan work and per-query typed-payload cap (including logical transition overlap). Constant floor and exact mask arithmetic preserved; original default unchanged. 412416 grid bound comparisons, 86400 controlled stream comparisons, 60 winner and 180 budget checks; all selector results identical to dense32. See [protocol](docs/ONLINE_STORAGE_2026-12-13.md), [implementation](code/global_certified_landmarks.mjs), [experiment](experiments/eval_online_storage.mjs), [results](results/online_storage_synthetic_2026-12-13.json), [test](tests/test_online_storage.mjs). No learned coefficients used online, no global RSS cap, native timing, real LiDAR, physical or green CI claim.


## Shared-budget certified planner — 2026-12-13

Optional aggregate typed payload cap across query tables, accounting for promotion overlap, plus integrated adaptive landmark planner, exact calibration subset selection and full-ALT fallback on incomplete certification. 1246248 bound comparisons, 36 exact winner checks, 108 budget checks and 540 independent BFS route audits on generated grids. See [protocol](docs/BUDGETED_CERTIFIED_PLANNER_2026-12-13.md), [wrapper](code/budgeted_certified_planner.mjs), [experiment](experiments/eval_budgeted_certified_planner.mjs), [results](results/budgeted_certified_planner_synthetic_2026-12-13.json), [test](tests/test_budgeted_certified_planner.mjs). No learned policy integrated, no global RSS cap, native timing, real LiDAR, physical or green CI claim.


## Recorded-grid shared-budget certified planner — 2026-12-13

Replayed pinned MIT third-floor and Örebro raw logs from original mirrors on existing calibration/test split. 3145728 exact mask/query comparisons, four dense/shared selector matches at 150,000 expansion budget, and independent BFS validation of all reported held-out routes. Certified conditions: 0/4; incomplete selection explicitly falls back to full ALT. See [protocol](docs/RECORDED_BUDGETED_PLANNER_2026-12-13.md), [replay](experiments/eval_recorded_budgeted_planner.mjs), [results](results/recorded_budgeted_planner_2026-12-13.json). Isolated JS execution, previously exposed sites, no native timing/RSS, new physical runs or green CI claim.

The recorded replay yielded no complete global certificate at the fixed 150,000-expansion budget, so all integrated outputs used full ALT. Shared typed bound payload was 9,912 B (MIT) and 7,440 B (Örebro), versus 6,291,456 B each for dense32; landmark distance arrays are excluded. All 1,152 method/condition route checks passed; these reuse 192 site-task rows across cardinalities/methods. Three of four uncertified incumbents beat the earlier finite-pool calibration objective, but none beats full ALT in mean held-out expansions. No native CLI execution or new physical navigation claim.


## Anytime certified navigation — 2026-12-13

In-memory resumable A* and global selector, revalidated warm start, cumulative budgets. 1730 sliced A* comparisons and 360 staged selector checks passed. Recorded MIT/Örebro cold/warm budget curves at 150k/300k/600k; [protocol](docs/ANYTIME_CERTIFIED_2026-12-13.md), [selector](code/anytime_certified_selector.mjs), [replay](experiments/eval_recorded_anytime.mjs), [results](results/recorded_anytime_2026-12-13.json). No persistent checkpoint or native timing/RSS, new independent site, physical or green CI claim.


## Persistent certified navigation — 2026-12-13

Trusted JSON checkpoints preserve active deterministic A* and selector state; exact problem comparison, SHA-256 file envelope and atomic rename helper. 360 synthetic restore round-trips; recorded MIT/Örebro replay to 1.2M expansions, fresh instance per stage, final certificate fields equal uninterrupted runs. [Protocol](docs/PERSISTENT_CERTIFIED_2026-12-13.md), [session](code/persistent_certified_session.mjs), [file helper](code/checkpoint_file.mjs), [results](results/recorded_persistent_2026-12-13.json). Isolated JS results; native cross-process/checksum test supplied but not executed; no adversarial-state validation, power-loss durability, timing/RSS or green CI claim.

Recorded certification result: 2/4 conditions complete at or below 1.2M expansions (MIT k=4 objective 6,394; Örebro k=4 objective 6,107). Both k=8 remain incomplete. Staged restored and uninterrupted runs agree; no held-out speedup claim.


## Off-shortest-path mandatory expansion bound — 2026-12-13

Optional stronger bound based on mandatory expansions outside all shortest paths, combined with original bound. 15360 synthetic bound checks (0 strict improvements), 40 exact winner comparisons; recorded k=8 warm-start curves to 3M expansions and 1,536 BFS-validated method/condition routes, including previous certified k=4 masks. [Proof and protocol](docs/OFF_PATH_BOUNDS_2026-12-13.md), [implementation](code/off_path_bounds.mjs), [replay](experiments/eval_recorded_off_path.mjs), [results](results/recorded_off_path_2026-12-13.json). No native timing/RSS, independent-site, physical or green CI claim.

Recorded update: MIT ALT-8 now fully certified, objective 4,519, at 2,132,954 new expansions; Örebro ALT-8 incomplete [4,018,4,861] at 3M. Total complete certificates 3/4. All 1,536 held-out method/condition routes valid; MIT ALT-8 calibration optimum worsens held-out expansions vs prior finite pool. Targeted detour regression 64/256 strict bound increases. No causal speedup attribution without equal-start ablation.


## Controlled recorded-grid bound ablation — 2026-12-13

Original versus combined off-path bound policy, same revalidated warm mask and budgets within each site, k=8. Final outcomes: MIT third floor: original certified [4519,4519] at 2683753 expansions, combined certified [4519,4519] at 1539240 expansions; Orebro: original certified [4772,4772] at 8479317 expansions, combined certified [4772,4772] at 6651532 expansions. 960 BFS-validated method/task checks on reused recorded test queries. [Protocol](docs/RECORDED_BOUND_ABLATION_2026-12-13.md), [replay](experiments/eval_recorded_bound_ablation.mjs), [results](results/recorded_bound_ablation_2026-12-13.json). Bound policy includes query ordering. No native time/RSS, new independent site, physical or green CI claim.

Complete certification: all four fixed-pool problems now certified. Controlled k=8 original/combined expansions: MIT 2,683,753/1,539,240; Örebro 8,479,317/6,651,532. Identical exact winners under both bound policies; combined expansion reductions 42.65% and 21.56%. Aggregate reduction 26.63%. No elapsed time claim.

## Historical audit snapshot, 2026-12-10

Compare neural cost-to-go with Manhattan A* and Dijkstra.

Verified offline: 36 generated-query method rows on the official real LILocBench map; checkpoint loaded; no learned efficiency advantage. Recorded Dingo ROS replay is separate.

Train on independently sourced real maps; evaluate disjoint sites, cost optimality, expansions and latency.

[C01 experimental scope and outstanding checks](../../docs/RESEARCH_PROGRESS_MATRIX.md#c01)

[Mission results and experimental scope](../../docs/PHASE2_RESULTS.md)
