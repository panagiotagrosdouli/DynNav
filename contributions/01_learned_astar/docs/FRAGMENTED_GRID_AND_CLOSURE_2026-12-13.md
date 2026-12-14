# C01 — fragmented-grid preprocessing and closure gates (2026-12-13)

Base main 29a006e12d8deb45f121ab72af7437ac7cc3cf8d. The old connected-component pass called full-size distance BFS for each component. With N cells and C free components this initializes Θ(NC) distance entries, quadratic on a checkerboard. A shared visited traversal now discovers components in O(N+E) time and O(N) space, retains the first largest component in scan order, and leaves landmark selection, distances, queue order and query contracts unchanged. This complexity statement covers discovery only; landmark preprocessing and query costs are separate.

## Executed software evidence

In isolated JavaScript, the modified planner passed the existing exhaustive 331,776-search independent BFS/path test. A separate differential test against the pinned old implementation passed 8,000 searches across 100 seeded rectangular maps, five landmark budgets and four modes: landmark IDs, metadata and complete plan results matched. The new committed independent BFS/path regression also passed 8,000 searches on the same deterministic workload plus checkerboards and tied components. These are overlapping synthetic controls, not independent samples or real-data validation.

Exploratory coarse Date.now component/planner setup timing, three alternating runs each on synthetic checkerboards, unknown runtime hardware; medians in ms (old/new): 32x32 3/0; 64x64 28/1; 96x96 128/4; 128x128 401/7. Zero means below clock resolution. Not production latency, not a neural efficacy result; no formal speed claim. Native CLI/full CI not executed here. Historical reports remain unchanged.

Replay:
```sh
node contributions/01_learned_astar/tests/test_optimal_grid_planner.mjs
node contributions/01_learned_astar/tests/test_fragmented_grid_planner.mjs
```

## Closure gates

- Software: run both regression commands, full C01 audit, full main CI on final integrated commit; issue #298 remains a runner/account-side blocker, no bypass.
- PR #338: review recorded Freiburg raw-pose sensitivity, native Orebro timings and prior-art limits; do not promote to blind confirmation. PR #325 overlaps older C01/C02 evidence; reconcile before merge rather than blindly cherry-picking. No merge performed.
- Scientific: freeze one classical and one learned method on development sites; acquire at least five previously unexamined independently licensed/calibrated sites (design floor, refine from site-level precision); lock sources, code, model, queries and analysis before observing outcomes. Primary endpoint setup-amortized wall-clock ratio, proposed upper two-sided 95% bound <0.95, exact cost/path gate. Current exposed-site evidence does not establish neural superiority.
- Reproduce official Neural A* checkpoint and dataset on its original graph, then run a separately matched comparison. Preserve negative results.
- Dynamic graph, weighted edges, ROS2 integration and commissioned physical trials require separate correctness and safety protocols. Zero physical trials claimed. No physical commands issued.
