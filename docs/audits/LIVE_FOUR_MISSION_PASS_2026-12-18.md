# Four-mission live commissioning pass — 2026-12-18

[Run 50394606995](https://github.com/panagiotagrosdouli/DynNav/actions/runs/50394606995), PR #615: all four jobs passed. Active PathFollowCritic threshold readback was 0.15 m in all four reports.

| Mission | Job | Terminal error (m) | Odometry displacement (m) |
|---|---:|---:|---:|
| C01 | 155481224848 | 0.0985409573 | 0.3476657382 |
| C03 | 155481225028 | 0.0990070957 | 0.4446786758 |
| C04 outbound | 155481224891 | 0.0937552964 | 0.4580778969 |
| C04 return | 155481224891 | 0.0794810895 | 0.3908310896 |
| C07 | 155481224531 | 0.0980484992 | 0.3477148237 |

All five legs reported action status 4 and error code 0. Evidence is from CI logs; raw archives were not independently verified. This is one complete simulation run, not a repeatability estimate, causal attribution to MPPI tuning, comparative planner superiority, or physical validation. Earlier failed runs remain part of the evidence. Repeat the unchanged configuration before further tuning.
