# C01 paper track — Quantifying the Headroom of Learned Tie-Breaking in Optimal Robotic Grid Search

2026-12-12. Exploratory real-recorded-map results, not a submission-ready paper. Base main ba2aaf3e34a4221bd155e29fcc5ed4fde95f32f8.

## Literature and novelty boundary

- Goldberg and Harrelson (SODA 2005), Computing the Shortest Path: A* Search Meets Graph Theory, https://www.microsoft.com/en-us/research/publication/computing-the-shortest-path-a-search-meets-graph-theory-2/ — ALT is an established admissible landmark baseline, not a DynNav invention.
- Yonetani et al. (ICML 2021), Path Planning using Neural A* Search, https://proceedings.mlr.press/v139/yonetani21a.html — differentiable search and learned guidance precede C01. Compare against official implementation under matched data and compute; not yet reproduced.
- Asai and Fukunaga (AAAI 2016), Tiebreaking Strategies for A* Search: How to Explore the Final Frontier, https://doi.org/10.1609/aaai.v30i1.10071 — plateau/tie-breaking importance established, particularly in zero-cost domains.
- Corrêa, Pereira and Ritt (IJCAI 2018), Analyzing Tie-Breaking Strategies for the A* Algorithm, https://www.ijcai.org/proceedings/2018/655 — optimal-expansion tie-breaking and cost adaptation already studied. The unit-cost expression below is an explicit specialization/diagnostic, not claimed as a new general theorem or optimal-expansion algorithm.
- Expansion Counts under Standard A* Tie-Breaking Strategies on the Final Plateau (September 2026 preprint), https://arxiv.org/abs/2609.23293 — direct recent theoretical overlap; compare full assumptions and results before claiming novelty.
- Karpas et al. (Artificial Intelligence 2018), Rational Deployment of Multiple Heuristics in Optimal State-Space Search, https://doi.org/10.1016/j.artint.2017.11.001 — selective and lazy heuristic evaluation precedents, so gating alone is not novel.
- On Using Admissible Bounds for Learning Forward Search Heuristics (IJCAI 2024), https://www.ijcai.org/proceedings/2024/747 — admissible bounds as lower bounds of a learned distribution, not a deterministic admissibility guarantee for the learned point prediction.
- Learning Admissible Heuristics for A*: Theory and Practice (ICLR 2026), https://proceedings.iclr.cc/paper_files/paper/2026/hash/7f3b25e39e0f0330435d1ffc1d6fa193-Abstract-Conference.html — constrained training and generalization analysis; compare rather than claim first admissible learning method.
- Koenig, Likhachev and Furcy (2004), Lifelong Planning A*, https://publications.ri.cmu.edu/lifelong-planning-a; Koenig and Likhachev (2002), D* Lite, https://publications.ri.cmu.edu/d-lite — dynamic incremental baselines required for replanning claims.

Publisher full text of Corrêa et al. (2018), Theorem 1 checked: with unit costs, h*epsilon=(1+epsilon)d, hence g+h*epsilon is order-equivalent to C01's (g+d,d) for sufficiently small epsilon. The diagnostic oracle is a specialization of prior art, not a new optimal-expansion strategy. See [prior-art audit](docs/PRIOR_ART_AUDIT.md). Full systematic review and official baseline reproduction still required. Proposed distinctive empirical question: quantify oracle-achievable tie-break headroom, realized learned benefit and overhead jointly under strong landmark bounds, map/site shift and recorded-map workloads; not a first-ever claim.

## Formal audit (fixed four-neighbor unit-cost undirected grid)

