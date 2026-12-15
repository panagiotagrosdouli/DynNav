# C01 — frozen production ERGO on a third real-data-derived map

Predeclared before execution. The original C01 seed-11 MLP was trained on the
0.25 m LILocBench office map. No retraining, checkpoint substitution or changes
to the production search core. Test the public Magazino hallway map distributed
by [Beluga demos](https://github.com/Ekumen-OS/beluga-demos/tree/c94656855a5ad2a494d89e23f320e77d18d7284a/localization/beluga_demo_lidar_localization/maps/magazino_hallway),
described by its maintainers as derived from the [Magazino Cartographer
dataset](https://github.com/magazino/cartographer_magazino). This is a published
derived occupancy map, not a reconstruction from the original bag in this
experiment. Source robot/map chain not independently reconstructed. Upstream
repository license Apache-2.0; no raw map redistribution, review source dataset
terms before redistribution.

- Exact source PGM/YAML byte counts and Git blob identities pinned before
  acquisition; additional SHA-256 recorded. No simulator-generated map.
- ROS y-up, trinary free threshold 0.196, unknown and occupied blocked.
  Crop around all free cells on a 5-cell lattice with margin; preserve
  all free pixels and keep padded pixels blocked. Evaluate native 0.05 m
  and conservative 5x5 all-free reduction to training resolution 0.25 m.
  These are two representations of ONE site, not two independent datasets.
- Existing C++ benchmark: 64 fixed distinct-endpoint draws per representation,
  sampled rather than measured navigation goals. Six timed runs per planner,
  one warmup, alternating order. Independent BFS verifies exact costs and path
  validity. Retain all reachable/unreachable outcomes; latency/expansion
  differences summarized among reachable queries only.
- Model coordinates depend on the raster origin and resolution; the crop
  changes the coordinate frame and the 5 cm grid is out of training scale.
  These shifts are explicit tests, not evidence that the model is invariant.
- No inflation, continuous collision check, physical robot trial, end-to-end
  navigation or claim of speedup. Report negative timing results.

[Workflow](../../../.github/workflows/c01-external-real-map.yml).
## Verified result

[Run 49397310407](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49397310407),
[artifact 16809774370](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49397310407/artifacts/16809774370),
exact source `2dd5015d2f5512b4e5dfd32c4c2c8a2c505ebafd`.
Downloaded ZIP SHA-256 verified
`5319d90df5f18cbc76098904d9768db2194b99bcb95e7755a0660c0d4aa8f4b6`.

| Grid | Free cells | Reachable queries | Learned minus Manhattan median latency | Expansions lower/equal/higher |
|---|---:|---:|---:|---:|
| 5 cm | 138477 | 64/64 | +31.84925 µs | 23/38/3 |
| 25 cm | 4886 | 64/64 | +14.53975 µs | 18/19/27 |

1,536 timed rows, exact BFS parity, zero median expansion difference in both
representations. No speed advantage. One actual map, two resolutions.
Source PGM SHA-256
`d9c845f716c125b2b7da7dcc2ca75fc2296eba4f5b422373b96d640e420ecffa`.
No physical trials, no retraining, no independent site population estimate.
