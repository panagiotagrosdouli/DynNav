# C04 — Örebro external-site replacement-distance study (2026-12-14)

New C04 external-site exploratory replay of the pinned Orebro GFS corrected/processed laser log; chronological scan split, static point-cell graph and protected endpoints. Single internal cell removal is a hypothetical stress test, not a measured physical closure. Later labels are sensor-derived, not independent truth.

## Source and protocol

The [University of Bonn dataset catalogue](https://www.ipb.uni-bonn.de/datasets/) credits Henrik Andreasson, Per Larsson, Tom Duckett for the original Örebro raw logs. This experiment acquires the complete 291,105-byte GFS file available in the pinned [public mirror](https://github.com/Swepz/occupancy-grid-lidar/blob/aa660985d01f4ec3ebb9405a328950db4f3ad533/data/input/orebro.gfs.log), Git blob `377161a5cec7cdb59786646d859eb4b49c02c2fa`. The official original bytes, exact processing provenance and raw-data redistribution terms have not been independently reconciled; do not redistribute the input or mistake the mirror software license for a data license. The connector returned matching blob metadata and ASCII byte length. The standalone script independently verifies the Git blob and reports SHA-256. No native Node execution here.

Parse all 237 FLASER records (181 ranges each), use the first three pose fields, assumed laser-frame pose and 180-degree field of view, in file order with nondecreasing timestamps. Same exploratory settings as prior Intel/MIT studies: 25 cm grid, stride 2, 8 m cap, at least 3 distinct scan observations, Beta(1,1)-smoothed occupancy proxy <=.35 for free and >=.65 for occupied. First 118 scans construct the prior map; later 119 label prior-free cells; unknown remains separate. Choose up to 10 evenly spaced unique prior-admissible recorded pose cells; retain all ordered distinct queries, even if unreachable. No selection using later labels. This is a new dataset for this C04 experiment, not a preregistered independent test of all prior claims.

## Exact replacement-distance theorem

Let P be any shortest path from protected base b to protected target g in the undirected unit-cost graph. For a removed internal vertex outside P, P remains feasible and deletion cannot shorten the shortest distance, so the distance is unchanged. For internal vertices on P, recompute BFS after removing each; an unreachable result is infinite. Thus the maximum of the nominal distance and these replacement distances is exactly the worst-case return distance over all single internal vertex deletions. The all-vertex baseline enumerates all possible removed cells; the optimized method only enumerates internal vertices of P. Worst-case complexity O(|P| (V+E)); no claim of state-of-the-art replacement-path novelty. Endpoints are never removed. Distance budgets in steps correspond to distance in metres after multiplication by resolution, not energy or time. Multiple correlated closures and footprint inflation are not covered.

Exhaustive synthetic oracle controls: 511 masks, 9216 ordered pairs and 25856 all-vertex deletion checks, executed in connected JS; all matched including disconnected cases. The new source replay also executed there.

## Executed results

- 237 scans, split 118/119; beams 10738/10829.
- 6102 prior free cells; later partition {"free":1390,"occupied":11,"unknown":4701}.
- 90/90 nominal reachable queries; 90 with finite worst-case single-closure distance, 0 disconnectable.
- Observed-block-only graph: 72/90 connected (90 endpoint eligible); common-free-only: 12/90 connected (20 endpoint eligible).
- 18 nominal paths touch a later-observed occupied cell.

| Return budget relative to nominal | Nominal | Worst single internal deletion | Later observed-block-only | Later common-free-only |
|---:|---:|---:|---:|---:|
| 1 | 90 | 18 | 72 | 12 |
| 1.25 | 90 | 66 | 72 | 12 |
| 1.5 | 90 | 68 | 72 | 12 |
| 2 | 90 | 72 | 72 | 12 |

These are deterministic graph decisions on correlated endpoint pairs, not independent Bernoulli trials. The worst-case single-closure and later graphs represent different conditions; do not interpret their difference as predictive accuracy. A later unknown cell is not verified free. No physical return, Gazebo execution, collision probability, or training claimed. The next gates are independently acquired official data, repeated sessions and calibrated pose/footprint, then controlled Nav2 closures and measured return outcome.

Reproduce from repository root:

```bash
node contributions/04_irreversibility_returnability/experiments/eval_orebro_replacement_distance.mjs /path/to/orebro.gfs.log /tmp/c04-orebro.json
```

Source revision: `7bcf499c3ad6ad351c5a3aab511b93ae487ee025`.