Let C=d(s,t), f*(v)=d(s,v)+h(v), and M={v:f*(v)<C}. Assume h consistent, h(t)=0, reachable endpoints, standard A* with stale-entry rejection, exact primary priority and goal counted as an expansion. Every vertex of M must be expanded; consistency ensures its optimal-g path has primary priorities below C. Every remaining expanded vertex has f=C. Let m=max{d(s,v): v in M and d(s,v)+d(v,t)=C}, with m=-1 when the set is empty. Any optimal path visits a suffix of C-m plateau vertices (counting goal) or more: its last strictly-below-C vertex lies no later than m, and f* along an optimal path is nondecreasing. Thus N >= |M|+C-m. The bound is attainable by a tie-break with access to exact goal distances: after all mandatory nodes, prioritize smaller g+d(v,t), then smaller d(v,t). There is an optimal-frontier entry at depth m+1 (or the start if m=-1); the deepest optimal entry is selected, and its next optimal successor remains at f=C. Induction reaches the goal without extra plateau pops. This diagnostic oracle uses BFS from both endpoints, has substantial hidden computation, is not a deployable heuristic, and is not a runtime bound. Scope excludes inconsistent primary heuristics, zero-cost edges, changing maps, and weighted edges. Related prior optimal-expansion theory must be compared before novelty claims.

Define headroom H=N_classic-N_oracle>=0. Any secondary ranking under the same primary cannot save more than H expansions. For H=0, no tie-break can improve expansion count. A runtime benefit additionally requires savings in node processing to exceed ranking overhead; expansion counts cannot determine that threshold in milliseconds.

## New experiments actually executed

Reconstructed both full pinned preprocessed LiDAR inputs (910 Intel, 406 MIT scans) using the existing reconstruction policy; source blob identities and lengths checked. Reused the exposed 144 generated queries (72/site), four landmark budgets 0/4/8/16 and four tie rules (classical lower h, FIFO, existing neural, exact oracle). 576 query-budget combinations, 2,304 search executions. All costs match BFS; all strictly-below-C counts match M; all oracle counts match the analytical lower bound exactly; classical and neural counts reproduce previous report. No new independent site, timing or physical trials.

| Site | Landmarks | Classical mean | Oracle mean | Maximum expansion saving | Zero-headroom queries /72 |
|---|---:|---:|---:|---:|---:|
| MIT | 0 | 2077.92 | 2042.64 | 1.70% | 25 |
| MIT | 4 | 607.44 | 512.86 | 15.57% | 14 |
| MIT | 8 | 295.33 | 227.97 | 22.81% | 19 |
| MIT | 16 | 215.92 | 167.15 | 22.58% | 26 |
| Intel | 0 | 236.40 | 190.39 | 19.46% | 27 |
| Intel | 4 | 124.96 | 95.14 | 23.86% | 35 |
| Intel | 8 | 116.29 | 88.71 | 23.72% | 37 |
| Intel | 16 | 101.26 | 76.69 | 24.26% | 47 |

The strongest bound does not monotonically remove all relative headroom: mandatory fraction falls, while absolute headroom and query-level opportunity vary. Existing neural tie loses on both sites for ALT-8 and ALT-16. This supports studying opportunity prediction, not claiming learned efficacy.

New exploratory cross-site policy: eight ridge models (four budgets x two folds), train on opposite site's 72 matched query outcomes per budget, 500 full-batch steps, coordinate-difference features only, choose old neural if predicted relative expansion savings >5%, otherwise classical. Threshold chosen after prior exploratory results; no target oracle used as feature. Offline replay, not new search or timing. Manhattan selection reduces expansions 0.34% MIT and 4.13% Intel. ALT-8 selection increases MIT expansions 9.47%, selects classical for every Intel query. No transferable learned gating advantage beyond ALT established.

## Answers to existing research questions

| RQ | Current evidence-based answer | Next acceptance |
|---|---|---|
| 1 strong baseline | ALT outperforms current learned tie in expansion count; no learned advantage established | Compare official Neural A*, ALT and selective methods with matched budgets |
| 2 optimality | Exact primary + finite tie rank preserves optimality under stated graph assumptions; all new tests match BFS | Path certificate, weighted graph extension separately |
| 3 transfer | Two-site transfer negative/mixed; no population inference | External sites and prospectively frozen splits |
| 4 computation | Expansion/preprocessing/memory measured or counted separately; runtime unknown for new methods | Cold/warm randomized timings, p95, amortized workload |
| 5 target | Residual ridge inconclusive; new oracle headroom diagnostic | Pairwise plateau rank trained on opposite sites, independent evaluation |
| 6 architecture | No comparative CNN/GNN/Transformer evidence | Matched training and inference budgets, strong baselines |
| 7 uncertainty | Not solved; calibration does not prove deterministic admissibility | Independent calibration, abstention and OOD test |
| 8 landmarks | Farthest-first 1/4/8/16 executed; no learned selection validation | Random/graph-aware/learned selection with equal budget |
| 9 dynamic | Not answered by static maps | Timestamped map evolution plus LPA*/D* Lite |
| 10 footprint | Point-cell graph only | Inflated maps, verified geometry and footprint |
| 11 hardware | Zero verified C01-controlled physical trials | Approved physical protocol, ROS trace and safety |
| 12 recoverability | No transfer established | Augmented-state oracle and cost bound proof |
| 13 adaptive compute | Workload expansion proxy and selective policy replay; negative ALT transfer | Runtime-cost-aware gating and cache invalidation |
| 14 OOD | Two known sites and generated reachable tasks only | New sites, unreachable tasks and sensor uncertainties |

