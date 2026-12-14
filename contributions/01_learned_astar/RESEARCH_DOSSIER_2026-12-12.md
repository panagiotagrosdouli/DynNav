# C01 — research dossier: learning beyond strong admissible baselines
# Ερευνητικός φάκελος C01 — μάθηση πέρα από ισχυρές κλασικές ευρετικές

Date: 2026-12-12. **Executed exploratory studies; proposed future confirmation.** Base main bdb61e2d96effa7d024c4455bfe0221173017d49. This supplements rather than replaces native PyTorch, official-map, ROS replay and hardware protocols. No fresh independent site, physical robot execution or current full CI is claimed.

## Research question / Ερευνητικό ερώτημα

Can learned guidance improve an optimal graph search beyond strong classical lower bounds, under cross-site shift and explicit inference/preprocessing/memory budgets? Does its benefit survive stronger baselines, repeated planning workloads and changed maps? The candidate research contribution is a falsifiable integration of learned plateau ranking, budget accounting and cross-site transfer, not invention of A*, ALT or tie-breaking.

## Data and provenance / Πραγματικά δεδομένα

- Intel Research Lab: 910 recorded scans, 81,900 processed rays; 273 x 310 cells, 14,500 free cells.
- MIT CSAIL: 406 recorded scans, 73,486 processed rays; 214 x 224 cells, 16,514 free cells.
- Exact preprocessed mirror commit 5a09426d33afbf64db3a18c85d98af24d18ae11c, YoloPopo/SLAM-Scan-Matching, files DataSet/intel.json (3017aff0d227860e611cff1370e3d43d3d2488be, 3,738,613 bytes) and DataSet/csail.json (70e4652a40b1f28e9f2f221b98655bdeafefc587, 3,293,303 bytes). Retrieved in full through GitHub with reported blob identity and text length checked. Offline CLI independently hashes bytes before evaluation. No raw bytes redistributed.
- Reconstruction: 0.25 m grid, 180-degree inclusive angular assumption, 8 m cap, every second beam, one vote per scan/cell, at least 3 observations and free posterior threshold <=0.35. Unknown/occupied blocked. Derived summaries matched historical evidence exactly. Upstream pose/angle conversion and mirror data rights remain unresolved; see SOURCE_REPLAY_VERIFICATION_2026-12-10.md.
- Real sensor observations are not the same as physically driven alternative routes. Start/goal pairs and BFS targets are computed. No footprint guarantee.
- Independent acquisition candidates: [original Intel/MIT logs and additional 2D laser sites](https://www.ipb.uni-bonn.de/datasets/), [Radish](https://radish.sourceforge.net/), [official LILocBench office](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/) (existing pilot; new independent evaluation not executed here; respect CC BY-NC-SA 4.0). Validate rights and exact hashes before each use. Keep original files outside the repository.

## Mathematical contract

For a fixed undirected four-connected unit-cost graph, let d be shortest-path distance and L a set of reachable landmarks. h_ALT(v,t) = max(h_Manhattan(v,t), max_{l in L}|d(l,v)-d(l,t)|). Triangle inequality gives h_ALT <= d(v,t). Each absolute difference is 1-Lipschitz across edges; a finite maximum of consistent bounds remains consistent. A* ordered by g+h_ALT with any finite secondary ranking only on exact primary ties therefore returns optimal cost on this graph. The learned score need not itself be admissible. This proof assumes correct graph, distances and queue semantics. It is not a safety or dynamic-graph guarantee. Edge deletion leaves old landmark bounds admissible/consistent on surviving edges, whereas new edges can invalidate them; dynamic handling must be tested separately.

## Executed studies / Εκτελεσμένα πειράματα

1. Matched reanalysis: 96 previous generated queries, six methods, 576 search executions, exact BFS cost agreement throughout. ALT-8 vs Manhattan reductions 89.55% MIT and 70.31% Intel. Neural secondary did not improve mean expansions over ALT-8.
2. New goals: 24 new goals per site, three starts each; previous test goals excluded, deterministic seeds 20261212/20261213. 144 generated queries, nine methods, 1,296 searches, all optimal. Nested farthest-first 1/4/8/16 landmarks selected on test graph geometry without test-query labels. Same two sites, not an external holdout or preregistered confirmation.
3. New residual model: two independently trained ridge regressions, 32 training goals x 96 labels each, 6,144 total computed labels. Target (BFS - ALT8)/100. Features: intercept, 11 historic features, ALT/100, (ALT-Manhattan)/100. 300 full-batch gradient steps, fixed seed 1912/1913, L2 penalty. Secondary key ALT+100*max(0,predicted residual). Training is on the opposite site; same 144 exposed test queries reused. Ten methods, 1,440 searches, all optimal; nine methods repeat study 2. Retain all weights and training losses. No native PyTorch training in this turn. Residual model calls are linear predictions, not neural-network inference.
4. Goal-cluster bootstrap: 10,000 resamples of 24 goals per site; paired differences method minus baseline, exploratory percentile 95% intervals. No independent site-level inference or multiplicity correction.

| Method (new queries) | MIT mean expansions | Intel mean expansions |
|---|---:|---:|
| Manhattan | 2077.92 | 236.40 |
| Neural tie | 2055.28 | 240.13 |
| ALT-4 | 607.44 | 124.96 |
| ALT-8 | 295.33 | 116.29 |
| ALT-16 | 215.92 | 101.26 |
| ALT-8 + old neural | 373.00 | 134.86 |
| ALT-8 + new residual | 300.96 | 108.94 |

Residual minus ALT-8: MIT +5.625 [−15.83, 30.35], Intel −7.347 [−15.65, 0.56]. Neither interval excludes zero. No robust learned advantage demonstrated. ALT-16 minus Manhattan: MIT −1862 [−2628.76, −1178.32], Intel −135.14 [−296.07, −32.76]. Classical ALT reduces expansions, not necessarily wall-clock time.

Preprocessing expansion proxy break-even Q=ceil(k*component_size/(mean Manhattan expansions - mean ALT expansions)). Counts BFS and A* expansions as equal, excludes landmark selection overhead, per-node work and memory. Not a runtime estimate. Q for k=1/4/8/16: MIT 31/43/70/134; Intel 300/288/534/950. ALT-16 tables alone: 3,067,904 and 5,416,320 bytes. Report all costs before claiming acceleration.

## Research questions and proposed experimental acceptance gates

| RQ | Testable question | Required experiment / gate |
|---|---|---|
| RQ1 | Search guidance beyond ALT? | Paired ALT vs learned ALT on held-out sites; no benefit claim unless paired expansions and end-to-end amortized time improve. |
| RQ2 | Exact or bounded path cost? | BFS/Dijkstra oracle, valid path certificates, consistency checks, zero mismatches for exact modes; separately label bounded-suboptimal FOCAL/Weighted A*. |
| RQ3 | Cross-site transfer? | At least three disjoint acquisition sites, no target leakage, map/site-level holdout, predeclare sampling and hyperparameters. |
| RQ4 | Effective amortization? | Warm/cold model loading and landmark preprocessing, CPU/GPU, repeated randomized-order timings, p50/p95/p99, memory and inference calls; workload Q sweep. |
| RQ5 | Better targets? | Compare raw cost, residual above admissible bound, pairwise plateau ranking, obstacle detour targets; matched training budget and seed sweeps. |
| RQ6 | Architecture benefit? | Linear vs MLP vs CNN/U-Net vs GNN vs transformer; report parameters, inference and training costs; no architecture claim without matched controls. |
| RQ7 | Calibration and OOD? | Quantile/conformal risk calibration on separate sites, abstention and classical fallback; marginal coverage is not deterministic admissibility. |
| RQ8 | Landmark choice? | Fixed farthest-first vs random vs learned landmark selection, same k/memory; train only on disjoint sites and compare preprocessing. |
| RQ9 | Dynamic replanning? | Timestamped independently recorded map changes, compare repeated A*, LPA*, D* Lite; explicitly mark injected synthetic changes as stress controls. Test stale-distance invalidation after edge insertion. |
| RQ10 | Geometry/footprint robustness? | Map resolutions, obstacle inflation, 8-neighbour weighted geometry, independent collision and footprint checks, prove or revise bound. |
| RQ11 | Hardware navigation? | Actual commissioned robot, ROS2/Nav2, synchronized LiDAR/odom/TF/cmd_vel and goal outcomes, independent footprint safety review and emergency stop, existing PHYSICAL_ROBOT_PROTOCOL.md. Zero verified physical trials. |
| RQ12 | Recoverability-aware transfer to DynNav core? | Extend cost representation to augmented history state only after formal bound proof; compare exact core oracle and action-triggered execution, distinguish C01 from C04. |
| RQ13 | Resource budget under workload? | Adaptive landmark count/lazy evaluations/caching; map hash invalidation, explicit cache hit/miss and cold-start comparisons. |
| RQ14 | Generalization to unfamiliar environments? | Prospective third-site protocol, unreachable tasks, map noise, long-range topology and unknown-space handling; report failures not just reachable queries. |

Confirmatory protocol proposal: freeze acquisition, hashes, map splits, seeds, training budgets, primary paired endpoint (end-to-end amortized CPU time at declared query count), secondary expansions and memory, exact-cost/path-validity gate; use goal/site-clustered analysis as appropriate and predeclare multiplicity. Estimate required independent sites from pilot variability; two sites are insufficient for broad generalization. Do not select hyperparameters or stop based on confirmation outcomes. This dossier is not yet a registered protocol.

## Related work / Βιβλιογραφία

- Goldberg & Harrelson (2005), Computing the Shortest Path: A* Search Meets Graph Theory, SODA. https://www.microsoft.com/en-us/research/publication/computing-the-shortest-path-a-search-meets-graph-theory-2/
- Yonetani et al. (2021), Path Planning using Neural A* Search, ICML. https://proceedings.mlr.press/v139/yonetani21a.html
- On Using Admissible Bounds for Learning Forward Search Heuristics (IJCAI 2024). https://doi.org/10.24963/ijcai.2024/747
- Learning Admissible Heuristics for A*: Theory and Practice (2025 preprint). https://arxiv.org/abs/2509.22626
- Lazy incremental search for efficient replanning with bounded suboptimality guarantees. https://doi.org/10.1177/02783649241227869
- Scalable and generalizable path planning for robotic navigation using transformer-based heuristic learning. https://www.sciencedirect.com/science/article/pii/S0020025526000800
These are starting points, not proof of novelty. A formal literature matrix and independently checked bibliography remain necessary.

## Reproduction commands

Download pinned mirror source files to a directory retaining DataSet/ paths, subject to terms. From this contribution directory, run:
```bash
node experiments/eval_alt_neural_reanalysis.mjs results/cross_site_neural.json /path/to/mirror results/alt_neural_reanalysis_2026-12-12.json
node experiments/eval_alt_fresh_queries.mjs results/cross_site_neural.json /path/to/mirror results/alt_fresh_queries_2026-12-12.json
node experiments/eval_alt_residual_learning.mjs results/cross_site_neural.json /path/to/mirror results/alt_residual_learning_2026-12-12.json
node experiments/audit_alt_goal_clusters.mjs results/alt_residual_learning_2026-12-12.json
```
The evaluation functions ran in an isolated JS environment with actual fetched data. Standalone Node CLI replay and full repository CI are unverified. No raw data, physical execution, timing result, independent laboratory replication or deployment readiness is asserted.

## Ελληνική σύνοψη

Η συνεισφορά C01 εξετάζει εάν η μάθηση προσφέρει πρόσθετο όφελος έναντι ισχυρών κλασικών ευρετικών, διατηρώντας βέλτιστο κόστος διαδρομής. Τα νέα πειράματα χρησιμοποιούν πραγματικές καταγραφές LiDAR από Intel και MIT, αλλά υπολογισμένες διαδρομές και ετικέτες BFS, όχι φυσικές αποστολές. Ο ALT είναι σαφώς αποδοτικότερος ως προς επεκτάσεις κόμβων, ενώ η νέα υπολειμματική παλινδρόμηση δεν παρουσιάζει στατιστικά τεκμηριωμένο πλεονέκτημα έναντι ALT-8. Χρόνος εκτέλεσης, ανεξάρτητοι χώροι, δυναμικές μεταβολές, νέα μοντέλα και φυσική εκτέλεση παραμένουν ξεχωριστά ερευνητικά στάδια. Δεν αποκρύπτονται αρνητικά αποτελέσματα και δεν διεκδικείται πρωτοτυπία χωρίς έλεγχο της βιβλιογραφίας.
