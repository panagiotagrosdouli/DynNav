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

## Continuation — exact hazard enumeration (2026-12-16)

Main unchanged; PR #523 open draft, mergeable, no submitted reviews. DNS clone still blocked. Locally reconstructed independent and joint oracle modules and verified exact blob hashes (see new evidence JSON). Initial joint reconstruction missed one blank line; corrected and verified before profiling. No full checkout. Environment AMD EPYC 9V74 virtual CPU, Python 3.13.5/GCC 14.2.0, Linux 6.18.64, affinity 0-4, CPU quota 4 cores, 4 GiB cgroup memory, single-threaded. No native build or GPU. New experimental candidate builds base adjacency once per query and filters closed cells during BFS; preserves support, mass order, conditioning and validation of standard immutable input topology. No cross-query cache. Original oracles unchanged.

Run: python -m benchmarks.agent10.hazard_benchmark. Correctness only: python -c "from benchmarks.agent10.hazard_benchmark import verify; print(verify())". Actual 1006 matching checks (values or ValueError strings), including randomized standard GridMaps, hazard limits, analytic series probability and dependent conditioning including impossible observation. Compileall passed. Benchmark: 12x3 two parallel corridors joined at ends, 10 hazard cells (five per corridor), 1024 realizations, uniform .25 independent probabilities and parity-weighted dependent joint distribution; separate plain and dense risk/uncertainty layer cases. Each 12 wall/CPU samples after 2 warmups, alternating order, separate tracemalloc. Exact output independent .41829586029052734, joint .06201171875. Different distributions, not an accuracy comparison. Raw samples and profile records in benchmarks/agent10/results/2026-12-16-hazard.json (transcribed from actual local output; script source hashes checked).

| Case | Original p50/p95/p99 ms | Candidate p50/p95/p99 ms | Peak traced bytes original/candidate |
| --- | --- | --- | --- |
| Independent plain | 12.650/19.503/20.361 | 2.865/3.697/3.762 | 5888/6696 |
| Independent layered | 22.968/25.698/26.483 | 2.704/3.028/3.102 | 10112/6672 |
| Joint plain | 17.617/19.522/19.874 | 7.314/10.303/11.122 | 612720/613304 |
| Joint layered | 28.406/37.500/44.928 | 7.219/8.350/8.381 | 616696/613304 |

Original layered independent profile 53.504 ms inclusive, map reconstruction 27.774 ms/1024 calls, reachability 21.269 ms/1024 calls. Joint layered 77.954 ms inclusive, map construction 30.318 ms/1024 calls, joint belief validation 22.890 ms. Inclusive times overlap. Median ratios 4.42x, 8.50x, 2.41x, 3.93x in table order. Peak memory increases 13.7% in independent plain and 0.095% in joint plain; decreases 34.0% and 0.55% in layered cases. Not RSS. Tail quantiles descriptive only.

Complexity: A grid area, V free vertices, E edges, H non-current hazards, S safe set size, L risk/uncertainty entries, B static obstacles. Original independent enumeration worst-case O(2^H*(H+B+L+S+V+E)); candidate O(A+E+L+B+S+2^H*(H+S+V+E)) with query-local O(V+E+H+S) auxiliary memory. Joint explicit support M requires O(MH) validation/conditioning and worst-case O(M*(S+V+E)) traversal after graph preprocessing; may be exponential in H and support storage dominates. No claim of polynomial scaling. Limitations: no large sparse map crossover measurement; candidate scans entire grid even for small support; standard stable GridMap/mapping semantics only, custom subclasses and concurrent mutation not verified. Lower-memory structural candidate and critical-cut approximation analysis deferred to next cycle. Integration, independent researcher reproduction, native, simulation, recorded-data and hardware validation still not performed. No production module edited; retain draft and seek Agent 01/07/12 review.

## Continuation — compact structural graph (2026-12-16)

