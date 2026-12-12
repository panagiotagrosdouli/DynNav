# Oracle-free static optimal grid planner

The research search core accepts the reference optimum C for assertion checks. This separate implementation does not accept a ground-truth cost or goal-distance array. It preprocesses a static four-neighbor unit-cost binary grid and exposes plan(start, goal, options), returning found/unreachable/invalid_endpoint, a path certificate, expansions and neural calls. Landmarks are farthest-first on the largest connected component, with Manhattan fallback for nodes outside that component. No per-query BFS. It is an offline static point-cell planner, not a dynamic or physical safety system.

The primary priority is g+h with consistent Manhattan/landmark lower bounds. For each landmark, if both endpoints are in its component, |d(L,u)-d(L,t)| is consistent; otherwise that term is omitted throughout a component. The maximum remains consistent. Secondary priorities cannot change which primary f value is selected. With nonnegative unit edges and h(goal)=0, closed-state A* returns optimal cost; exhaustive search returns unreachable. Lazy ranking only scores competing entries of an equal (f,h) bucket, preserves eager ordering for finite deterministic scores, and can never change primary order. Alpha 0.25 bounds perturbation below one integer h unit. Inputs are copied; rebuild for map changes.

## Executed tests

- Exhaustive 3x3 masks: 331776 calls, 18192 reachable cases, 4848 disconnected cases, 59904 blocked endpoint cases (before four-mode multiplication), 4608 identity cases. Independent BFS and adjacency validator; eager/lazy path and expansion equality checked.
- Örebro: 576 oracle-free searches, all costs, counts and neural calls match retained reference. Full returned paths retained and validated. 3970560 bytes of landmark distance arrays only, not process RSS or peak memory.

Executed in isolated JS from the committed source functions; the standalone exhaustive Node CLI independently passed; real-map CLI and full CI pending. No timing or physical claims.

```sh
node tests/test_optimal_grid_planner.mjs
node experiments/replay_oracle_free_orebro.mjs /path/to/orebro.gfs.log results/plateau_pairwise_mlp_2026-12-12.json results/orebro_external_pilot_2026-12-12.json
```

## Independent native replay

Node 22.16.0 on Linux x86_64, exact Git blob hashes for both planner and test, output byte-identical to retained report (331,776 calls). See [native evidence](../results/oracle_free_native_replay_2026-12-12.json). This is a materialized two-file replay, not a clean full checkout or independent real-data replay.
