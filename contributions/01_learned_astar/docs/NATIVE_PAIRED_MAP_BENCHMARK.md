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