Resumed from a4ec65ca3e04d57614ca3ccb1d72fcbef03c7b80, PR #523 open draft, mergeable, no submitted reviews. Main unchanged. Prior DNS blocker remains; used existing reconstructed, blob-verified local source subset without repeating clone. New benchmark-only compact_map uses indexed vertices, signed 64-bit arrays, bytearray counters, on-demand neighbors and releases graph construction buffers before result allocation. Standard stable GridMap semantics only. Same asymptotic O(A+V+E+S) time, O(V+S) working storage for four-connected grid; reduced constants, no new scientific approximation.

Executed: python -m compileall -q benchmarks/agent10/compact_candidate.py benchmarks/agent10/compact_benchmark.py; python -m benchmarks.agent10.compact_benchmark > /tmp/agent10-compact.json. Both passed. 6244 exact comparisons against original production function (6144 exhaustive configurations, 100 seeded weighted random maps); output order checked in exhaustive and matched benchmark cases. Repeated test input family now tests a different implementation; do not describe as 6244 new unique scenarios. No full checkout, native, simulation, recorded-data, physical or independent researcher reproduction. Same single-threaded CPU environment. 12 repetitions, two warmups, alternating methods, separate tracemalloc. Original implementation used for correctness but not timed this cycle; matched comparison against prior linear_map only.

| Case | Previous p50/p95/p99 ms | Compact p50/p95/p99 ms | Previous/compact peak bytes |
| --- | --- | --- | --- |
| Open20 | 1.34708/1.48508/1.52357 | 1.16721/1.34326/1.44025 | 214124/94715 |
| Random20 | 0.96903/1.08185/1.09659 | 0.78902/1.19839/1.37676 | 116680/58860 |
| Partition30 | 3.94979/35.86181/65.10149 | 3.12287/3.88921/4.16955 | 559300/199175 |
| Isolated20 | 0.66253/0.88788/0.95220 | 0.59586/0.72888/0.75805 | 94136/46419 |

Memory reductions 55.8%, 49.6%, 64.4%, 50.7%. Median improvements across four cases, but random-map p95/p99 regression. Prior candidate partitioned-map 72.411411 ms outlier retained (cause not established). Tail quantiles descriptive only. Raw samples preserved in benchmarks/agent10/results/2026-12-16-compact.json, transcribed from local executed JSON. No production changes. Candidate remains experimental pending Agent 01/07/12 review and full integration.

Continuous execution protocol: requested hourly scheduled Agent 10 task with single bounded work package and no self-merge/deployment/purchases. Automation creation returned too_many_active_automations, current_count=7, plan_limit=5. No task created, disabled or changed. Cannot claim autonomous 24/7 execution. Next manual session resume from branch head, inspect PR and coordination, prioritize critical-cut approximation error and large-sparse hazard crossover. No shared task registry edits.

## Continuation — critical-cut boundaries and exact-estimator crossover (2026-12-16)

Resumed from c332d1f2ea91d39251e226b44e9771868af55eb3. Main unchanged at pinned baseline; PR #523 open draft, no submitted reviews. Existing local reconstruction used rather than repeated DNS failure. Verified source and prior candidate Git blobs; reconstructed critical-cut source matches f04408b0a54f012d936a110a913834023352e4df. Executed python -m benchmarks.agent10.cut_crossover > /tmp/agent10-cut-crossover.json and python -m compileall -q benchmarks/agent10/cut_crossover.py successfully. Seven measured samples per method after two warmups, alternating order. Wall time only, no CPU time recorded this cycle; separate tracemalloc. Raw samples and all accuracy pairs transcribed into benchmarks/agent10/results/2026-12-16-cut-crossover.json. Linux 6.18.64 x86_64, Python 3.13.5, same shared runtime.

