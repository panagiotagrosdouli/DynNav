# Off-shortest-path mandatory expansion bound and recorded held-out evaluation (2026-12-13)

For a fixed consistent unit-cost A* heuristic h_S, let D={v:d(s,v)+d(v,t)=C}, the union of shortest-path vertices. Every vertex with d(s,v)+h_S(v,t)<C must be expanded; every returned optimal path has C+1 distinct expanded vertices contained in D. These sets are disjoint when counting strict-f vertices outside D, so F_off(S)=C+1+|{v outside D:d(s,v)+h_S(v,t)<C}| is a valid lower bound. Build the original rescue-mask histogram restricted to vertices outside D, adding C+1 to mask zero; exact subset transform or sparse lookup yields F_off. This count cannot exceed the reachable component size. Both F_off and original strict bound are monotone nonincreasing under landmark addition. Take their max for each query. Do not assume the previous cardinality submodular bound applies to the max. Extra reverse BFS per query, extra histogram, separate 32,768-byte logical cap per backend (not a single shared total cap). Default unchanged.

15360 synthetic mask/query checks against actual A* expansions, 0 strict improvements, 40 exact winner comparisons. Recorded replay uses prior exposed maps/queries. New k=8 runs warm-start from prior 1.2M incumbent masks, independently re-evaluate them and charge all expansions; start new search, not restored checkpoint. Budgets 150k,600k,1.2M,3M; original 1.2M results are context, not a controlled same-start ablation. k=4 certificates reused from pinned prior result, not newly proved. Test queries disjoint in endpoints from calibration; prior pool, full ALT-16 and Manhattan use same Euclidean tie rule. Independent BFS verifies cost and path adjacency. Calibration selection objective not test expansion objective. Four methods x 96 queries x four conditions = 1536 route checks (192 site-task rows reused). No native wall time, process RAM, independent site, physical or green CI claim.

| Site | k | Certified | Objective | LB | New work | Subset held-out mean | Prior pool | Full ALT | Manhattan |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| MIT third floor | 4 | true | 6394 | 6394 | 0 | 451.49 | 544.76 | 205.10 | 2011.03 |
| MIT third floor | 8 | true | 4519 | 4519 | 2132954 | 332.91 | 284.48 | 205.10 | 2011.03 |
| Orebro | 4 | true | 6107 | 6107 | 0 | 221.42 | 243.67 | 159.81 | 802.21 |
| Orebro | 8 | false | 4861 | 4018 | 3000000 | 170.41 | 193.35 | 159.81 | 802.21 |

Reproduce: `node contributions/01_learned_astar/tests/test_off_path_bounds.mjs`; `node contributions/01_learned_astar/experiments/eval_recorded_off_path.mjs MIT.log orebro.log ngco.json recorded_persistent.json`. Actual isolated JS replay; native hash-verifying CLI supplied but not executed.
