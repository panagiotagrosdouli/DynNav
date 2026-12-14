# C17 — authentic Matterport3D geometry, cross-building baseline

Source: [Matterport3D Simulator navigation connectivity files](https://github.com/peteanderson80/Matterport3DSimulator/tree/589d091b111333f9e9f9d6cfd021b2eb68435925/connectivity). From 90 scan graphs, selected every seventh lexicographically sorted filename (13 buildings). Six training buildings, seven test buildings. The graph labels are provided unobstructed connectivity, not new robot execution or semantic labels. The distance-only model is a baseline that does not observe walls. Source Git blob identities retained; raw data not redistributed; access terms pending independent review.

Actual execution in isolated JavaScript: selected radius 2.5 m; held-out macro F1 fixed 2 m 0.51967, calibrated 0.60430. All per-building confusion and reachability counts archived. No claim that a distance-only graph is safe or that original C17 semantic mapper was executed. Standalone Node and CI not independently run.

Replay after obtaining permitted source files at the pinned revision: `node contributions/17_topological_semantic_maps/experiments/eval_matterport_connectivity.mjs contributions/17_topological_semantic_maps/results/matterport_connectivity.json /path/to/Matterport3DSimulator`.
