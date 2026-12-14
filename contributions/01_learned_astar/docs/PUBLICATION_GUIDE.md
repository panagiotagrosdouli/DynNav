# C01 publication and repository guide

**Status: exploratory research artifact; not ready for submission or validated deployment.** This guide narrows the paper scope, not the broader DynNav programme. Historical files remain in place to preserve reproducibility, external links and existing workflows.

## Latest experimental update

See [executed plateau study](../PLATEAU_RANKING_STUDY_2026-12-12.md). The planned pairwise ranker, anchored and lazy variants, six cheap deterministic tertiary baselines, exploratory warm timings and exhaustive small-grid controls have now been executed. Negative findings: best observed cheap controls dominate learned anchored expansion counts in all six site-budget comparisons, and classical ALT is faster than lazy rank at equal k. These are exploratory on exposed sites and unknown timing hardware, not confirmatory. The original inventory is a historical snapshot; it does not include subsequent new experiment files.

## One paper, three questions

Candidate title: *When Is Learned Tie-Breaking Worth It? Oracle Headroom and Cross-Site Transfer in Optimal Robotic Grid Search.*

| Priority | Question | Required evidence | Present status |
|---|---|---|---|
| P0 | How much can tie-breaking improve a fixed consistent primary heuristic? | Scoped derivation, direct prior-art comparison, exhaustive small-graph checks, real-map oracle audit | Derivation and 576 query-budget checks retained; novelty not established |
| P0 | Does learned plateau ranking beat strong classical tie-breaking across independent sites? | Classical ALT, FIFO, existing MLP, residual regression, at least one plateau-rank model and official Neural A* comparator where comparable; fixed training budgets and locked site splits | Two-site exploratory plateau-rank training executed; cheap controls dominate; independent confirmation not executed |
| P0 | Does any improvement survive total compute cost? | Paired end-to-end CPU time including preprocessing/inference, memory and amortization at a fixed workload; confidence intervals and failures | Exploratory warm wall-clock comparison executed; independent native CPU, memory, cold and amortized timing pending |

P1 (only if needed): simple gating, alternative landmark selection and calibration as targeted ablations. P2 / out of scope for this static-grid paper: architecture zoo (CNN/GNN/Transformer without a specific hypothesis), dynamic replanning, C04 recoverability, physical actuation. These are worthwhile separate research tracks; do not make unsupported claims about them or make them blockers for a narrowly scoped offline paper.

## Where to start

| Role | Canonical paths |
|---|---|
| Problem, theory, RQ answers, paper boundary | [Paper study](../PAPER_HEADROOM_STUDY_2026-12-12.md), [research dossier](../RESEARCH_DOSSIER_2026-12-12.md) |
| Provenance | [Source replay verification](../SOURCE_REPLAY_VERIFICATION_2026-12-10.md), [native report](../NATIVE_PYTORCH_CROSS_SITE_2026-12-10.md) |
| Exploratory experiment code | [ALT reanalysis](../experiments/eval_alt_neural_reanalysis.mjs), [fresh-query comparison](../experiments/eval_alt_fresh_queries.mjs), [residual model](../experiments/eval_alt_residual_learning.mjs), [headroom](../experiments/eval_tiebreak_headroom.mjs), [selection](../experiments/eval_cross_site_tiebreak_policy.mjs) |
| Paper-facing results | [Headroom](../results/tiebreak_headroom_2026-12-12.json), [policy](../results/cross_site_tiebreak_policy_2026-12-12.json), [cluster statistics](../results/alt_goal_cluster_statistics_2026-12-12.json), [integrity audit](../results/paper_evidence_integrity_2026-12-12.json) |
| Independent implementation / historical baseline | [Native PyTorch model](../code/learned_heuristic.py), [native evaluation](../experiments/eval_native_cross_site.py), [native reference CSV](../results/native_cross_site_trials.csv) |
| Supporting external site pilots | [LILocBench](../REAL_DATA_PROTOCOL.md), [IntelX spatial holdout](../AUTHENTIC_INTELX_SPATIAL_HOLDOUT.md) |
| ROS and physical boundary | [ROS replay](../REAL_ROS2_EXECUTION_REPORT.md), [closed-loop simulation](../ROS2_CLOSED_LOOP_EVIDENCE.md), [physical protocol](../PHYSICAL_ROBOT_PROTOCOL.md) |
| All files | [Machine-readable inventory](file_inventory_2026-12-12.json) |

