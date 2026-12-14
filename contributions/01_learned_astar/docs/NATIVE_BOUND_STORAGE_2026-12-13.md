# Native bound-storage component microbenchmark — 2026-12-13

## Scope and reproducibility

This is a native Node.js component microbenchmark on generated rescue histograms, not a full A* or LiDAR benchmark. Exact makeRescueTable function text copied from main cbb202fce7bd660291d7aa70c63de3e2456849bc, source blob ec5c34bf4ce1f3e9fb8e5381b8915aed9389cd95, cross-checked by character length 2260 and FNV-1a 3872892510. Direct private repository checkout was not available from the isolated Linux container. A local module exports the exact function; the retained benchmark imports it from the real repository module. The benchmark script was actually run with Node v22.16.0 on Linux x64, Intel Xeon Platinum 8370C, five logical CPUs reported. The retained dense32 reference implements the same subset-zeta transform and clamping without production counters or input-validation overhead. It is not a timed execution of the full production dense path; the comparison can favor dense32 and cannot establish total planner speedup.

Four deterministic generated histogram families, 16 landmarks, 24 independent query tables, 1,024 lookups per table (24,576 per child). Path floor 80; nonzero rescue-mask counts 4, 8, 128 and 2,048, respectively. Histogram counts drawn from 1..4, 1..40, 1..6 and 1..80. One quarter of masks repeat four small masks; remainder pseudorandom. Five repetitions per family/backend, fresh Node child with --expose-gc and small warmup; rotate mode order across repeats. 80 child runs. Before and after measured region call GC outside the timer; time construction and lookups separately via performance.now, CPU via process.cpuUsage, record typed payload bytes, process arrayBuffers and RSS snapshots, and whole-child maxRSS (KiB on Linux). Output digests match across modes and repeats per family (SHA-256 of all 24,576 uint32 results, not an exhaustive mask audit). 1,966,080 total evaluated bound outputs. Input generation, output digest, GC and process startup excluded from timed region; peak RSS includes them. No CPU pinning, independent hardware repeats, isolation from other host load, confidence intervals or causal attribution. Retained raw samples rounded to six decimal places, summary medians calculated per metric; total median is median of per-run build+lookup, not sum of separate medians.

| Histogram | Backend | Retained typed bytes | Median total ms | Median CPU ms | Median peak RSS KiB |
|---|---|---:|---:|---:|---:|
| constant | dense32 | 6291456 | 62.920 | 71.822 | 39292 |
| constant | adaptive | 0 | 2.617 | 5.323 | 32372 |
| constant | sparse | 0 | 2.516 | 5.478 | 32500 |
| constant | auto | 0 | 1.971 | 4.970 | 32372 |
| sparse8 | dense32 | 6291456 | 58.799 | 69.855 | 39280 |
| sparse8 | adaptive | 1572864 | 65.555 | 82.435 | 34844 |
| sparse8 | sparse | 12864 | 5.507 | 10.872 | 32888 |
| sparse8 | auto | 12864 | 5.775 | 10.120 | 33016 |
| medium128 | dense32 | 6291456 | 52.701 | 64.682 | 39592 |
| medium128 | adaptive | 3145728 | 83.925 | 104.492 | 36900 |
| medium128 | sparse | 24576 | 15.899 | 20.618 | 33524 |
| medium128 | auto | 3145728 | 87.797 | 109.358 | 37952 |
| dense2048 | dense32 | 6291456 | 58.545 | 72.543 | 44308 |
| dense2048 | adaptive | 6291456 | 110.379 | 136.946 | 48224 |
| dense2048 | sparse | 307200 | 167.562 | 197.370 | 43344 |
| dense2048 | auto | 6291456 | 102.109 | 128.104 | 48076 |

## Interpretation

Sparse is 10.68x faster than the simplified dense reference for 8 nonzero masks and 3.31x faster for 128 under this fixed lookup workload; for 2,048 it takes 2.86x as long. Constant auto is 31.93x faster, because the exact path floor eliminates tables. The current auto cutoff of 8 misses the medium128 benefit, but this is exploratory evidence, not a universal crossover or basis for tuning on the same samples. Adaptive dense can have lower payload without a time improvement. A conservative production default remains unchanged. The measured memory metrics are process-level snapshots and peak RSS for the microbenchmark child, not robot memory or isolated table memory. RSS includes runtime, inputs and outputs, and arrayBuffers snapshots can differ from theoretical payload. Need real-map full-pipeline native timing and independent lookup distributions before choosing an automatic threshold. Pinned MIT and Orebro raw log files not available in the local environment; no new LiDAR run or physical experiment.

## Reproduce

```sh
node contributions/01_learned_astar/experiments/benchmark_bound_storage_native.mjs 5 > native_storage.json
```

The CI smoke step runs one repetition per combination and checks backend output digests, not timing or RSS thresholds.
