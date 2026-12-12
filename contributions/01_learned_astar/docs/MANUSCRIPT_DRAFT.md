# When Is Learned Tie-Breaking Worth It? Oracle Headroom and Cross-Site Transfer in Optimal Robotic Grid Search

**Working manuscript — exploratory results, not submission-ready.**

## Abstract
Learning-based guidance can reduce search expansions, but improvements over weak baselines need not persist under strong admissible heuristics or justify neural inference. We study fixed four-neighbor unit-cost grid search with a consistent Manhattan/landmark primary priority and learned secondary rank. An exact-distance diagnostic oracle quantifies attainable tie-breaking headroom. Exploratory experiments on four recorded LiDAR-derived environments (including an uncalibrated raw-pose sensitivity map) compare classical, pairwise learned, lazy and inexpensive tertiary policies. On the additional Örebro site (96 tasks, 12 goal clusters), ALT-16 anchored models trained on Intel or MIT reduce aggregate expansions by 7.01% and 8.72% relative to classic ALT; Euclidean tertiary ranking reduces them by 10.05%. A geometry-only query gate fitted on 144 development queries abstains on all Örebro tasks. Lazy neural ranking reduces inference calls but remains slower than both classical methods in two native Örebro benchmark runs. A Freiburg 079 raw-pose pilot likewise favors Euclidean over both frozen rankers in expansion counts. An oracle-free planner passes 331,776 exhaustive small-grid contract checks including blocked and unreachable endpoints, independently replayed in Node. These results motivate diagnostic evaluation against strong cheap controls; they do not establish learned efficacy or generalization. Independent prospective sites and controlled runtime remain required.

## Introduction
A* with admissible consistent bounds provides a strong exact-search reference. The question is whether learnable secondary guidance can exploit final-plateau opportunities not captured by inexpensive tie-breaking, after accounting for computation. We do not claim first use of ALT, learning, optimal tie-breaking, or lazy evaluation.

## Related work
Goldberg and Harrelson (SODA 2005) established landmark bounds; Asai and Fukunaga (AAAI 2016) and Corrêa et al. (IJCAI 2018) analyze tie-breaking; Tolpin et al. (IJCAI 2013) and Karpas et al. (AIJ 2018) study selective heuristic computation. Yonetani et al. (ICML 2021) use learned cost maps and differentiable search; see [source comparison](NEURAL_ASTAR_COMPARATOR.md). The exact oracle ordering is a unit-cost specialization of Corrêa et al. (2018), Theorem 1; see [prior-art audit](PRIOR_ART_AUDIT.md). No theoretical priority claim. Full systematic review remains pending.

## Methods
Graph: static binary grid with four-neighbor unit-cost moves, no robot footprint. ALT primary f=g+h remains unchanged under tertiary ranking. Exact diagnostic oracle uses goal-distance BFS; not deployable. See [headroom derivation](../PAPER_HEADROOM_STUDY_2026-12-12.md). Learned rank is bounded by 0.25 tanh(score), preserving integer secondary h ordering. Lazy inference scores competing equal-(f,h) entries. See [plateau study](../PLATEAU_RANKING_STUDY_2026-12-12.md). Autonomous planner uses no query oracle and returns ordered paths, with explicit invalid/unreachable outcomes.

## Results
| Örebro ALT-16 method | Mean expansions | Savings vs classic (%) |
|---|---:|---:|
| Classic | 177.67 | 0 |
| Euclidean tertiary | 159.81 | 10.05 |
| Intel frozen rank | 165.22 | 7.01 |
| MIT frozen rank | 162.18 | 8.72 |
| Diagnostic oracle | 144.55 | 18.64 |

Goal-cluster bootstrap intervals (unadjusted, within-site) vs classic: Intel [0.61,13.45]%, MIT [-0.53,17.35]%, Euclidean [2.83,17.91]%. Euclidean remains stronger on this endpoint. See [external pilot](OREBRO_EXTERNAL_PILOT.md). The geometry gate abstains on every task; its result equals Euclidean, not a learned benefit. Warm batch medians per query are approximately 2.81 ms Euclidean, 4.53 ms Intel lazy and 4.55 ms MIT lazy in an unidentified isolated JS environment. No controlled CPU inference. See [query gate](OREBRO_QUERY_GATE.md).

Additional raw-pose Freiburg pilot: 96 tasks, 1,152 searches, classic 162.86 expansions, Euclidean 146.06, Intel rank 159.34, MIT rank 160.08 and oracle 130.03. Map calibration is unverified. Two native Örebro timings on shared AMD EPYC/Node 22.16.0 yield 0.138/0.186 ms/query Euclidean and 0.271–0.322 ms/query lazy learned, with classical ALT 0.163/0.142 ms/query. No ranking of classical runtime because ordering changes across runs. See [four-site synthesis](FOUR_SITE_SYNTHESIS.md) and [native benchmark](NATIVE_OREBRO_BENCHMARK.md).

## Correctness
The independent native exhaustive test matches retained evidence byte-for-byte; see [oracle-free planner](ORACLE_FREE_PLANNER.md). Its finite grid checks do not prove physical robot safety. On the additional map all 576 replayed planner paths match reference cost and are validated; path coordinates stored.

## Limitations and future work
Four exposed sites including raw-pose Freiburg, no preregistered external-site test, map reconstruction/rights not independently audited, native timing on identified but shared hardware, no official Neural A* run, full CI blocked. Timing, calibration and model selection require separate frozen confirmation. See [protocol draft](CONFIRMATORY_PROTOCOL_DRAFT.md).

## Conclusion
The best observed cheap tertiary control has fewer expansions than frozen learned rankers at all four exposed sites. This is descriptive, not prospective selection. The two native timing runs favor both classical methods over learned variants. We cannot conclude that learning is generally ineffective. A publishable diagnostic contribution requires a full novelty audit and independent controlled evaluation.

## Artifact and references
Artifact: C01 within DynNav; final release commit/DOI and manuscript venue not assigned. See [publication guide](PUBLICATION_GUIDE.md) for source provenance, bibliography, replay and release checklist.
