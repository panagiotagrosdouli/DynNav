# C03 — Matched CVaR optimality-gap audit (2026-12-14)

This exploratory secondary study reconciles the three existing archived algorithms on the same recorded-LiDAR-derived maps. It compares distance, additive-risk, finite candidate-library CVaR, and bounded DFS against the retained layered-walk certificate. The common objective is J(P)=L(P)+10 CVaR_0.90(P), where L counts four-connected grid steps and CVaR is the fractional upper-tail average of prior per-cell occupancy scores (start excluded). It is not CVaR of stochastic collision outcomes. All methods use the same source blob identity, site, and directed start/goal keys. No new raw map replay or timing is performed.

If the archived optimum lies in [B,U], a feasible objective J has regret in [max(0,J-U), max(0,J-B)] and relative regret at most max(0,J-B)/B for B>0. A match is counted within 1e-8. These are deterministic certificate-relative numerical bounds conditional on the validity of the stored artifacts, not statistical confidence intervals. The audit checks source identities, exact matching, blocked pairs, objective arithmetic, certificate interval and the candidate-library baseline dominance. It does not independently verify feasible paths or reconstruct the certificate from raw scans.

| Site | Method | Matched within tolerance | Mean regret upper | Max regret upper | Mean relative regret upper |
|---|---|---:|---:|---:|---:|
| Intel Research Lab | distance | 5/40 | 0.62930 | 1.79535 | 1.6891% |
| Intel Research Lab | additive | 12/40 | 0.97548 | 5.71952 | 2.0379% |
| Intel Research Lab | candidate | 25/40 | 0.02475 | 0.20600 | 0.0473% |
| Intel Research Lab | dfs | 16/40 | 0.22177 | 1.22077 | 0.5316% |
| MIT CSAIL | distance | 1/35 | 1.21871 | 1.88323 | 1.2299% |
| MIT CSAIL | additive | 14/35 | 0.33084 | 3.83914 | 0.3405% |
| MIT CSAIL | candidate | 17/35 | 0.00795 | 0.10557 | 0.0075% |
| MIT CSAIL | dfs | 7/35 | 0.13360 | 0.81494 | 0.1126% |

Blocked pairs: Intel Research Lab: 0/40; MIT CSAIL: 5/40. No tuning or selection using later scan labels. In particular, a smaller prior-score CVaR is not proof of safer execution. See the [missingness analysis](DIFFERENTIAL_MISSINGNESS_2026-12-14.md) for limitations of the later labels. All paired per-query outputs are retained, including ties and losses.

Four deterministic checks (known answer, mismatched source, invalid certificate, unmatched keys) and the secondary analysis were executed in the connected JS environment. Standalone Node and CI are not verified. Reproduce from repository root:

```bash
node contributions/03_belief_risk_planning/experiments/audit_matched_cvar_regret.mjs /tmp/c03-cvar-regret.json
```

Source revision: `0c3925350940e6db02b924abb524180fd0884f79`. Next: independent reconstruction of risk maps and certificates from licensed original data, generalized lambda/alpha and grid resolution, fair native latency/memory measurement, and closed-loop SLAM/Gazebo validation against NavFn/Smac and matched risk planners. No publication or safety claim is upgraded here.
