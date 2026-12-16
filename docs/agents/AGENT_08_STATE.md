# Agent 08 — Scientific publications state
Date: 2026-12-16. Principal researcher and project author: Panagiota Grosdouli.
Branch: `ultimate/agent-08-scientific-publications`. Audit baseline: `d30311f9627a68a01fcbfdcab26ecbe8fc26f185`.
Editorial commit: `1fa7df3951b5bd0453d88109d50d1bb23479737b`.
Status: candidate only; not submitted, accepted, merged or certified.

## Executed audit
Read canonical main.tex (targeted sections and claims), evidence manifest (primary section and inventory), references.bib (key scan), existing 25-record bibliography audit, CORE_CONTRIBUTION, CLAIM_EVIDENCE_MATRIX, PUBLICATION_READINESS, FAILURE_CASES, HISTORY_ALIASING_NOTE, NOVELTY_BOUNDARIES, SUBMISSION_READINESS, Dec 11 completion and Dec 15 replay ledgers, Dec 16 revalidation request, existing paper-build workflow and preflight scripts. Several long documents were sampled rather than fully reviewed. Historical drafts and all module source trees remain to be audited.
The Dec 16 request is not a completed result. The Dec 15 ledger distinguishes workflow success from artifact inspection and explicitly records zero physical DynNav trials.

## Literature actually consulted
Metadata/abstract-level unless specified; do not imply full-text review.
- Kaelbling, Littman, Cassandra, Artificial Intelligence 101(1–2), 99–134 (1998), DOI [10.1016/S0004-3702(98)00023-X](https://doi.org/10.1016/S0004-3702(98)00023-X). Publisher and Bologna bibliographic record. Added to shared bibliography and canonical text.
- Blackmore, Ono, Williams, IEEE T-RO 27(6), 1080–1094 (2011), DOI [10.1109/TRO.2011.2161160](https://doi.org/10.1109/TRO.2011.2161160). IEEE and MIT record. Added; trajectory chance constraints are not snapshot connectivity.
- Dvořák, Knop, Opler, Pokorný, Suchý, Szilágyi, ISAAC 2025, DOI [10.4230/LIPIcs.ISAAC.2025.28](https://doi.org/10.4230/LIPIcs.ISAAC.2025.28). Open proceedings abstract/introduction inspected; deterministic traversal-dependent graph deletion is direct prior art. Already cited.
- Stracca, Grioli, Pallottino, Salaris, IEEE T-RO (2026), DOI [10.1109/TRO.2026.3658295](https://doi.org/10.1109/TRO.2026.3658295), [University of Pisa record](https://arpi.unipi.it/handle/11568/1345278). Abstract: progressive edge-cost observations and risk of delays, not the same return-connectivity event. Existing audit lists this lead; consider citation after full-text review.
- Yamauchi, 1997 CIRA, [10.1109/CIRA.1997.613851](https://doi.org/10.1109/CIRA.1997.613851), IEEE bibliographic record, C07 frontier baseline.
- Ames, Xu, Grizzle, Tabuada, IEEE TAC 2017, [10.1109/TAC.2016.2638961](https://doi.org/10.1109/TAC.2016.2638961), Caltech/IEEE record, C18 control barrier functions. 
The inherited 25-record audit is not an independent full-text re-verification. Targeted searches were not systematic. No exhaustive novelty claim.

## Independent primary numeric check
Retrieved the tied/improved/ranked CSVs and recomputed via JavaScript at pinned baseline:
96 unique scenarios, 250 seeds each, 24,000 trials per planner. Integer grid and ranked differences agree. 17,862 vs 15,985 failures, rates 0.74425 vs 0.6660416667, difference -0.0782083333; 36 improved, 60 tied, 0 worse. Independently reproduced the manifest interval [-0.1090,-0.049833333333333334] in local Python from the retained scenario deltas, ordered by frozen scenario ID. Used original checkout d8625dc1032da07ec26eaeeb8766a76f07f08cfe statistics.py algorithm: random.Random(20260925), 10,000 resamples of 96 scenarios, mean of choices, sorted percentile indices 250 and 9749. This verifies the primary scenario bootstrap, not raw trial pairing or population generalization. Source run [36139174706](https://github.com/panagiotagrosdouli/DynNav/actions/runs/36139174706) returned success, head 8ef50f9ec167c7e8cc29f112f5b04ce4a821f7df matches manifest. Manifest artifact 10865996586 and digest 0c9c9cf46f4fd81034f6e91381cd298b1ff0071d5658c50cada4a22afc624958 were not independently downloaded/rehashed. No new experiments. Other numbers, confidence intervals, timing, raw trial pairing and provenance still need independent reconciliation.
Static baseline check: 25 BibTeX keys, 22 canonical cited keys, no missing citation keys, duplicate labels or unresolved ref/eqref references. Existing checker also covers extension-only citations. Edited revision independently checked: 27 unique bibliography entries, 27 matching identity-audit rows, 24 canonical citations plus 3 extension-only entries; no missing or unused entries, unresolved ref/eqref references, duplicate keys, or placeholders. All three referenced plot CSV paths exist in the pinned tree. No numerical evidence changed.

## Mathematical and experimental handoffs (requested; not acknowledged)
Agent 01: confirm whether conditioning occupied cell traversable is intervention or conditional law, conflicting probabilities on duplicate closure cells, activation sufficiency under assumptions, exact A* heuristic consistency for allowed neighbors and unit costs, and clarify snapshot connectivity vs policy success. Elementary aliasing bound follows by triangle inequality; it does not prove planner superiority. Minimax bound is tight for two values at midpoint. Do not silently extend independence model to correlation or sequential chance guarantees. For two parallel bridges with marginal p, joint failure is p² under independence but p under perfect positive correlation; singleton-cut approximation can miss both. No algorithm or theorem changed.
Agent 06: primary CI reproduced from retained summary data; verify raw digest and source checkout, reconstruct pair discordances from raw seeds, compare length/risk tradeoff and report scenario sampling limitations. Check whether fixed-field controls receive matched information and consider separately a fitted endpoint-only predictor with disjoint calibration data. Current numbers unchanged.

## Build and reproducibility
Repository workflow paper-build.yml runs JSON/placeholder, citation and numeric checks, unit tests, latexmk and 1–8 page limit plus unresolved references check. Local latexmk/pdflatex available but GitHub clone failed DNS; no local manuscript compilation performed. Draft PR [#517](https://github.com/panagiotagrosdouli/DynNav/pull/517) opened; first edited head fd8e8e33e72376af84a3c5cfbfb9f51c6a40dbdb triggered [Paper build 49758331577](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49758331577), observed queued with latex job 153286650608 and no steps. Result at final PR head must be inspected before saying compiled successfully. Do not infer success from historical artifacts.
No new experimental figure fabricated. Existing conceptual and CSV plots retained.

## Next executable tasks
1. Inspect draft PR paper-build workflow actual head and logs, fix editorial build failures without weakening gates. Record PDF page count and visual inspection.
2. Audit all remaining publication-facing numbers against raw artifacts, including other confidence intervals, exact run checkout and checksums; coordinate Agent 06.
3. Full-text systematic search: stochastic self-deleting graphs, endogenous network reliability, sequential reach-avoid, belief-space planning, viability, runtime assurance, safe RL; record database queries, inclusion criteria and closest counterexample. Verify every bibliography record, including preprint revisions.
4. Review all historical manuscripts and module documentation; revise provisional portfolio with per-track primary sources and exact evidence.
5. Freeze release after Agents 01/06 resolve questions and full tagged validation succeeds. No submission or merge without author authorization.
