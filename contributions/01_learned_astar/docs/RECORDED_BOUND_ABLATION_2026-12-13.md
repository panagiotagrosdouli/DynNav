# Controlled recorded-grid bound-policy ablation (2026-12-13)

Paired original vs combined off-shortest-path bound policy, fixed 16 candidates and k=8 on the same previously exposed MIT and Örebro recorded-derived grids, same 24 calibration queries, same revalidated warm mask from pinned #366 result, same fixed DFS variable order and Euclidean tie rule, same cumulative budget sequence within each site. All seed reevaluation work is charged. Runs restart, not restored from prior checkpoints. Query ordering within a leaf depends on the respective lower bounds, so this is a controlled comparison of complete bound policies (including their query ordering), not an isolated comparison of pruning alone. Both use the same lossless adaptive landmark planner. Combined retains two separate budgeted tables (32,768 bytes cap each); original needs only one, although both tables were built for the experiment. No elapsed time or RSS measured. Bound lookup counter counts policy-level calls, each combined call performs two underlying table lookups; does not include preprocessing. Total expansion counts exclude BFS and table preparation.

| Site | Policy | Budget | Work | Incumbent | LB | Unresolved | Certified | Bound calls |
|---|---|---:|---:|---:|---:|---:|---|---:|
| MIT third floor | original | 150000 | 150000 | 4519 | 3741 | 11581 | false | 17472 |
| MIT third floor | original | 600000 | 600000 | 4519 | 3741 | 8137 | false | 69744 |
| MIT third floor | original | 1200000 | 1200000 | 4519 | 3741 | 5342 | false | 118992 |
| MIT third floor | original | 3000000 | 2683753 | 4519 | 4519 | 0 | true | 223776 |
| MIT third floor | original | 6000000 | 2683753 | 4519 | 4519 | 0 | true | 223776 |
| MIT third floor | combined | 150000 | 150000 | 4519 | 3748 | 10322 | false | 26592 |
| MIT third floor | combined | 600000 | 600000 | 4519 | 3748 | 5140 | false | 79392 |
| MIT third floor | combined | 1200000 | 1200000 | 4519 | 3748 | 1555 | false | 129744 |
| MIT third floor | combined | 3000000 | 1539240 | 4519 | 4519 | 0 | true | 154416 |
| MIT third floor | combined | 6000000 | 1539240 | 4519 | 4519 | 0 | true | 154416 |
| Orebro | original | 150000 | 150000 | 4861 | 3927 | 12735 | false | 3888 |
| Orebro | original | 600000 | 600000 | 4861 | 3927 | 12292 | false | 17280 |
| Orebro | original | 1200000 | 1200000 | 4861 | 3927 | 11567 | false | 38880 |
| Orebro | original | 3000000 | 3000000 | 4861 | 3927 | 8609 | false | 102528 |
| Orebro | original | 6000000 | 6000000 | 4772 | 3927 | 3581 | false | 212448 |
| Orebro | original | 9000000 | 8479317 | 4772 | 4772 | 0 | true | 300720 |
| Orebro | combined | 150000 | 150000 | 4861 | 4018 | 12697 | false | 4512 |
| Orebro | combined | 600000 | 600000 | 4861 | 4018 | 12271 | false | 17952 |
| Orebro | combined | 1200000 | 1200000 | 4861 | 4018 | 11375 | false | 40992 |
| Orebro | combined | 3000000 | 3000000 | 4861 | 4018 | 7029 | false | 118032 |
| Orebro | combined | 6000000 | 6000000 | 4772 | 4037 | 1841 | false | 241872 |
| Orebro | combined | 9000000 | 6651532 | 4772 | 4772 | 0 | true | 275184 |

Both final masks evaluated descriptively on previously exposed endpoint-disjoint 96 test queries per site; prior finite-pool, full ALT-16 and Manhattan also checked with independent BFS. Five methods x 96 x two sites = 960 method/task checks, 192 site-task rows. No new independent test set; no test-dependent tuning in this experiment.

| Site | Original | Combined | Prior pool | Full ALT | Manhattan |
|---|---:|---:|---:|---:|---:|
| MIT third floor | 332.91 | 332.91 | 284.48 | 205.10 | 2011.03 |
| Orebro | 169.10 | 169.10 | 193.35 | 159.81 | 802.21 |

Actual isolated JS execution, native SHA-1 Git blob verifying CLI supplied but not executed. No new physical trial, native timing/RSS, green CI, or claim of improved generalization. Calibration objective is summed A* expansions over the fixed query set, not actual latency.

Reproduce: `node contributions/01_learned_astar/experiments/eval_recorded_bound_ablation.mjs MIT.log orebro.log ngco.json recorded_off_path.json`.

## Interpretation and complete certification

Both bound policies certify identical k=8 winners including the numeric-mask tie rule on both maps. MIT: 4,519 (mask 38,258); Örebro: 4,772 (mask 1,854). Together with previously certified k=4 results, all four fixed-pool calibration problems are certified. The controlled policy comparison reduces summed A* expansions from 11163070 to 8190772 (26.63% reduction); total work across four runs 19353842. Per-site reductions: MIT third floor 42.65%; Orebro 21.56%. This measures search expansions, not elapsed time or overall computational complexity; combined policy incurs extra reverse BFS and additional table lookups. The prior warm mask on MIT was already optimal but was revalidated and the certificate rebuilt; the Örebro warm mask was improved. The final Örebro k=8 test mean is 169.104, versus prior finite pool 193.354 and full ALT 159.813. The MIT calibration-optimal subset still underperforms the prior finite pool in held-out expansions. No new independent held-out set. Existing off-path, anytime and global regressions passed in isolated JS; no native CI verification. No planner algorithm or workflow changes in this PR.