Inventory snapshot at 28ccb12b79b71cf1bf22dbbcd31eb9f6aed4aa72: 107 files, including 26 core/reference, 11 supporting real-data pilots, 17 robotics extensions, 5 integrity/regression, 48 historical controls or optional methods. Counts refer to pre-reorganization PR head, not the current tree. No physical moves or deletions are proposed: 14 binary model/data artifacts and repeated historical trial CSVs may still be dependencies of old scripts, tests and workflows. A future physical archive migration requires whole-repo reference/dependency checks, link updates and regression tests; not safe while CI is blocked. The two original long READMEs remain accessible at the pinned revision: [English](https://github.com/panagiotagrosdouli/DynNav/blob/28ccb12b79b71cf1bf22dbbcd31eb9f6aed4aa72/contributions/01_learned_astar/README.md), [Greek](https://github.com/panagiotagrosdouli/DynNav/blob/28ccb12b79b71cf1bf22dbbcd31eb9f6aed4aa72/contributions/01_learned_astar/README_GR.md).

## Reproducibility tiers

1. **Retained evidence integrity:** run the small report verifier; recomputes 576 matched query-budget records, 2,304 search records and 576 policy records from stored outputs. Rejects inconsistent totals or costs, duplicate queries, altered policy selection. This is not a new experiment or a proof that raw input data were authentic.
2. **Raw-source replay:** download the two exact pinned preprocessed source files with permissions verified; use the commands in the paper study and research dossier. These runners hash source bytes and compare retained output. The isolated JS evaluation functions ran, but independent standalone Node replay remains pending.
3. **Native replay:** use the separately documented PyTorch path and exact checkpoint checks. Do not mix the JS 11-16-16-1 and native PyTorch 11-64-64-1 experiments.
4. **Prospective confirmation:** independent new sites, frozen data and experiment protocol, full timing and baselines. Do not present current Intel/MIT tasks as fresh confirmation.
5. **Physical robot:** optional for the narrowly scoped graph-search paper, mandatory for physical efficacy claims; follow separate approved protocol.

## Proposed confirmatory protocol — not registered or executed

- Data: identify and license multiple distinct physical acquisition sites; record immutable source revisions and SHA-256, sensor frames/time, map derivation, occupancy and unknown rules, resolution; assign whole sites to train/calibration/test before querying results. Intel and MIT remain development data. Existing IntelX and LILocBench have been exposed and are supporting controls, not blind test sites. Number of new sites determined by pilot variability and target precision; no universal generalization from two sites.
- Task sampling: freeze goal clusters, reachable/unreachable strata, path-length ranges, seeds and query counts; preserve all failures and excluded rows with reasons. Never use BFS labels in deployable test-time ranking.
- Methods: Dijkstra/BFS oracle, strong Manhattan tie-break, ALT with fixed landmark budgets, FIFO tie ablation, old MLP, residual ridge, one plateau-aware ranker and official Neural A* under documented compatible inputs/objectives. Diagnostic exact tie oracle is not a deployable competitor. Select best classical comparator on development sites, not on held-out outcomes.
- Primary endpoint: paired total CPU wall-clock per query at a declared workload Q (including apportioned map preprocessing, model initialization and query-time inference). Choose Q and practical minimum improvement before opening test outcomes. Secondary: expansion counts, headroom recovered, harm on H=0, path costs, peak memory, inference calls, failure rate, p95; report cold and warm runs separately and randomize method order.
- Validity: every exact search must return an optimal cost and valid path, or correctly report unreachable. Separate path/footprint validity from physical safety. Baselines with different guarantees must be labeled.
- Statistics: paired effects, site and goal clusters, confidence intervals, effect sizes and multiplicity plan; no treating 2,304 search rows as independent observations. Do not claim learned improvement unless the primary endpoint and exact-cost gate pass; retain negative outcomes and consider a diagnostic/negative-result paper only if novelty and external validation support it.
- Reproducibility: capture source/model/config hashes, hardware, software versions, per-query results, commands and full CI. Freeze a tagged revision and manuscript-to-result mapping after a clean independent replay. Venue and target article format not chosen.

## Release checklist

- [x] Scope separated from historical/robotics work; complete pre-organization file inventory.
- [x] Existing exploratory evidence and negative results retained.
- [x] Stored-results verifier executed in isolated JavaScript; five deliberately corrupted report cases rejected.
- [ ] Standalone Node verifier and raw-source replay on a clean independent checkout.
- [ ] Current native Python/ROS/website and documentation CI green; investigate [issue #298](https://github.com/panagiotagrosdouli/DynNav/issues/298), do not skip checks.
- [ ] Prior-art full-text comparison and novelty determination.
- [ ] Confirm data licenses and upstream calibration/provenance; independent external acquisitions.
- [ ] Freeze confirmatory protocol, run prospective plateau-rank and cheap-control comparisons and controlled timed benchmark.
- [ ] Independent path validation, statistical audit, manuscript, release citation and tag.

A green integrity check does not imply a green CI, positive learning result, physical validation or publication readiness.

## External pilot and autonomous planner follow-up

[Örebro](OREBRO_EXTERNAL_PILOT.md), [query gate](OREBRO_QUERY_GATE.md), [oracle-free planner](ORACLE_FREE_PLANNER.md), [official comparator source audit](NEURAL_ASTAR_COMPARATOR.md), [prospective protocol draft](CONFIRMATORY_PROTOCOL_DRAFT.md), and [manuscript draft](MANUSCRIPT_DRAFT.md). One additional exposed site; no learned advantage against Euclidean. Exact standalone synthetic planner test now independently replayed; full source and CI still pending.

## Follow-up: Freiburg and native performance

[Raw-pose Freiburg sensitivity](FREIBURG079_RAW_POSE.md), [native Örebro timing and RSS](NATIVE_OREBRO_BENCHMARK.md), [four-site descriptive synthesis](FOUR_SITE_SYNTHESIS.md) and [prior-art equivalence audit](PRIOR_ART_AUDIT.md). Four exposed recorded sites, not confirmatory. Exact oracle ordering is an established unit-cost specialization of Corrêa et al. (2018) Theorem 1. The native benchmark uses a transferred derived map, not full raw-source replay. Full CI, corrected external acquisitions, official Neural A* and prospective testing remain open.