132/132 cases met tested upper-bound inequality with absolute tolerance 1e-12; 12 analytic cases (six probabilities each for series and parallel), 120 randomized 5x5 maps with up to six independent hazards. Series exact (1-p)^2 equals bound. Parallel exact 1-p^2 versus bound 1; at p=1 exact zero but upper bound one. Known limitation of singleton cuts, not novelty. Random positive gaps >1e-12: 29/120; mean gap .0830255, maximum .9. Does not prove universal correctness. Upper bound must not be used as a certified lower safety bound.

Negative performance results: near safe cell, few hazards distant from start, unobstructed maps. Original/eager candidate p50 wall ms and peak traced bytes:
- 64x64 H=0: .00636/6.215404 ms; 2056/1526808 B.
- 64x64 H=1: .017737/6.626084 ms; 2960/1526816 B.
- 128x128 H=4: .148263/27.13789 ms; 4912/6476912 B.
All timed and memory runs returned 1.0. Eager whole-grid adjacency causes severe crossover regression where BFS terminates locally. Retain all samples including 67.262725 ms and 90.462451 ms candidate outliers. Do not accept unconditional eager estimator replacement. Hypothesis for next task: lazily cache adjacency only for visited vertices within one query; preserve enumeration/conditioning and validate against exact oracle, matched near and far scenarios. No production changes. No full integration, physical, native or GPU validation. Prior schedule quota unchanged; no repeated scheduling attempt.

## Continuation — corrective lazy adjacency candidate (2026-12-16)

Resumed from 1b3242c07f79a6060df004996592857cbfa12eff, which preserves negative eager crossover evidence. Refactored only Agent 10 benchmark modules; shared probability enumeration and conditioning code unchanged, lazy=False default retained. Lazy=True builds and caches adjacency on first expansion of a vertex in one query, no whole-area preprocessing and no cross-query cache. Prior eager timings reproduce from their historical pinned commit; source hashes changed for hazard_candidate.py and hazard_benchmark.py in this commit. No production module edited. For U distinct expanded vertices across realizations, extra cached graph storage O(U) on a four-neighbor grid; worst case U=V, exponential enumeration complexity unchanged. Assumes stable standard GridMap throughout query.

Executed python -m compileall -q benchmarks/agent10/hazard_candidate.py benchmarks/agent10/hazard_benchmark.py benchmarks/agent10/lazy_benchmark.py and python -m benchmarks.agent10.lazy_benchmark > /tmp/agent10-lazy.json. Passed 1006 lazy and 1006 refactored eager differential/analytic checks against original; same previously used seeded inputs, not new unique scenarios. All matched timed and traced-memory output comparisons exact. Linux 6.18.64 x86_64, Python 3.13.5, shared CPU, two warmups, nine measured repetitions per method, rotating three-method order, separate tracemalloc. Raw CPU and wall arrays transcribed into benchmarks/agent10/results/2026-12-16-lazy.json.

| Case | Original/eager/lazy p50 ms | Original/eager/lazy p95 ms | Peak traced bytes original/eager/lazy |
| --- | --- | --- | --- |
| Near64 H0 | .008403/6.410577/.018969 | .024893/6.911185/.021224 | 2056/1526720/2784 |
| Near64 H1 | .026079/6.574415/.023926 | .035343/43.572905/.040655 | 2984/1526792/2856 |
| Near128 H4 | .112901/24.533957/.063336 | .157486/77.018397/.083196 | 3768/6477648/3048 |
| Far independent H10 | 11.820544/2.881700/2.736671 | 14.869491/3.203346/3.399302 | 5888/6736/6872 |
| Far joint H10 | 17.676425/7.356516/7.485791 | 18.765745/8.507799/8.486742 | 612720/613296/613432 |

