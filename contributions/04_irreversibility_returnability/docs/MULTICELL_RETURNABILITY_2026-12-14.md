# C04 — Multi-cell minimum-cut returnability (2026-12-14)

Exact minimum number of internal vertex deletions disconnecting protected endpoints on static four-connected point-cell graphs; arbitrary simultaneous deletions, not physical obstacle geometry, hazard probabilities or causal closure. Restricted cuts among later-observed occupied cells are retrospective diagnostics only. Historical real processed LiDAR log replay, not independent validation.

## Mathematical contract

Let G be the prior free-cell graph and b,g distinct protected endpoints. Split each vertex v into v_in and v_out with capacity 1 on the internal edge when v is deletable, and capacity M=|V|+1 otherwise. Represent every undirected adjacency with both directed arcs of capacity M. Use b_out as source and g_in as sink. A finite internal vertex separator corresponds to a network cut of equal capacity; any cut below M can contain only deletable internal edges and induces a vertex separator. By integral max-flow/min-cut, the minimum number of deletions equals the maximum flow whenever a finite internal cut exists. A precheck after deleting every eligible internal vertex detects cases with no finite separator (including adjacent endpoints). Disconnected prior pairs are separately labeled. Residual reachability extracts an explicit cut witness, and BFS verifies its disconnection. For arbitrary deletions in a four-neighbor grid, any nonadjacent reachable pair has cut size <=4 by deleting the neighbors of an endpoint. This is a classical graph-theoretic method, not a novelty claim.

For a closure budget k, a connected pair is robust to every set of at most k allowed internal deletions exactly when its minimum cut exceeds k (or no finite separator exists). This quantifies topological redundancy, not distance, energy or probability. Multiple obstacles may occupy many cells; endpoints, dynamics and footprint are excluded. The restricted retrospective model permits deletion of only the later-observed occupied internal cells. It answers whether a subset of those labels suffices to disconnect the prior graph, not whether an actual physical event occurred or whether the algorithm predicted it.

## Executed experiments

511 synthetic masks, 4608 unordered endpoint pairs, 9216 unrestricted/restricted cut cases, 101844 exhaustive deletion subsets checked against BFS in connected JS. All matched. Reconstructed the three previously used complete pinned processed LiDAR mirror files with the same 25 cm grid, stride 2, 8 m cap and chronological halves. Archive blob metadata and ASCII byte lengths matched; standalone runner checks actual hashes. Matched prior cell counts, label partitions, prior reachability and single-deletion results, plus later graph connectivity for eligible endpoints. Reused the same 90 ordered pairs per site; symmetric cases solved once. No timing claims, no native Node/CI/ROS execution.

| Site | Ordered pairs | Cut size 1 | Cut size 2 | Cut size 3 | Cut size 4 | No finite internal cut |
|---|---:|---:|---:|---:|---:|---:|
| Intel Research Lab | 90 | 0 | 0 | 0 | 90 | 0 |
| MIT CSAIL | 90 | 42 | 30 | 10 | 8 | 0 |
| Örebro | 90 | 0 | 48 | 20 | 22 | 0 |

| Maximum simultaneous internal deletions | Intel Research Lab | MIT CSAIL | Örebro |
|---:|---:|---:|---:|
| 0 | 90/90 | 90/90 | 90/90 |
| 1 | 90/90 | 48/90 | 90/90 |
| 2 | 90/90 | 18/90 | 42/90 |
| 3 | 90/90 | 8/90 | 22/90 |
| 4 | 0/90 | 0/90 | 0/90 |

Retrospective restricted-cut counts (ordered pairs): Intel Research Lab: {}; MIT CSAIL: {}; Örebro: {"3":18}. Retain all witnessed cut cells and statuses. The unknown labels are not treated as verified free; observed-block-only is optimistic. These are dependent graph queries on previously inspected sites, not independent physical trials. Mirror provenance, official original bytes, pose calibration and redistribution terms remain open. No raw input redistributed.

Reproduce with pinned files intel.json, csail.json, orebro.gfs.log:

```bash
node contributions/04_irreversibility_returnability/experiments/eval_multicell_returnability.mjs /path/to/inputs /tmp/c04-multicell.json
```

Source revision: `1037b045baaf0e99fd9d95ed9da712d4a8ddad05`; archive blob: `d8e382170d120aee4e18169c294a9a0d288d038e`. Next gate: spatially constrained obstacle footprints, temporal multi-event closures, C05 hysteresis and measured closed-loop returns in Gazebo.
