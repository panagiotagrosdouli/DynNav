# C03 — General CVaR raw-source replay (2026-12-14)

New raw-source replay of complete pinned preprocessed LiDAR mirror files, same historical maps/queries, not independent site confirmation. Connector Git blob identity and ASCII byte length matched; standalone runner checks Git blob SHA-1 locally. Risk point scores are not calibrated collision probabilities. Parameter sweep uses first six reachable queries per site in archived order; no later labels used. No native timing or ROS execution.

Reconstructed the prior halves of the Intel Research Lab and MIT CSAIL preprocessed mirror JSON scan sequences with the existing C03 mapping rules: 0.25 m grid, stride two, 8 m range, beta-smoothed score and eligibility threshold 0.35 with at least three observations. Connector source blob IDs and ASCII byte lengths matched the archived manifest. Raw data is not redistributed. The two maps and query order are historical, not held-out sites. Only earlier-half data builds the maps.

The general solver uses point intervals [r,r] in this replay. Thus this validates the generalized deterministic solver against earlier archived objective values, not the physical validity of uncertainty intervals. Resource caps are 20,000 cumulative layer states and 2,000 threshold passes per query. All attempted queries, infeasible results, and nonzero certificate gaps are retained.

| Site | Scans | Traversable cells | Reachable/attempted | Certified | Matches archived objective |
|---|---:|---:|---:|---:|---:|
| Intel Research Lab | 910 | 6666 | 40/40 | 40 | 40 |
| MIT CSAIL | 406 | 9786 | 35/40 | 35 | 35 |

Baseline: lambda=10, alpha=.90. Additional exploratory parameter settings: first six reachable queries per site in archived order, chosen before examining new outcomes.

| Site | lambda | alpha | Certified/queries | Budget gaps | Relaxation gaps | Max interval width |
|---|---:|---:|---:|---:|---:|---:|
| Intel Research Lab | 1 | 0 | 6/6 | 0 | 0 | 0.00000000 |
| Intel Research Lab | 4 | 0.5 | 6/6 | 0 | 0 | 0.00000000 |
| Intel Research Lab | 20 | 0 | 6/6 | 0 | 0 | 0.00000000 |
| Intel Research Lab | 40 | 0.95 | 6/6 | 0 | 0 | 0.00000000 |
| MIT CSAIL | 1 | 0 | 6/6 | 0 | 0 | 0.00000000 |
| MIT CSAIL | 4 | 0.5 | 6/6 | 0 | 0 | 0.00000000 |
| MIT CSAIL | 20 | 0 | 6/6 | 0 | 0 | 0.00000000 |
| MIT CSAIL | 40 | 0.95 | 6/6 | 0 | 0 | 0.00000000 |

The raw replay ran in the connected JavaScript environment. Native Node reproduction and ROS/Gazebo validation remain open. Obtain the exact two files privately from the pinned mirror `YoloPopo/SLAM-Scan-Matching@5a09426d33afbf64db3a18c85d98af24d18ae11c`; original data terms and pose provenance remain unverified. Run from repository root:

```bash
node contributions/03_belief_risk_planning/experiments/replay_general_cvar_lidar.mjs /path/to/private/raw /tmp/c03-general-lidar.json
```

Source revision: `8da1d059f706d16a210f0fd11f22fd20555d5326`. No timing, collision rate, deployment safety, or independent-site superiority claim.