Lazy solves severe eager preprocessing regression in tested near queries (near128 387.4x vs eager, 1.78x vs original), but zero-hazard original faster, joint far eager slightly faster, and far independent lazy p95 worse than eager. Preserve all outliers; nine samples are descriptive. No unconditional production selection. Next evaluate direct zero-hazard fast path and larger support/distant-map memory crossover, native parity after coordination. Agent 12 handoff via PR comment. Full integration, independent researcher reproduction, GPU, physical, and ROS2 validation outstanding. Schedule quota blocker unchanged, no retry. Draft pending review.

## Continuation — exact support reduction and streaming conditioning (2026-12-16)

Resumed from 07c1811761ccfaaf78a6a0d190ad96eefd1f6892. Main now 581b850a7a9006ddc683310bf9f8fdbe53d5251f, 3 commits ahead of pinned baseline; comparison reports only C03 README and live-repeat evidence changes. Relevant grid and oracle blobs unchanged and local hashes verified. PR #523 open draft, no submitted reviews. Existing local reconstructed source subset reused; full integration remains unverified. No new scheduling attempt after previous quota failure.

New isolated support_candidate.py: independent zero-unresolved-hazard fast path calls original reachability predicate; deterministic events p=0 or p=1 restrict product choices to one flag, preserving original sorted event order and multiplication order, validation, declared hazard limit and every positive-mass realization. For U uncertain events among H unresolved hazards, enumeration count becomes 2^U, not polynomial when U=H. Joint streaming uses existing unique immutable support keys after start-open conditioning. Surviving keys never include start, hence removal of start is identity and no aggregation is needed; sum and traversal remain in original order with 0.0+mass to match original accumulation. Avoids a second support mapping; validation unchanged and original joint input still requires support-sized memory. Assumes stable standard input mapping and GridMap. No production changes.

Executed from /tmp/dyn10: python -m compileall -q benchmarks/agent10/support_candidate.py benchmarks/agent10/support_benchmark.py; python -m benchmarks.agent10.support_benchmark > /tmp/agent10-support.json. 1006/1006 existing differential/analytic checks pass for new candidates, including exception string comparisons; repeated scenario family, not unique new cases. All timed and memory outputs matched exactly. Linux 6.18.64 x86_64, Python 3.13.5/GCC 14.2.0, AMD EPYC 9V74 virtual CPU, affinity 0-4, CPU cgroup quota 4, RAM limit 4 GiB. Two warmups, seven measured repetitions, rotating three-method order, wall and CPU time per call. Zero-hazard case uses batches of 100 to mitigate measurement overhead; others single-call samples. Equality check is inside timed loop for every method. Separate tracemalloc runs exclude preallocated input distribution, not total RSS. Raw arrays transcribed from executed JSON in benchmarks/agent10/results/2026-12-16-support.json.

| Case | Original/lazy/support p50 ms | Original/lazy/support peak traced bytes |
| --- | --- | --- |
| Zero | .00664634/.00760579/.00647848 | 2056/2784/2056 |
| Independent H12 U2 | 6.076713/5.248853/.053671 | 2840/4072/4032 |
| Independent H12 U12 | 28.04631/8.673584/8.707865 | 3888/4408/4368 |
| Joint H8 | 2.017726/1.132039/1.182365 | 51128/50848/2792 |
| Joint H10 | 10.999936/8.715117/8.158666 | 273888/273592/3344 |
| Joint H12 | 43.720973/32.249775/28.737142 | 1327584/1327288/3344 |

Median ratio original/support 113.2x in deterministic-heavy H12 U2, not generalizable; all-uncertain case support slightly slower than lazy, joint H8 support slower than lazy, zero case tiny difference/no robust claim with seven samples. Joint H12 traced incremental allocation reduction 99.75% vs lazy; input distribution excluded, no claim of constant total memory. Independent support peak exceeds original on H12 workloads. No timings on CI shared runner, no integration, independent researcher reproduction, GPU, physical, native or ROS2 validation. Next: differential tests for deliberately invalid distributions and stable floating-point order, large sparse/dense maps, profile other planning code after coordination. Agent 12 handoff via PR comment. Draft pending review.