## New paper-specific questions and prospective falsification

P1. Can observable, cheap query/topology features predict whether H is large enough to justify inference? Train on multiple sites, calibrate on separate sites, predict on locked external sites; compare no gate, learned gate, oracle gate and simple distance threshold. Primary paired endpoint end-to-end amortized CPU time at fixed workload, exact-cost/path-validity gate.

P2. Does training on plateau ranking rather than cost regression improve fraction of attainable headroom recovered? Compare pairwise ranking, residual regression, existing MLP, classical and FIFO. Use oracle optimal-frontier membership as training-only labels. Evaluate savings divided by headroom only on H>0 and also report absolute expansions, harm on H=0 and inference calls.

P3. How do landmark strength, topology and workload affect H and attainable benefit? Factorial k, map/site, path length and workload; include precomputation, memory and rank costs; separate within-site cluster inference from site-level inference. The null is no meaningful time advantage over best classical configuration.

P4. Can a conservative gate abstain under distribution shift without losing cost optimality? Primary consistency guarantees cost, not efficiency. Measure false activation, regret, worst-group harm and calibration under unseen sites. Use frozen thresholds, do not tune on test outcomes.

P5. Does recorded map evolution alter headroom and invalidate cached potentials? Separate timestamped evidence from injected perturbation controls; compare rebuilding, LPA*, D* Lite, and certified cache reuse. No physical change inference from map reconstruction alone.

Proposed title: When Is Learned Tie-Breaking Worth It? Oracle Headroom and Cross-Site Transfer in Optimal Robotic Grid Search. Publication gate: full prior-art comparison, independently acquired sites/rights and calibration, preregistered primary endpoint and workload, measured CPU times, official baseline reproduction, path validity and clean full CI. Negative results are publishable candidates, not a guarantee of acceptance.

## Reproduction and CI

From contribution directory:
```bash
node experiments/eval_tiebreak_headroom.mjs results/cross_site_neural.json results/alt_residual_learning_2026-12-12.json /path/to/pinned/mirror results/tiebreak_headroom_2026-12-12.json
node experiments/eval_cross_site_tiebreak_policy.mjs results/tiebreak_headroom_2026-12-12.json
```
Functions executed in isolated JS; standalone Node CLI and native CI unverified. Full source bytes not redistributed; upstream calibration/rights remain unresolved. Main CI 48947643610, documentation 48947643624 and smoke 48947643726 failed before steps with empty runner names across nine jobs (issue #298). No test bypass, no billing or runner trust changes. Do not merge as validated release.

## Ελληνική σύνοψη

Η νέα υποψήφια μελέτη δεν ισχυρίζεται ότι επινοεί το tie-breaking ή τον ALT. Μετρά το ανώτατο περιθώριο μείωσης επεκτάσεων για δεδομένη συνεπή ευρετική, συγκρίνει την υπάρχουσα μάθηση με ακριβή διαγνωστικό oracle και ελέγχει επιλεκτική ενεργοποίηση σε διαφορετικό χώρο. Η μάθηση δεν ξεπερνά σταθερά τον ισχυρό κλασικό αλγόριθμο. Χρειάζονται ανεξάρτητοι χώροι, πραγματικές μετρήσεις χρόνου, πλήρης βιβλιογραφική σύγκριση και κλειδωμένο πρωτόκολλο προτού υποβληθεί paper.
