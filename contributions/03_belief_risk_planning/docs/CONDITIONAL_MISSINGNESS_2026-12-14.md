# C03 — Conditional identification under incomplete observation

Exploratory extension of the missing-observation audit (14 December 2026), on the same archived paired LiDAR-derived route counts, source blob `588eaa898c0622e0c73eadf7c87d22466a5c316d`. No new scans or independent test sites.

For planner m, let O_m be the route-weighted mean observed occupied visits divided by all visits, U_m the mean unknown fraction, and let the aggregate weighted occupancy among unknown visits be between 0 and q for each planner separately. The difference risk minus distance lies in [O_r - O_d - q U_d, O_r - O_d + q U_r]. At q=1 this equals the previous unrestricted bounds. The cap is hypothetical; its validity is not demonstrated. At the threshold the bound includes zero, and larger q leaves the sign unidentified. These are conservative deterministic bounds, not statistical confidence intervals. The shared-q diagnostic makes a stronger equal-missingness assumption and is not the primary inference.

| Site | Matched pairs | Unknown visits distance / risk | Critical cap q |
|---|---:|---|---:|
| Intel Research Lab | 40/40 | 77.62% / 78.08% | 0.789% |
| MIT CSAIL | 35/40 | 72.04% / 69.95% | 0.952% |

Both comparisons become sign-indeterminate at a cap of 1% on unknown-visit occupancy. This quantifies how strong an unverified assumption is needed to preserve the direction of the observed-only conclusion. It does not imply that actual occupancy is below 1% or that either method is safe. The MIT analysis excludes five unreachable queries. No population inference, and no new raw replay. The known-answer fixture and q=1 parity with the previous retained artifact were executed in the connected JavaScript environment. Native Node run remains unverified.

Reproduce: `node contributions/03_belief_risk_planning/experiments/audit_conditional_missingness.mjs evidence/c03_two_site_lidar_risk_2026-12-10.json /tmp/c03-conditional.json`.

Next research gate: preregister a separately measured observation-coverage and unknown-occupancy protocol before acquiring independent reference labels; compare identical query sets and retain all failures. Do not select q from the same route outcomes.
