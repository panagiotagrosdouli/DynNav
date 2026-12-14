# C04 — Single-cell returnability and mandatory separators (2026-12-14)

Exact connectivity under any single internal vertex deletion of prior four-connected point-cell graph, endpoints protected; no probabilistic closure, footprint, causal trigger or physical return claim. Exploratory replay of historical pinned preprocessed LiDAR mirrors and archived endpoints; later labels used only for evaluation.

## Mathematical contract

Let G be the prior undirected four-connected free-cell graph and b the protected base. Root a depth-first search at b. For a tree edge u→v, the DFS subtree of v has no connection to a proper ancestor of u exactly when low[v] >= disc[u]. If u is not b, deleting u separates every target in that subtree from b. Conversely, every internal vertex separating a reachable target from b is an ancestor on its DFS tree path satisfying this inequality on the next tree edge. The recurrence counts all such vertices, excluding b and the target itself; zero means returnability under every single internal cell deletion, **with both endpoints protected**. Directly adjacent endpoints are consequently robust even if no alternate path exists. This is the standard low-link/articulation characterization, not a novelty claim. Iterative DFS and propagation cost O(V+E) per base; listing cut witnesses costs O(tree depth) per query. Multiple-cell, correlated and action-triggered hazards require a different model.

## Executed evidence

Exhaustive software controls across 511 nonempty 3x3 masks, 9216 ordered distinct endpoint pairs and 25856 independent BFS deletion checks passed in connected JS. Reconstructed both pinned source mirrors, checking source Git blob metadata and ASCII byte lengths; native CLI additionally hashes bytes. Reproduced prior free-cell and later-label partition counts and every archived query's prior and later connectivity status. No later labels entered the prior cut model.

| Site | Pairs | Robust to one internal deletion | Fragile | Distinct mandatory cells | Fragile despite both endpoint degrees >=2 | Max mandatory cells |
|---|---:|---:|---:|---:|---:|---:|
| Intel Research Lab | 90/90 | 90 | 0 | 0 | 0 | 0 |
| MIT CSAIL | 90/90 | 48 | 42 | 4 | 42 | 4 |

All archived pairs are retained, including status and cut witnesses. Later-observed occupancy on a particular route is not disconnection of the return graph; retain them separately. Unknown labels are not free. Both sites previously showed observed-block-only connectivity on all matched pairs, so there is no positive observed disconnection event against which to validate prediction. This study measures structural vulnerability, not hazard frequency, causal irreversibility, physical safety or independent confirmation. Raw files are not redistributed. Mirror pose, scanner calibration and licensing limits remain. Native Node and ROS/Gazebo not executed here.

Reproduce with locally acquired pinned mirror files named intel.json and csail.json:

```bash
node contributions/04_irreversibility_returnability/experiments/eval_single_cell_returnability.mjs /path/to/inputs evidence/c04_two_site_route_minimax_2026-12-11.json /tmp/c04-single-cell.json
```

Source revision: `115cb02be6de1f5c77c01af3593ba6b52e799231`; archive blob: `e3c82ccce7a3a482abe6ce1fd005e2c13afbfae6`. Next: explicitly controlled multi-cell closures, protected endpoint/footprint sensitivity and independent closed-loop return trials.
