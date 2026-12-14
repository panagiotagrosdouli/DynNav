# Native C01 paired archived-map benchmark

The runner uses the exact production C++ search header shared by both Nav2
plugins. It does not duplicate the learned model or substitute a Python planner.
The two retained TurtleBot3 Gazebo map rasters and the constructed G1 corridor
map are frozen inputs. The map conversion is ROS trinary free threshold 0.196,
negate 0, with raster rows flipped; unknown/occupied cells are blocked. No
inflation or dynamic updates are simulated. Identical converted grids are
deduplicated by SHA-256, not treated as independent maps.

For each unique grid: 64 deterministic distinct-endpoint draws from free cells
(seed 20261214), including unreachable pairs. Independent BFS checks shortest
unit-edge cost and each returned path is validated. Six timing repeats per
method after one warm-up, balanced AB/BA order. Raw nanoseconds, expansions,
neural calls and cost are retained; the query, not each repeated timing, is the
paired analysis unit. Report median paired differences descriptively, not as
statistical evidence of cross-site efficacy. Model inference and allocations
are included; ROS middleware and path serialization are not.

Run from repository root with Python/Pillow and a C++17 compiler:

```bash
g++ -std=c++17 -O3 -Iros2_ws/src/dynnav_nav2_cpp/include contributions/01_learned_astar/experiments/native_map_benchmark.cpp -o /tmp/c01-native-map
python contributions/01_learned_astar/experiments/native_map_benchmark.py --binary /tmp/c01-native-map --output results/c01-native-map
```

[CI workflow](../../../.github/workflows/c01-native-map-benchmark.yml).
The results must be taken from a completed run; no latency advantage or
physical execution is asserted by adding this protocol.

## Executed result — 2026-12-14

[Executed paired benchmark](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49342205127/artifacts/16783918277): 128 paired queries on two distinct grids (the archived static and dynamic TurtleBot3 rasters are identical), 1,536 timed searches; all BFS cost/path checks passed. Median learned-minus-Manhattan latency was +4.5185 µs on TurtleBot3 and +9.1795 µs on G1, with zero median expansion difference on both. No speed advantage is demonstrated.

Source `a444757ff1180834e6de7a4cf84297bf56f62fe3`, run 49342205127, artifact 16783918277. Downloaded ZIP SHA-256 verified against GitHub: `e341858b208cbc6e7126d6f902bd971ce0daefc36489204321217751ef8ba7b5`. All 128 draws reachable. On TurtleBot3, learned expansions were lower/equal/higher on 5/53/6 queries; on G1, 5/55/4. Learned latency was lower on 11/64 and 3/64 respectively, comparing within-query medians. These are descriptive offline timings, not ROS end-to-end or cross-site generalization.
