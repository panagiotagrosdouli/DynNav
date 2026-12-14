# Native Örebro benchmark

Two native Node 22.16.0 runs, Linux x64, AMD EPYC 9V74, five visible logical CPUs, four available parallelism, shared container. Exact planner Git blob verified. Derived 235 x 264 grid, two frozen ALT-16 models as binary64 and 96 tasks transferred from connector reconstruction via lossless encodings. FNV transfer fingerprints matched and native SHA-256 recorded. Independent BFS and retained expansion/inference checksums matched; path certificates checked outside timed sections. The raw source itself was not acquired inside the native environment (DNS restriction).

Per run: seven randomized warm rounds, 4,032 measured searches, 1,152 validation/warmup searches and 582 separate worker searches. Wall time brackets only planner invocation; process CPU batch time includes loop and validation checks. p95 pools query latencies across repeated rounds, not independent samples. Whole-process peak RSS from one fresh worker per method; process startup excluded, decode includes both models. Derived-map decode and landmark setup measured separately. Raw map reconstruction excluded. The Q=96 amortization estimate combines noisy single worker setup and median warm wall time; do not infer setup advantage from this.

| Method | Run 1 ms/query | Run 2 ms/query | Run 1 p95 ms | Run 2 p95 ms |
|---|---:|---:|---:|---:|
| classic | 0.163 | 0.142 | 0.423 | 0.428 |
| euclidean | 0.138 | 0.186 | 0.441 | 0.618 |
| intel_eager | 0.334 | 0.350 | 0.824 | 0.838 |
| intel_lazy | 0.271 | 0.322 | 0.623 | 0.990 |
| mit_eager | 0.325 | 0.337 | 0.846 | 0.807 |
| mit_lazy | 0.272 | 0.296 | 0.731 | 0.716 |

Both classical methods beat both eager/lazy learned methods on warm time in both runs. Classic vs Euclidean ordering reverses, so no classical runtime superiority claim. Lazy reduces time relative to corresponding eager ranker in both runs. Whole process RSS varies; no memory superiority claim. This is native execution, not a controlled confirmatory benchmark.

## Reproduce

Acquire the pinned raw log from [Örebro pilot](OREBRO_EXTERNAL_PILOT.md). From C01:

```sh
node experiments/prepare_native_orebro.mjs /path/to/orebro.gfs.log results/plateau_pairwise_mlp_2026-12-12.json results/orebro_external_pilot_2026-12-12.json > /tmp/orebro_fixture.json
node experiments/benchmark_native_orebro.mjs /tmp/orebro_fixture.json > /tmp/orebro_native_report.json
```

The generator checks all source Git blob identities and derived SHA-256 values. The native benchmark was actually executed from the transferred fixture (second run with exact repository-relative import); generator not independently replayed against raw source. No derived fixture committed because source-data redistribution rights not confirmed. [Retained native summaries](../results/orebro_native_benchmark_summary_2026-12-12.json) retain both runs and full-report SHA-256 identifiers; raw reports exported separately in the session. No fabricated repeat timing or missing-run suppression.
