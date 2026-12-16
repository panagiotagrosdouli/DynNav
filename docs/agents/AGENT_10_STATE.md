# Agent 10 — persistent performance state

Date: 2026-12-16. Research lead: Panagiota Grosdouli.
Branch: ultimate/agent-10-performance-optimization.
Pinned source commit: d30311f9627a68a01fcbfdcab26ecbe8fc26f185.
Status: experimental CPU candidate; not approved for integration.

## Reproduction and provenance

Git clone/ls-remote from local runtime failed: Could not resolve host: github.com. GitHub connector read and write available. Reconstructed two dependency-free source blobs, verified Git SHA-1 against pinned source: dynnav/recoverability.py a901172202d78175199debc88d6a1120900416bd; dynnav/planners/grid_map.py f29e849873213cfab3cc358e3f01fad519faa65a. Local package initializers were empty import shims, not full checkout. Local Git HEAD unavailable. Reproduction in full checkout: python -m benchmarks.agent10.run > agent10-results.json. Re-run correctness alone: python -c "from benchmarks.agent10.run import verify; print(verify())". No timing assertion on shared CI. Actual recorded trials in benchmarks/agent10/results/2026-12-16-cpu.json (transcribed arrays, milliseconds). Python 3.13.5, GCC 14.2.0 interpreter, Linux 6.18.64 x86_64 glibc2.41. CPU AMD EPYC 9V74 virtual CPU, affinity 0-4, CPU cgroup quota 4 cores, memory cgroup 4 GiB (environment checked after run). Single-threaded Python, stdlib-only algorithm subset, no GPU or compiler flags for native code. No CPU pinning/frequency control. Two warmups, twelve measured repetitions each, alternating method order. Separate tracemalloc peak run, not RSS. Seed 20261216 for random correctness cases.

## Baseline and bottleneck register

Measured open grids 10x10 and 20x20 with safe cell (0,0). Saved cProfile run 20x20: 1.292084 s inclusive, _reachable_without_cell 1.275774 s/799 calls, neighbors4 0.902204 s/320000 calls. Inclusive times overlap. Repeated BFS per free cell dominates this workload. Original and candidate unchanged in measured experiment. Existing repeated_timing_benchmark.py already measures probabilistic estimators; do not duplicate or alter that protocol. Source audit only: joint oracle repeatedly constructs/validates maps per positive-mass realization; profile before considering change. A*, incremental search, native C++, AI/data loading, ROS2, simulation, APIs and orchestration remain unprofiled.

## Optimization results and limitations

Iterative low-link DFS computes articulation branches and component-wide safe reachability. Candidate is only in benchmarks/agent10. For DFS root, branch count equals number of DFS children; for nonroot, one parent-side component plus children with low >= discovery. Every connected component receives deterministic return failure 0 if it contains any valid safe cell, else 1. All scores and output order retained. Candidate is not a probabilistic estimator.
Measured wall ms (p50/p95/p99):
- 10x10 original 28.964/33.170/35.947; candidate 0.358/0.409/0.432; median ratio 80.9x. CPU medians 28.861/0.357. Traced bytes 30408/48200.
- 20x20 original 496.229/543.935/544.735; candidate 1.662/2.621/3.161; median ratio 298.7x. CPU medians 496.063/1.660. Traced bytes 122952/214220.
Memory increased 58.5% and 74.2% respectively. Twelve samples only; no reliable tail guarantee. Synthetic open grids, shared virtual environment; no extrapolation to robot hardware or end-to-end planners.

## Complexity

A=width*height, V free cells, E undirected edges, S safe cells. Original worst-case O(A+V*(V+E+S)), candidate O(A+V+E+S) time, O(V+E+S) auxiliary storage. Four-connected E<=2V. Independent binary probabilistic enumeration remains exponential in H hazard events (up to 2^H); explicit joint support may be exponential too. No approximate substitution. No approximation error evaluation yet.

## Regression and validation status

Executed 6144 exhaustive 3x3 topology/safe-region comparisons, 100 random 8x8 weighted comparisons; all 6244 exact including output order. Additional analytic long corridor check (two escape branches interior, one at endpoint). This is local subset differential testing against production reference, not independent reproduction or full integration. No integration tests, CI results, recorded-data, simulation, physical validation or native parity established. No failures observed in tested comparisons; memory regression retained. More edge cases (invalid weights, nonfinite weights, map variants, larger sparse/dense cases) and full checkout regression required before acceptance.

## Edge hardware matrix and handoff

Shared virtual CPU: measured above. Jetson, embedded ARM, robot CPU, GPU, energy, thermal, jitter, deadline misses: NOT MEASURED. No real-time claims.
Agent 01: review graph decomposition, scientific semantics and overlap with existing work before production change.
Agent 07: independently reproduce, add regression and full integration checks.
Agent 03: native/ROS parity, timing and target-device tests when available.
Agents 05/06/08: use only measured workload-specific numbers and resource caveats.
Agent 02/11: coordinate AI/simulation profiling later.
Agent 12: draft PR is the coordination handoff; no shared registry path found in inspected main tree and no matching open coordination issue. Do not merge automatically. No other agent's production module changed. No claim any agent has reviewed or received a message.
Next: independent review and full checkout; benchmark sparse/obstructed grids, then exact/joint estimator profiling, approximation error and native/ROS matrix. Preserve raw results.

## Continuation — topology sensitivity and coordination update (2026-12-16)

PR #523 open, draft, mergeable, no submitted reviews; Vercel bot reports api-deployments-free-per-day limit. Agent 12 now authorized to merge eligible PRs; Agent 10 does not merge its own work. No deployment/settings changes. Current main still pinned baseline. Local git ls-remote again failed DNS. Source and candidate/runner Git blobs checked against remote prior commit before execution. No new production changes.

Executed python -m benchmarks.agent10.extended in reconstructed subset. Independent algorithmic oracle explicitly partitions remaining vertices, checks escape branch counts and safe connectivity over all 64 free masks x 64 safe masks on 3x2 grid: 4096/4096 passed. This is a separate oracle implementation, not independent researcher reproduction; other score fields still checked by original differential benchmark. Three matched scenarios (12 measured samples, two warmups, alternating order) also passed full state equality, raw wall/CPU samples in benchmarks/agent10/results/2026-12-16-extended.json.

| Scenario | Free cells | Original p50/p95/p99 ms | Candidate p50/p95/p99 ms | Traced peak bytes original/candidate |
| --- | ---: | --- | --- | --- |
| Random obstacles, 20x20 | 263 | 44.713/49.626/50.640 | 0.962/1.187/1.327 | 60464/116776 |
| Partitioned, 30x30 | 840 | 745.469/856.908/877.935 | 3.352/4.734/4.802 | 181072/559396 |
| Isolated checkerboard, 20x20 | 200 | 1.391/1.614/1.734 | 0.570/0.674/0.717 | 40224/94232 |

Performance depends on connectivity: median ratios 46.5x, 222.4x, 2.44x respectively. Higher peak traced allocations in every scenario; 3.09x original on partitioned grid. Retain all results; no global speedup claim. Same shared CPU runtime, no full checkout, no GPU/ROS/physical validation. Tail sample quantiles remain descriptive. Acceptance remains pending full integration, independent reproduction and Agent 01/07 review. Agent 12 notified via PR comment; no shared registry modification. Next profile exact/joint hazard estimators, validate input corner cases and consider lower-memory implementation only after ownership review.
