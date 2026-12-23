# When Does Learned Guidance Help Optimal A* Search? A Cross-Site Evaluation Against Strong Admissible Heuristics

Working manuscript — exploratory results, not submission-ready. Author list and affiliations pending.

## Abstract
Learned search guidance can reduce node expansions, but comparisons against weak heuristics may overstate its practical benefit. We investigate learned tertiary ranking under an exact A* priority with landmark-based admissible bounds. On 144 generated queries across two occupancy grids reconstructed from recorded Intel and MIT laser scans, anchored learned ranking reduces expansions relative to FIFO tie-breaking in several settings, but does not outperform the best observed inexpensive tertiary control in any of six site–landmark comparisons. Lazy evaluation reduces inference calls by 40.99–57.14% relative to eager ranking, yet remains slower than classical search in all six exploratory warm-timing comparisons. Exhaustive finite-grid tests support implementation correctness. These results motivate stronger baseline selection and prospective resource-aware evaluation rather than a claim of neural acceleration.

## 1. Introduction
We ask whether learning adds measurable value after strong admissible landmark heuristics and cheap tie-breaking are available. Our contributions are a diagnostic comparison, an explicit optimality contract, and an evaluation of eager versus lazy learned ranking. We do not claim invention of A*, landmark heuristics, tie-breaking or lazy heuristic computation.

## 2. Related work
Compare Hart, Nilsson and Raphael (1968), Goldberg and Harrelson (2005), Corrêa et al. (2018), Tolpin et al. (2013), Karpas et al. (2018), and Yonetani et al. (2021). Full bibliographic verification and a systematic novelty matrix remain pending. See ../RESEARCH_DOSSIER_2026-12-12.md and ../PLATEAU_RANKING_STUDY_2026-12-12.md.

## 3. Method
On a fixed finite undirected four-connected unit-cost graph, use h(v)=max(Manhattan(v,t), max_l |d(l,v)-d(l,t)|), with landmarks in the relevant connected component. Each bound is consistent by the triangle inequality, and their maximum remains consistent. A* selects minimum f=g+h, with secondary priority h+alpha*tanh(s) and deterministic serial tie-breaking. For integer h and 0<=alpha<1/2, distinct h values retain their ordering. With correct relaxation, nonnegative costs and termination when the goal is selected, the secondary ranking cannot alter optimal path cost. This is not a dynamic-map or physical safety theorem.

The ranker is a 12-12-1 tanh network trained on opposite-site generated queries with pairwise logistic loss, using plateau membership and shortest-path membership labels computed from graph distances. Lazy ranking evaluates the same deterministic secondary expression only when multiple live candidates compete within the best (f,h) bucket. Under identical successor order, relaxation, stale-entry handling and serial tie-breaking, selection equivalence follows inductively. The proof concerns the specified algorithm, not arbitrary implementations.

## 4. Data and experimental design
Intel: 910 recorded scans, 81,900 processed rays; MIT: 406 scans, 73,486 processed rays. Reconstruction uses 0.25 m cells, unknown space blocked. The two sites are exposed development environments, not independent confirmation. The 144 queries comprise 24 goals and three starts per goal per site. Source mirror provenance, reconstruction assumptions and unresolved data rights are documented in ../SOURCE_REPLAY_VERIFICATION_2026-12-10.md. Generated paths and labels are not physical robot trajectories.

Compare classical ALT with 4, 8 and 16 landmarks, anchored learned rank and inexpensive tertiary preferences. Report expansions, exact BFS cost agreement, path validity, inference calls and warm batch timing. Goal-cluster percentile bootstrap intervals are exploratory; no site-population inference or multiplicity adjustment.

## 5. Results
Values transcribed from ../PLATEAU_RANKING_STUDY_2026-12-12.md; not newly executed.

| Site | k | Classical expansions | Learned anchored | Best observed cheap control | Classical ms/query | Lazy ms/query |
|---|---:|---:|---:|---:|---:|---:|
| MIT | 4 | 607.44 | 638.33 | 587.31 | 3.88 | 7.31 |
| MIT | 8 | 295.33 | 312.90 | 283.61 | 2.48 | 4.78 |
| MIT | 16 | 215.92 | 207.01 | 205.11 | 2.78 | 4.50 |
| Intel | 4 | 124.96 | 102.83 | 99.19 | 1.36 | 2.35 |
| Intel | 8 | 116.29 | 93.86 | 92.13 | 1.50 | 2.29 |
| Intel | 16 | 101.26 | 82.40 | 79.29 | 1.71 | 2.49 |

The cheap-control minimum is post hoc, not a prospectively selected comparator. Timing values are medians of batch duration divided by query count, not individual latency medians. Across the round, 16,416 real-map search executions include repeated methods and warmups. The exhaustive 3x3 synthetic study reports 72,768 executions with exact costs and valid paths; it is finite verification, not general empirical validation.

## 6. Discussion and limitations
The evidence does not establish a learned advantage over strong inexpensive alternatives or end-to-end acceleration. Two exposed sites, generated reachable queries, unresolved mirror provenance/rights, coarse timing on unspecified hardware, and post-hoc method selection limit interpretation. No physical robot trials or dynamic-map safety claims are supported.

## 7. Proposed prospective confirmation
Before inspecting new test outcomes, freeze independent site assignments, data hashes and rights, query generation including unreachable tasks, training seeds, comparator selection on development data, hardware, software versions and timing workload. Primary endpoint: paired end-to-end amortized CPU time at a prespecified query count; secondary endpoints: expansions, memory, inference calls and latency quantiles. Exact path cost and validity are mandatory gates. Include preprocessing and model loading; report all failures. Determine sample size and analysis from development variability, not test outcomes. This proposal is not yet a registered protocol.

## 8. Conclusion
Strong classical heuristics and inexpensive tie-breaking are essential controls for learned search. The existing exploratory evidence supports a diagnostic study of when learned guidance fails to add practical value, not a claim of superior navigation.

## Reproducibility
Use the retained scripts, result JSON and replay commands in ../PLATEAU_RANKING_STUDY_2026-12-12.md and ../RESEARCH_DOSSIER_2026-12-12.md. Do not overwrite retained evidence. Independent raw-source replay, current full CI, literature audit and prospective confirmation remain outstanding.
