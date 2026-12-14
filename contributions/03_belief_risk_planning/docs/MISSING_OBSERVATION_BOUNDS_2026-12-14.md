# C03 — Missing-observation sensitivity (2026-12-14)

Secondary exploratory analysis of the retained two-site route artifact, not new raw replay. Source revision: `6fb5eff836f3dd4f911f217eb38af938fd9130b7`. No collision or physical safety inference.

For a path with n visits, y occupied later-observed visits and u unknown visits, the full-visit occupied fraction is bounded by [y/n,(y+u)/n]. The binary any-occupied indicator is bounded by [1(y>0),1(y+u>0)]. For a matched risk-minus-distance pair subtract opposite endpoints; average these differences across reachable matched queries. These are conservative deterministic bounds, not confidence intervals. Shared cell/visit consistency could tighten them; no missing-at-random assumption is made. Unreachable pairs are excluded from this estimand and counted separately.

| Site | Matched/attempted | Mean occupied-fraction difference bounds | Mean any-occupied difference bounds |
|---|---:|---|---|
| Intel Research Lab | 40/40 | -78.24 pp to 77.47 pp | -80.00 pp to 65.00 pp |
| MIT CSAIL | 35/40 | -71.35 pp to 70.63 pp | -31.43 pp to 65.71 pp |

Both sites' intervals include zero for both estimands. The direction of improvement is therefore not identified without assumptions on unobserved visits. This does not prove equivalence or absence of benefit. Previous observed-only comparisons and negative Brier skill remain retained. Spatial dependence and source pose/clock provenance remain unresolved.

Executed the pure JS audit and two self-checks (known answer and invalid counts) through the connected execution environment on the archived artifact. Standalone Node execution and CI are not yet verified. Reproduce from repository root:

```bash
node contributions/03_belief_risk_planning/experiments/audit_missing_observation_bounds.mjs evidence/c03_two_site_lidar_risk_2026-12-10.json /tmp/c03-bounds.json
```

Next gate: independently labeled held-out maps with preregistered observation coverage criteria; matched shortest, additive and spatial-CVaR planners; report feasibility, path length, calibration, uncertainty and native latency before closed-loop Gazebo trials. Do not select thresholds on the already inspected sites.
