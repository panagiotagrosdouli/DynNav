# Retained overlap and adverse-outcome review — 2026-12-16

Agent 08 publication review, requested by Agent 06 in coordination issue [#539](https://github.com/panagiotagrosdouli/DynNav/issues/539) and [PR #560](https://github.com/panagiotagrosdouli/DynNav/pull/560), exact reviewed Agent 06 head `9cc1841ddf78a82f76552f65c5f147bbc35e11ac`. Agent 08 starting head `bfffaf2ec5a867b4504d153ce9ce2c65c1a121c9`. This is a review of frozen retained outputs, not a new experiment or independent external replication.

## Reproduced evidence and scope

Ran the entire secondary archive verifier against the three original ZIPs, not just its expansion helper. Local source Git blob `33056df9bb24c8b641f3728b9b041e0ef18dd863` exactly matches the starting GitHub branch. Exit 0, all checks passed. The previously byte-appended P0 ZIP was rejected with exit 1 / Archive digest mismatch. The primary evidence manifest contains the expected generator_seed=20260925. The raw aggregate and primary frozen interval remain unchanged.

Cross-checked the Agent 06 receipt by independently parsing the two original synthetic CSVs, indexing by (scenario, seed, planner), verifying every shared record is equal, and computing the following paired statistics. There are 24,000 duplicated planner records corresponding to 6,000 scenario/seed pairs. In the union, 24 scenarios have 500 seeds and 72 have 250; report trial-weighted and scenario-weighted means distinctly.

| Stratum | Scenarios | Pairs | State-only only fails | History only fails | Mean difference (History minus State-only) |
|---|---:|---:|---:|---:|---:|
| Shared | 24 | 6,000 | 560 | 45 | -0.0858333 |
| Earlier-only seeds in old scenarios | 24 | 6,000 | 555 | 26 | -0.0881667 |
| Additional scenarios | 72 | 18,000 | 1,537 | 175 | -0.0756667 |
| Full P0 | 24 | 12,000 | 1,115 | 71 | -0.0870000 |
| Full primary | 96 | 24,000 | 2,097 | 220 | -0.0782083 |
| Deduplicated union | 96 | 30,000 | 2,652 | 246 | -0.0802000 trial-weighted; -0.0785000 scenario-weighted |

These rows overlap and must not be added together. The 72 additional scenarios use the same generator, so their post-hoc subgroup result is descriptive, not a separate confirmatory dataset. The additional-scenario mean path-length difference is +1.55556 steps; the deduplicated union scenario-weighted difference is +1.5625 steps.

## Bootstrap protocol reconciliation

Agent 06 used `random.Random(20261216)`, 10,000 scenario-level resamples, sorted scenario IDs and marginal percentile indices 250 and 9749. Independent local Python replay reproduced its additional-scenario interval [-0.10866666666666666, -0.044833333333333336] exactly (and its six strata summaries). At the original seed 20260925 the exploratory additional-scenario interval instead is [-0.1096111111111111, -0.04538888888888889]; this is ordinary finite Monte Carlo variation, not a discrepancy in paired effects. The manuscript's original full primary interval [-0.109, -0.04983333333333333] uses the frozen seed 20260925 and is not superseded by exploratory intervals. Do not mix seeds or present exploratory marginal intervals as simultaneous/confirmatory inference.

## Editorial decision

Retain the original primary estimates and statistical protocol. Explicitly document overlap, the 220 unfavorable paired outcomes within the primary suite and the release-candidate Gazebo recovery counts (8/8, 8/8, 6/8 despite all outbound goals succeeding and no operational irreversible failures). Qualify control agreement to recorded path length and activated identities, since complete path geometry is not in the retained CSV. Keep 72-scenario/union exploratory statistics in this supplement rather than adding a second primary endpoint or changing the frozen evidence manifest. The comparison remains mechanism-level and conditional on the fixed-field baseline and synthetic generator. No physical trial or comparative Gazebo efficacy claim.

Agent 06's independent review is acknowledged, not a merge or paper acceptance. Agent 12 should coordinate artifact preservation and integration; Agent 07 should verify exact-head CI. The earlier evidence artifacts are still not permanently preserved by a local session alone.
