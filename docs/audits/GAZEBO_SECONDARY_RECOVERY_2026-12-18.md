# Secondary terminal recovery audit — 2026-12-18

Source: [Action-triggered Gazebo run 50386849732](https://github.com/panagiotagrosdouli/DynNav/actions/runs/50386849732), job 155454117876, completed successfully. Values transcribed from the printed secondary recovery summary; raw artifact not independently downloaded or verified.

| Planner | Valid | Assessed | Feasible | Applied closure assessed | Infeasible after applied closure | Successful navigation assessed | Successful navigation with infeasible recovery |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| NavFn | 8 | 8 | 8 | 0 | 0 | 8 | 0 |
| DynNavShortest | 8 | 8 | 8 | 7 | 0 | 8 | 0 |
| DynNavHistory | 8 | 8 | 7 | 5 | 1 | 8 | 1 |

No missing terminal assessments. The original primary endpoint remains unchanged. One successful History navigation had infeasible terminal grid recovery within the configured budget. This is a descriptive secondary endpoint, not observed physical return or causal recoverability loss. The closure-conditioned denominators differ by planner; NavFn has no applied closures and its conditional rate is undefined, not zero. Eight trials per planner are insufficient for a superiority claim. Preserve the frozen protocol and investigate the individual counterexample using the raw trial record before modifying planner behavior.
