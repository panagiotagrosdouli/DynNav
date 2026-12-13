# Persistent certified navigation (2026-12-13)

Trusted checkpoint v1 for deterministic classic/euclidean A* and fixed-order anytime selector. Saves the actual active A* heap, pending entry, distance/parent/closed arrays, counters, frontier, partial completed query sum, incumbent and warm-start status. Restoration recreates planner/bounds from exact problem configuration (grid cells, query sequence, landmark count, subset size, warm mask, shared cap); rejects mismatched problem and basic malformed state, recomputes frontier bounds. No replay of already counted expansions. Preprocessing is repeated, and storage cache state is not persisted. Neural predictor checkpoint unsupported. Only active A* states are restored (finished query already absorbed by selector). JSON round-trip tests use new planner instances, not new OS processes. The Node file helper wraps payload in SHA-256 checksum, uses exclusive temporary file, fsync and rename; checksum detects accidental corruption, not authenticity or adversarial modification; no directory fsync, no power-loss durability guarantee, trusted local checkpoints only. Full semantic proof of arbitrary saved state is not provided. Do not load untrusted checkpoint data. Native cross-process test supplied but not executed here.

Synthetic checks 360, restore round-trips 360, active A* restores 127, mismatched problem rejects 36. Recorded replay on pinned MIT/Örebro calibration tasks, warm start, 150k/300k/600k/1.2M cumulative budgets, fresh planner and JSON decode each stage. Final results checked against uninterrupted one-shot (except slice count). No new held-out or physical navigation, timing/RSS or green CI evidence. JSON character lengths are not disk size or total RAM.

| Site | k | Budget | Incumbent | Lower bound | Unresolved | Certified | JSON characters |
|---|---:|---:|---:|---:|---:|---|---:|
| MIT third floor | 4 | 150000 | 7605 | 3741 | 1756 | false | 854419 |
| MIT third floor | 4 | 300000 | 7284 | 3741 | 1543 | false | 866397 |
| MIT third floor | 4 | 600000 | 6764 | 3741 | 1205 | false | 855089 |
| MIT third floor | 4 | 1200000 | 6394 | 6394 | 0 | true | 95641 |
| MIT third floor | 8 | 150000 | 5171 | 3741 | 12759 | false | 855170 |
| MIT third floor | 8 | 300000 | 5171 | 3741 | 12374 | false | 867619 |
| MIT third floor | 8 | 600000 | 4852 | 3741 | 11904 | false | 863966 |
| MIT third floor | 8 | 1200000 | 4677 | 3741 | 9867 | false | 851695 |
| Orebro | 4 | 150000 | 6550 | 3927 | 1583 | false | 1119499 |
| Orebro | 4 | 300000 | 6107 | 3927 | 1001 | false | 1132383 |
| Orebro | 4 | 600000 | 6107 | 4087 | 831 | false | 1112351 |
| Orebro | 4 | 1200000 | 6107 | 6107 | 0 | true | 125123 |
| Orebro | 8 | 150000 | 4861 | 3927 | 12826 | false | 1125504 |
| Orebro | 8 | 300000 | 4861 | 3927 | 12617 | false | 1131691 |
| Orebro | 8 | 600000 | 4861 | 3927 | 12299 | false | 1131330 |
| Orebro | 8 | 1200000 | 4861 | 3927 | 11602 | false | 1128951 |

Reproduce: `node contributions/01_learned_astar/tests/test_persistent_certified.mjs`; `node contributions/01_learned_astar/tests/test_checkpoint_file.mjs`; `node contributions/01_learned_astar/experiments/eval_recorded_persistent.mjs MIT.log orebro.log ngco.json`.

## Interpretation

Two of four recorded conditions now have complete global certificates over the fixed 16-landmark pool: MIT k=4 objective 6,394 (1,196,751 expansions), Örebro k=4 objective 6,107 (834,601 expansions), including the exact numeric-mask tie rule. Both k=8 conditions remain unresolved: MIT [3,741,4,677], Örebro [3,927,4,861]. Staged JSON restoration and uninterrupted execution match final certificate fields and cumulative work/calls in all four conditions. This is a genuine calibration-objective certificate, not a held-out speedup or a globally optimal choice outside the fixed pool. The four staged runs consume 4,431,352 expansions; independent uninterrupted controls consume the same. Prior anytime, global and exhaustive optimal planner regression suites passed on the saved implementation in isolated JS. Native disk cross-process test is supplied but not executed, and the checkpoint checksum is not authentication.
