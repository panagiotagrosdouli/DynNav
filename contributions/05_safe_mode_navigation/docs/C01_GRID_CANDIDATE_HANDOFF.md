# C01 grid candidate source for the C02–C05 diagnostic chain

## Scope

The optional grid source calls the existing C01 ERGO search on nested static four-connected grids. The prepared input supplies a boolean known-free mask, normalized risk grid, map resolution, current and goal row/column coordinates and the existing mission snapshot fields. Unknown cells must be false. The source does not acquire a map or sensor observations itself. In ROS mode the candidate list in the incoming snapshot must be empty. Prepared-candidate mode remains the default.

For risk caps (1, 0.5, 0.25), the allowed mask is the intersection of observed free cells, the cap, and a conservative geometric clearance floor. The grid path is shortest in its particular mask, not necessarily globally optimal for the C03 risk objective. Duplicate paths are discarded. The source converts C01 (x,y) coordinates to the row/column convention used by C04; risk samples include both endpoints. Path length is number of edges times resolution. The generated metrics feed the existing C02/C03 gate, and the unchanged mission producer computes C04 returnability and publishes RiskReturnPair to the C05 diagnostic supervisor. No path is sent to Nav2 for execution.

For clearance, let k be the integer Chebyshev distance from a cell center to the nearest blocked or outside-cell center. A closed obstacle square is at most half a cell in L-infinity distance from its center, and any point on a four-neighbor center segment is at most half a cell from its nearest endpoint. The lower bound (max(0,k-1) times resolution) at both endpoints therefore bounds the Euclidean clearance of the segment to modeled closed blocked squares. It is conservative, not a physical or dynamic safety certificate. It assumes axis-aligned grid geometry, correct free mask and resolution. The ROS adapter sets the floor to footprint plus supplied C02 radius. It uses no trained predictor: C01's optional bounded tie-break callback is separately tested with a deterministic non-learned function. No neural speedup or learned deployment is claimed.

## Executed local evidence

Python 3.13.5, NumPy 2.3.5, pytest 9.0.2: 10 tests passed in 0.20 s in an isolated directory containing exact copies of the following Git blobs:
- ergo_optimal.py: 78d543ce20103e3ef0c0d9f069b2549082b9417a
- c02_route_gate.py: fe7d50ea64145a6cb0dcf8ce03d97ff036923f66
- risk_tradeoff_analyzer.py: 369fc9c7cbaac2cf6c19e2bc13bbdf7580097974
- grid_candidate_source.py: 4a02c5a1a5c62267b59dbdfc332cb3330fe8df16
- test_grid_candidate_source.py: 8dfe210da3a1fa62ce4d68dcf02d229226f5ddc3
- test_grid_route_handoff.py: 4a27c7aed9007fbcc9cb8cbbea3f8fc59587dad3

One test enumerated all 512 binary 3x3 maps with fixed opposite-corner endpoints and compared reachability and path length against independent BFS. Other tests cover risk detours, clearance, blocked corridor, invalid input, predictor callback budget, and actual C02-packet/C03-gate handoff.

In a generated 7x9 all-free grid at 0.25 m resolution, with one risk score 0.9 at (3,4), start (3,2), goal (3,6):
| Candidate | Length (m) | Maximum score | Conservative clearance (m) | Expansions |
|---|---:|---:|---:|---:|
| Unrestricted | 1.0 | 0.9 | 0.5 | 5 |
| Cap 0.5 | 1.5 | 0.0 | 0.5 | 7 |

The actual C03 gate selected the first candidate with weight 0 and the second with weight 1; an unissued C02 packet yielded HOLD. These are deterministic software examples using generated scores, not measured collision rates or authentic sensor evidence. No new C04/C05 runtime or complete mission integration test was executed locally.

## Prospective native validation

The GridMissionSnapshot message and candidate_source:=grid mode provide a new typed ROS path from prepared grids to the existing C05 diagnostic consumer. The existing Jazzy workflow now attempts a separate grid-source roundtrip on synthetic data, including closure and unavailable uncertainty. Native ROS2, colcon and Gazebo are not available in the local test environment. The workflow and adapter are unexecuted locally. Defaults (risk caps, grid limit and footprint-plus-radius clearance floor) are engineering choices, not calibrated safety thresholds.

Next: validate exact-head middleware, then construct the upstream snapshot from real aligned OccupancyGrid, pose, risk and calibrated uncertainty observations; validate trained C01 inference separately and retain independent simulator truth before making any motion claim.
