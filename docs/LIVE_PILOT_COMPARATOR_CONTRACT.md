# Live pilot comparator contract (proposed)

Refs #635, #640. This is a design contract, not executed evidence.

| Scenario | Comparator | Intervention | Shared inputs |
|---|---|---|---|
| C01 | Classical A* | ERGO learned A* | Grid, start, goal, clearance, path adaptation |
| C03 | Belief A* with uncertainty weight zero (verify equivalence before calling classical A*) | Existing weight 2 | Grid, start, goal, uncertainty model, controller |
| C04 | Shortest feasible grid path | Returnability-aware path | Grid, home, goal, risk field, outbound/return protocol |
| C07 | Classic NBV selection | Safe NBV selection | Candidate set, scores' input features, path planner |

C04 currently declares zero additional irreversibility risk on a static observed map; this cannot establish efficacy under action-triggered closures. C07 policies may select different goals; compare mission-level utility rather than assuming equal goals. C03 uses a declared additive uncertainty model, not calibrated covariance.

## Gates

- Verify actual policy dispatch inside plans(), not only the Nav2 launch planner parameter: the mission sends FollowPath directly.
- Freeze common exogenous inputs and record observed maps; live SLAM maps may diverge. Do not claim identical maps solely from equal seeds.
- Verify simulator seed application or define a separately labelled controlled deterministic design. Schedule seeds alone are not evidence.
- Preserve clearance, native path validation, controller readback and readiness checks for both arms.
- Execute one smoke pair per applicable scenario before scaling. Retain all attempts, including startup failures. Smoke results are not confirmatory evidence.
- No physical efficacy or history-conditioned closure reliability claim follows from these bounded static missions.
