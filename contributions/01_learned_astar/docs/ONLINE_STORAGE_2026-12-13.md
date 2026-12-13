# Online exact storage adaptation — 2026-12-13

Optional online backend: starts sparse (or dense immediately if dense payload is no larger or only dense fits), constant path-floor when possible, cache capacity trimmed to fit per-query typed payload cap. No trained latency coefficients used in this implementation: the previous offline model requires workload metadata not available online. Actual cache misses and pair scans drive irreversible sparse-to-dense promotion. If the next miss would make cumulative scan count reach B=K*2^(K-1)+H, where H is the number of nonzero rescue masks, promote if the old sparse/cache arrays plus new dense table fit maxBytes. B counts dense writes and zeta additions; not a calibrated latency model. Promotion reads the existing exact histogram, applies the same nonnegative subset transform, and releases references to sparse arrays. Every lookup is unchanged mathematically. No cache hit can trigger promotion. If transition cannot fit, keep sparse; if neither representation fits initially, fail explicitly. Cache slots may be reduced to reserve transition headroom. There is no global process memory cap: peakTypedBytes is per-query logical live typed array payload, excluding JS objects, input maps, GC-retained allocations and all other planner memory. stats.boundTableBytes is initial; storageStats().boundTableBytes is current. No automatic demotion. No production default changes.

Ignoring setup and cache/lookup overhead, with the transition feasible and starting sparse, scan-plus-dense-build proxy cost is less than 2B when promoting, and below B before promotion. This is a restricted rent/buy operation-count observation, not a wall-time competitive ratio or a guarantee versus other cache policies.

12 new generated grids, three queries each, five backends and budgets 0/100/500; exact exhaustive A* comparison. Every online mask/query checked against dense32 and fresh tables used in selection. All returned selector fields match. Six controlled synthetic histogram streams separately exercise promotion, locality and tight caps. 412416 grid bound checks, 86400 component checks, 60 winner checks and 180 budget checks.

| Backend | Sum final typed bytes | A* expansions | Calls | Promotions |
|---|---:|---:|---:|---:|
| dense32 | 1649664 | 12505 | 824 | 0 |
| adaptive | 139008 | 12505 | 824 | 0 |
| sparse | 9621 | 12505 | 824 | 0 |
| auto | 137041 | 12505 | 824 | 0 |
| online | 9621 | 12505 | 824 | 0 |

| K | Nonzero masks | Lookups | Hot stream | Sparse scans | Online scans | Online zeta adds | Promotion lookup |
|---:|---:|---:|---|---:|---:|---:|---:|
| 12 | 64 | 128 | false | 8192 | 8192 | 0 | none |
| 12 | 64 | 4096 | false | 258816 | 24576 | 24576 | 389 |
| 12 | 64 | 4096 | true | 512 | 512 | 0 | none |
| 12 | 512 | 4096 | false | 2056192 | 24576 | 24576 | 49 |
| 16 | 128 | 8192 | false | 1047808 | 524288 | 524288 | 4100 |
| 16 | 2048 | 8192 | false | 16758784 | 524288 | 524288 | 257 |

Deterministic replay, cap boundary, cache collision, constant case, integer width thresholds and invalid mask tests executed in isolated JS. No native timing, RSS, real LiDAR or physical run in this stage. No claim that operation counts predict end-to-end latency. The previous trained model remains an offline research result. Default dense32 unchanged.

## Interpretation

Online retains 9,621 typed bytes across 12 separate grid cases, versus 1,649,664 dense32 (99.42% smaller), with identical 12,505 expansions and 824 calls. No grid selection triggers promotion; online equals sparse on this particular workload. In the 16-landmark, 2,048-mask, 8,192-lookup cold component stream, online promotes at lookup 257 and performs 524,288 sparse scans, 524,288 zeta additions and 2,048 dense writes versus 16,758,784 sparse scans. That is a 93.73% reduction in the combined operation-count proxy relative to sparse scans alone, not a time improvement claim. The hot 64-mask stream incurs only eight misses and never promotes. All six tight-cap streams remain sparse. The full dense backend performs 3237888 zeta additions across the separate grid cases; dense32 count taken from its preprocessing statistics rather than per-query storage statistics. No learned online latency model, dynamic cache resizing after initialization, global memory cap, real map replay or native runtime improvement established.

## Reproduction
```sh
node contributions/01_learned_astar/experiments/eval_online_storage.mjs
node contributions/01_learned_astar/tests/test_online_storage.mjs
```
