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
Execution pending on this revision.
