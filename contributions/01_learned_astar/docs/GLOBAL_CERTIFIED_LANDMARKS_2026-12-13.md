# Global certified landmark optimization (2026-12-13)

Status: synthetic regression executed against the pinned main planner in an isolated JS runtime; real LiDAR replay and native CI pending.

## Objective and certificate

For a fixed static undirected unit-cost grid, candidate landmarks L (at most 16), cardinality k, and reachable calibration queries Q, minimize J(S) = sum_q E(S,q), with ties resolved by the smallest numerical subset mask. The guarantee covers all binomial(|L|, k) subsets of **these fixed candidate landmarks**, not every free cell, test generalization, or elapsed time.

A branch fixes included and excluded landmarks. Let U contain all landmarks still allowed by the branch, including those already selected. For any feasible descendant S subset U, the exact ALT heuristic satisfies h_S(v,t) <= h_U(v,t). For a consistent heuristic, A* must expand every reachable vertex v with d(s,v)+h_S(v,t)<d(s,t), regardless of plateau tie-breaking. This follows by considering a shortest path to v: consistency ensures every predecessor on that path has f <= f(v) < d(s,t), so the goal cannot be removed first. With the no-reopen consistent A* implementation, shortest g values are final upon expansion.

Consequently B(U,q) = max(d(s,t)+1, |{v: d(s,v)+h_U(v,t)<d(s,t)}|) is a lower bound for each descendant's expansion count. The first term counts the final path, including goal; max (not sum) avoids double counting. Sum B across calibration queries to bound J. Strict inequality is essential: plateau nodes are not all mandatory.

Compute these counts without scanning the grid for each branch. For vertices satisfying d(s,v)+Manhattan(v,t)<C, form rescue mask R(v) of landmarks with valid exact distances and d(s,v)+|d(l,v)-d(l,t)|>=C. A vertex is strictly below C under U exactly when R(v) & U == 0. Histogram rescue masks then use a subset zeta transform; count is the transformed histogram at complement(U). Time per query O(N K + K 2^K) worst case, memory O(Q 2^K) retained uint32 entries plus temporary BFS distances. BFS computes exact source distances during offline calibration, not during deployment; this is a new preprocessing cost, not oracle-free selection.

The search covers the entire fixed-cardinality space by a disjoint include/exclude partition. Branch pruning requires LB > incumbent J. At leaves a capped A* proves a strict objective lower bound on interruption, with integer tie handling. An external expansion budget never silently discards a candidate: unfinished leaves and frontier subtrees remain unresolved. The minimum frontier bound and incumbent objective bound the optimum. Only zero unresolved candidates yields certified=true. A zero objective gap with unresolved candidates does not prove the deterministic tie winner.

## Synthetic evidence

{
  "status": "executed_isolated_js_synthetic",
  "seed": 81231,
  "grids": 40,
  "boundChecks": 30720,
  "exactChecks": 80,
  "budgetChecks": 400,
  "fullWork": 57758,
  "certifiedWork": 4320,
  "fullCalls": 7560,
  "certifiedCalls": 566,
  "branchPruned": 26,
  "leafPruned": 2446,
  "dimensions": [
    {
      "k": 4,
      "totalCandidates": 1820
    },
    {
      "k": 8,
      "totalCandidates": 12870
    }
  ]
}

The checks include all 256 masks per generated grid and three reachable queries, exhaustive calibration winners for k=3/4, two traversal orders, and five budget levels per order. The 16-landmark checks validate combinatorial accounting at zero budget, not a full 16-landmark real-map run. Counts are deterministic fixtures, not independent physical trials or a statistical population claim.

## Reproduction

From repository root:

```sh
node contributions/01_learned_astar/tests/test_global_certified_landmarks.mjs
node contributions/01_learned_astar/experiments/eval_global_certified_landmarks.mjs mit.log orebro.log ngco.json 1000000
# replace budget with infinity to attempt a full certificate
```

Replay accepts exactly the same Git blob identities as the #350 experiment. The two raw sensor blobs returned 404 when requested through the connector in this development session; the previous NGCO JSON blob was accessible. No real replay result is claimed. The CLI compares index and classical gap ordering under an equal A* expansion budget; preprocessing, ranking, timing and memory overhead are not included in that budget. Learned ordering is an extension point, not implemented or trained here. A full-pool proof on both LiDAR sites, native wall time and peak RSS remain publication gates.
