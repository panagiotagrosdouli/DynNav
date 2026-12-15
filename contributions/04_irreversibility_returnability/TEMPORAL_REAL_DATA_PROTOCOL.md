# C04 temporal returnability on authentic LiDAR

Frozen before execution. Use verified LILocBench dynamics_0 and lt_changes_0
bags and published GT with C00's independent 20 s reconstructions. Four
deterministically sampled anchors in the largest current observed-free
component per eligible window; no later outcomes enter anchor selection.
Native C04 Dijkstra is checked against independent BFS for current,
strict later free intersection and optimistic prior-free minus observed
occupied graphs. Compare exactly the prior connected component. Partition
its cells into confirmed graph reachable, unreachable even under optimistic
unknown treatment, and unknown-dependent. These are bounds under the
declared fixed-domain graph and scan-derived labels, not physical safety
bounds: unobserved shortcuts outside the prior domain are not modeled.
Unknown is not declared occupied or free. Missing future windows remain
all unknown. Keep all anchor comparisons, skipped windows and distance
changes; overlapping anchors/windows are correlated. No iid confidence
intervals, causal intervention, actual return attempt or physical trials.
No raw source redistribution. [Workflow](../../.github/workflows/c04-temporal-real-returnability.yml).

## Verified execution

[Run 49478169226](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49478169226), artifact 16849018839, downloaded ZIP SHA-256 `14401225ccd171f76a7110f60517615d00d2425d7669d6cd2b08aa432e902f78`. Dynamics: 32 anchor comparisons, 28 with observed restricted-graph loss; 55,576 prior reachable anchor-cell instances, 14,364 confirmed, 8,629 unreachable even optimistic, 32,583 unknown-dependent. Long-term changes: 88 comparisons, 84 with loss; 118,412 prior instances, 35,843 confirmed, 7,456 unreachable even optimistic, 75,113 unknown-dependent. Repeated cells/anchors are dependent. Not physical return or causal hazard labels.
