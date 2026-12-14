# Lossless memory-efficient certified bound storage (2026-12-13)

Synthetic exact-algorithm pilot. The existing per-query histogram H(R) counts reachable vertices not already excluded by Manhattan, indexed by rescue masks. For selected mask S, F(S)=max(C+1,sum_{R: R&S=0} H(R)). The original dense32 backend uses a Uint32 subset-zeta table. Three optional backends implement the same formula:

- adaptive: if total histogram count <= C+1, return constant C+1 with no typed table. Otherwise choose uint8/16/32 by total histogram count (<=255, <=65535, else uint32). Every partial zeta sum is nonnegative and bounded by the total, so the transform cannot overflow. The floor C+1 is applied outside the table, so its value need not fit the count type.
- sparse: store nonzero rescue masks as uint16 (K<=16) and counts with the same lossless width. Sum entries with disjoint masks on demand, apply path floor; direct-mapped cache uses full mask+1 tags and uint32 values. Collisions evict, never approximate; cache may be disabled. Constant queries use no cache.
- auto: constant first; otherwise select sparse only when <=8 nonzero masks and sparse payload plus configured cache is smaller than adaptive dense. This is a fixed heuristic, not a learned or measured latency optimum.

Original dense32 remains default and original histogram/transform path preserved. Other modes construct a temporary JS Map; JS Map/array/object/allocator overhead, temporary BFS distances, JS heap and peak RSS are NOT measured by typed payload byte counts. Sparse cache includes tag and value arrays, 8 bytes/slot. Constant queries still have metadata. Zeta additions and sparse pair scans are separate operation counts, not directly comparable elapsed time. Auto's threshold and 64-entry cache are fixed exploratory choices.

12 generated maps, walls/random/rooms, three detour-enriched calibration queries each, 16-landmark cases include all 1,820 and 12,870 feasible subsets. Every mask/query is compared against original dense32; fresh tables for full and 0/100/500 budget runs to avoid cache warmup from exhaustive comparison. Exact winner independently checked against exhaustive A* and all selector return fields matched to dense32. 1649664 bound equality checks, 48 full winner checks and 144 budget checks. Count-width thresholds 255/256/65535/65536, mask 65535, constant queries, cache collision and invalid histogram/overflow tested in isolated JS.

| Mode | Retained typed bytes (sum of cases) | A* expansions | Zeta additions | Sparse pair scans |
|---|---:|---:|---:|---:|
| dense32 | 1649664 | 24257 | 3237888 | 0 |
| adaptive | 76800 | 24257 | 578560 | 0 |
| sparse | 9648 | 24257 | 0 | 14080 |
| auto | 74339 | 24257 | 552960 | 5048 |

Exhaustive work 796738, calls 48168. Byte sum across separate cases is not simultaneous memory. No real LiDAR, physical experiment, elapsed time or process memory claim. Native CLI/CI pending; deterministic smoke and storage contracts passed in isolated JS.

## Interpretation

Across the 12 separate test cases, adaptive reduces retained typed-byte sum by 95.34%, sparse by 99.42%, and auto by 95.49%, with identical A* work (24257) and calls (1357). 18/36 query tables are constant. In the 16-landmark k=4 map all three queries are constant; in the k=8 map sparse retains 566 bytes versus 786432 original typed bytes. Sparse incurs 14080 pair scans and 1779 cache misses; auto avoids some scans but retains more table bytes. These small synthetic grids favor low raw counts and sparse rescue masks; no extrapolation of these ratios to real LiDAR maps or total process memory is justified. Constant representation uses metadata and does not mean zero memory for the algorithm. Keep original default until native and real-map benchmarks.

## Reproduce
```sh
node contributions/01_learned_astar/experiments/eval_bound_storage.mjs
node contributions/01_learned_astar/tests/test_bound_storage.mjs
```
