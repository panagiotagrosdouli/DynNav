# C03 — Differential missingness sensitivity (2026-12-14)

Exploratory follow-up to [unrestricted missing-observation bounds](MISSING_OBSERVATION_BOUNDS_2026-12-14.md). This uses the same archived route counts; it is not independent confirmation or new raw replay.

For each matched query, normalize occupied and unobserved visits by its path length. Average over queries to obtain K_m and U_m for method m. Define q_m as the unknown occupancy fraction weighted by each query's unknown-visit fraction, normalized by U_m. Then the mean route occupancy contrast is exactly D = K_r-K_d + U_r q_r - U_d q_d. When U_m=0 its q_m has no effect. This does not assume missing-at-random; instead, constrain |q_r-q_d| <= epsilon as an explicit sensitivity assumption. The feasible polygon in [0,1]^2 has vertices (0,0),(1,1),(epsilon,0),(0,epsilon),(1,1-epsilon),(1-epsilon,1). A linear function reaches its extrema at vertices, hence the reported bounds are exact for this relaxed two-rate model. Shared physical cell labels could further constrain the feasible set. Epsilon=1 recovers the earlier unrestricted interval.

| Site | Pairs | Contrast at common q=0 | At common q=1 | Common-q zero crossing | Differential tolerance to loss of strict sign |
|---|---:|---:|---:|---:|---:|
| Intel Research Lab | 40/40 | -0.616 pp | -0.155 pp | None | 0.200 pp |
| MIT CSAIL | 35/40 | 0.685 pp | -1.403 pp | 32.81% | Already ambiguous |

Intel is negative across the shared-rate assumption but loses strict sign robustness at approximately 0.200 percentage points of differential unknown occupancy. MIT changes sign within the shared-rate assumption at q≈32.81%. Neither assumption is established by the observations. These bounds cannot establish physical collision risk or universal superiority. No p-values are computed: spatial and repeated-query dependence remain uncharacterized.

Five deterministic software checks (four known-answer cases and one invalid-input case) plus actual secondary analysis executed via the connected JavaScript environment. Native Node and CI remain unverified. Reproduce:

```bash
node contributions/03_belief_risk_planning/experiments/audit_differential_missingness.mjs evidence/c03_two_site_lidar_risk_2026-12-10.json /tmp/c03-differential.json
```

Source revision: `82818e9348a1930861159a8ad33daa63daf23c07`. Acquire independent labels on held-out maps, including unknown route regions, and preregister observation coverage and sensitivity tolerance before evaluation. Do not select epsilon from the observed outcome.
