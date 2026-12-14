# C01 — anchored and lazy plateau-aware neural ranking

Date: 2026-12-12. Exploratory offline study; two exposed real LiDAR-derived sites, not independent confirmation. This extends [headroom study](PAPER_HEADROOM_STUDY_2026-12-12.md). No physical robot trials.

## Prior art and hypothesis

Corrêa, Pereira and Ritt (IJCAI 2018), [Analyzing Tie-Breaking Strategies for the A* Algorithm](https://www.ijcai.org/proceedings/2018/655), established optimal-expansion tie-breaking and cost adaptation. Tolpin et al. (IJCAI 2013), [Toward Rational Deployment of Multiple Heuristics in A*](https://ijcai.org/proceedings/2013/106), and Karpas et al. (Artificial Intelligence 2018), [Rational deployment of multiple heuristics in optimal state-space search](https://doi.org/10.1016/j.artint.2017.11.001), established lazy and rational selective heuristic computation. C01 does not claim either concept is new. The candidate empirical contribution is diagnosing attainable headroom, using a bounded learned tertiary preference, and measuring exact eager/lazy equivalence, cross-site effectiveness and overhead with strong ALT baselines. Full prior-art comparison still required.

## Method and exactness

For a fixed unit-cost undirected grid, let h be integer-valued consistent ALT including Manhattan, f=g+h. Train a shared 12-12-1 tanh ranker with pairwise logistic loss log(1+exp(s_positive-s_negative)). Training labels: among nodes with d(start,u)+h(u)=C*, positive iff d(start,u)+d(u,goal)=C*. Sample 64 pairs per eligible development query, 24 stochastic epochs, deterministic seeds. No exact test-goal distances enter deployable ranking features. Features: 9 local/geometric values, h/100, g/100, (h-Manhattan)/100; no absolute map coordinates. Six separate models (3 landmark budgets x 2 site directions) use opposite-site queries only, which have been exposed in earlier studies.

The raw rank as secondary priority was harmful. Define anchored priority (f, h+alpha*tanh(s), serial). For 0<=alpha<1/2, two distinct integer h values differ by at least 1, whereas score perturbations differ by less than 2alpha<1, so their classical order is unchanged. For equal h, ranking is deterministic; FIFO serial resolves equal computed scores. Primary f remains exact for every finite alpha, retaining optimality under the existing assumptions, not guaranteeing expansion or runtime improvement.

Lazy implementation: heap of (f,h) buckets. Filter stale/closed candidates; evaluate and cache the exact eager secondary expression only when at least two live entries compete in the best bucket. A singleton has no competing secondary rank. At each selection the best live bucket agrees with eager f,h order and the best live candidate agrees with eager computed score and serial. With identical successor order and relaxation, induction yields identical expansion selection; finite deterministic scores, exact integer f,h and alpha=.25 required here. Empirically verified counts and offers, not full trace hashes. Bucket scans and filtering have their own cost; no performance theorem.

Path checks in memory: parent chain from returned goal to start, exact number of unit edges, traversable cells and neighbor adjacency. They do not establish physical clearance, controller performance or independently stored trajectory certificates. All cost checks use exact BFS oracle. Unreachable cases not included in this real-map study.

## Executed experiments

Full pinned mirror input reconstructions: Intel 910 scans and MIT 406, same 144 exposed generated queries. Source blob identities and lengths checked. No new site. 20,288 sampled training pairs (with replacement, not unique observations); six trained networks, all training losses decreased.

1. [Pairwise MLP](experiments/eval_plateau_pairwise_mlp.mjs): 1,728 searches, four methods x 432 query-budget combinations. Raw rank increases expansions 96.82–259.96% across budgets/sites; training loss is not a planning metric. [Results](results/plateau_pairwise_mlp_2026-12-12.json).
2. [Anchored rank](experiments/eval_anchored_plateau_rank.mjs): 2,160 searches, alpha=0,.25,1,4,16; same frozen networks. All paths and costs checked. Alpha=.25 investigated after negative raw-rank result, not a preregistered selection. [Results](results/anchored_plateau_rank_2026-12-12.json).
3. [Goal-cluster bootstrap](experiments/audit_anchored_rank_clusters.mjs): 10,000 resamples per site-budget, 24 goal clusters/site; exploratory percentile intervals, no multiplicity correction or site-population inference. [Results](results/anchored_rank_clusters_2026-12-12.json).
4. [Lazy rank](experiments/eval_lazy_anchored_rank.mjs): 432 searches, all costs and paths valid; eager/lazy expansion, below-optimum/plateau counts and offers match on every query. [Results](results/lazy_anchored_rank_2026-12-12.json).
5. [Warm timing](experiments/benchmark_plateau_rank_warm.mjs): six randomized method orders per site-budget, one warmup per method, 72 queries per batch. 7,776 timed searches + 1,296 warmup searches. Subtotal before cheap tertiary controls: 13,392 search executions including repeated controls/warmups (not independent tasks). All timed and warmup results checked for cost, path validity and expansion agreement. Date.now coarse milliseconds, isolated JS runtime with unknown hardware/load; no production CPU/p95, cold start or amortized claim. BFS oracle outside timing, path validation inside; preprocessing separate (both map reconstructions 1026 ms, 16-landmark builds MIT 207 ms and Intel 107 ms in this run only). [Timing results](results/plateau_rank_warm_timing_2026-12-12.json).

| Site | k | Anchored expansion saving % | 95% within-site cluster CI | Lazy call saving % | Classical ms/query | Eager ms/query | Lazy ms/query |
|---|---:|---:|---|---:|---:|---:|---:|
| MIT | 4 | -5.09 | [-11.47,-0.06] | 57.14 | 3.88 | 14.49 | 7.31 |
| MIT | 8 | -5.95 | [-12.56,1.25] | 55.92 | 2.48 | 8.81 | 4.78 |
| MIT | 16 | 4.12 | [-3.34,12.27] | 47.36 | 2.78 | 7.26 | 4.50 |
| Intel | 4 | 17.71 | [4.10,29.01] | 45.04 | 1.36 | 3.44 | 2.35 |
| Intel | 8 | 19.29 | [5.65,30.84] | 43.01 | 1.50 | 3.23 | 2.29 |
| Intel | 16 | 18.63 | [3.18,33.94] | 40.99 | 1.71 | 3.56 | 2.49 |

Times are medians of batch duration divided by 72, not median individual latency. The lazy version reduces calls and warm batch time versus eager, but all six lazy configurations remain slower than classical at the same k. The primary timed efficacy claim is therefore **not supported**. Positive expansion findings remain exploratory.

## Reproduce

From the contribution directory, acquire the same source files with DataSet paths following [provenance](SOURCE_REPLAY_VERIFICATION_2026-12-10.md). Use a temporary output directory; do not overwrite retained evidence.

```bash
mkdir -p /tmp/c01-plateau-replay
D=/path/to/pinned/mirror
H=results/cross_site_neural.json
P=results/alt_residual_learning_2026-12-12.json
M=results/plateau_pairwise_mlp_2026-12-12.json
A=results/anchored_plateau_rank_2026-12-12.json
L=results/lazy_anchored_rank_2026-12-12.json
node experiments/eval_plateau_pairwise_mlp.mjs "$H" "$P" "$D" > /tmp/c01-plateau-replay/model.json
node experiments/eval_anchored_plateau_rank.mjs "$H" "$P" "$D" "$M" > /tmp/c01-plateau-replay/anchor.json
node experiments/audit_anchored_rank_clusters.mjs "$A" > /tmp/c01-plateau-replay/clusters.json
node experiments/eval_lazy_anchored_rank.mjs "$H" "$P" "$D" "$M" "$A" > /tmp/c01-plateau-replay/lazy.json
node experiments/benchmark_plateau_rank_warm.mjs "$H" "$P" "$D" "$M" "$L" > /tmp/c01-plateau-replay/timing.json
```

Evaluation functions executed in isolated JavaScript; the standalone Node exhaustive CLI was independently executed successfully after shared-core refactoring. Raw-source Node CLI and full CI not independently executed. Timing is not expected to match byte-for-byte; report hardware, runtime version, repeat conditions, clock and cold/warm measurements in a clean environment.

## Stronger tertiary controls and exhaustive synthetic verification

[Cheap tertiary baseline code](experiments/eval_cheap_tertiary_baselines.mjs) and [retained results](results/cheap_tertiary_baselines_2026-12-12.json): 3,024 additional searches (seven methods including classical on 432 query-budget combinations), all optimal with valid in-memory paths. Six bounded deterministic tertiary preferences (Euclidean, straight-line deviation, low/high local degree, low/high ALT-Manhattan gap) preserve the primary integer f,h ordering. Learned anchored outcomes were retained, not rerun here.

| Site | k | Classical expansions | Learned anchored | Best observed simple control | Expansions |
|---|---:|---:|---:|---|---:|
| MIT | 4 | 607.44 | 638.33 | Euclidean | 587.31 |
| MIT | 8 | 295.33 | 312.90 | Euclidean | 283.61 |
| MIT | 16 | 215.92 | 207.01 | high degree | 205.11 |
| Intel | 4 | 124.96 | 102.83 | Euclidean | 99.19 |
| Intel | 8 | 116.29 | 93.86 | Euclidean | 92.13 |
| Intel | 16 | 101.26 | 82.40 | Euclidean | 79.29 |

**No learned expansion advantage over the best observed cheap tertiary control in any of the six comparisons.** This is a descriptive post-hoc comparison, not an independently selected best classical policy. The earlier improvement over classical FIFO within equal f,h does not justify a learned advantage claim. Include cheap controls in all prospective protocols.

[Exhaustive synthetic control](experiments/test_plateau_exhaustive_3x3.mjs) and [result](results/plateau_exhaustive_3x3_2026-12-12.json): all 512 binary obstacle masks of a 3x3 four-neighbor grid, 9,096 reachable ordered free endpoint pairs including 2,304 start=goal cases, 2,424 unreachable pairs identified by BFS and excluded from reachable-only search. Manhattan and one component landmark, 18,192 query-heuristic combinations, 72,768 search executions (classic/oracle/eager/lazy), all optimal valid paths and exact oracle floor, eager/lazy expansion and offer count equivalence. Deterministic synthetic rank only. This is finite implementation verification, not general proof or evidence from real robots. The six runners now import the same [shared core](experiments/plateau_search_core.mjs). Four deterministic real-map reports and the synthetic report were reexecuted after refactoring and matched exactly. An independent Node v22.16.0 Linux x86_64 run of the exhaustive test, with both exact source Git blobs verified and syntax checked, passed all 72,768 searches. See [regression evidence](results/plateau_shared_core_regression_2026-12-12.json). The raw-source Node replay remains blocked by DNS.

Additional replay:
```bash
node experiments/eval_cheap_tertiary_baselines.mjs "$H" "$P" "$D" "$A" > /tmp/c01-plateau-replay/cheap.json
node experiments/test_plateau_exhaustive_3x3.mjs
```

Total real-map search executions in this round: **16,416**, including repeated baselines, timing and warmups; same 144 queries, no new independent sites. Additional synthetic executions: **72,768**, not included in real-map count. All reported conclusions are exploratory. Candidate paper direction is a carefully controlled negative/diagnostic study unless new independent experiments show meaningful improvement over strong nonlearned controls.

## Remaining publication gates

1. New physical acquisition sites: [StachnissLab pre-2014 robotics datasets](https://www.ipb.uni-bonn.de/datasets/) includes Freiburg 079; [Radish](https://radish.sourceforge.net/) has recorded robot data; [COLD-Freiburg](https://www.cas.kth.se/COLD/cold-freiburg.html) provides synchronized range scans and odometry. Candidate sources only; no bytes acquired for these sites, no license or independence certification. Freeze site assignment and rights/provenance before acquisition/evaluation. Intel/MIT are development data.
2. Official comparator reproduction and prior-art review; small-graph exhaustive control, unreachable tasks and independently retained path certificates. Cheap topology-only tertiary baselines are now executed and dominate the anchored rank in all six descriptive comparisons. Prioritize a shared optimized queue and prospective matched comparison over adding unrelated architectures.
3. Prospective timing protocol: actual Node/native hardware, per-query p50/p95, cold/warm workload, memory, preprocessing amortization and inference overhead. No tuning on test sites.
4. Full CI: issue #298 unresolved, no bypass. Physical/dynamic extensions remain separate from this scoped static-grid paper.

Do not claim a new general A* algorithm, production acceleration, independent-site generalization or physical safety from these results.
