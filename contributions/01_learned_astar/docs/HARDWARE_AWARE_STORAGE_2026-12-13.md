# Hardware-aware storage cost prediction (2026-12-13)

Native component study, not a deployed policy. Uses the exact previously verified makeRescueTable excerpt (length 2260, FNV-1a 3872892510) from main, local Node v22.16.0, Intel Xeon Platinum 8370C. The private repository was not checked out in the native sandbox; the retained script imports the production module when run in the repository. No production default changes.

Twenty fixed generated histogram/lookup conditions, eight query tables each, K=12 or 16, 8 to 3072 nonzero masks, 256 to 8192 lookups/table, configured hot-mask fraction 0 to .75. Three fresh child processes per mode/condition, rotating mode order, 240 total. Four production table modes: adaptive, sparse without cache, sparse with 64-entry cache, existing auto. Seed 731009+173*condition ID. Each worker warms up, runs GC outside the timer, measures table construction + lookups (not input generation, startup, output digest), CPU, retained typed payload and whole-child peak RSS. All four modes and repeats match SHA-256 per condition, 5,873,664 output evaluations; not independent exhaustive bound checks.

Nonnegative least squares by coordinate descent fits six coefficients per alternative on median total time from conditions 0–11 only. Features: constant, scaled histogram entries, lookup count, dense zeta additions, expected cold and hot pair scans. Features for hot/cold workload use the known synthetic generation parameter, not inferred online telemetry. Fit 300 sweeps; no hyperparameter tuning on evaluation results. Select lowest predicted time among adaptive/sparse0/sparse64 in conditions 12–19. Evaluate using independent measurements of these conditions, not timing a separately integrated online policy. The retrospective oracle chooses the lowest measured median among the same three candidates; it is not deployable. Existing auto separately timed, not part of oracle. Sum of medians across conditions is not a single end-to-end run. Model inference overhead excluded; RSS includes runtime and inputs. No CPU pinning, independent hardware repeat, statistical confidence interval or real-map workload evidence.

| Policy | Sum of held-out median times (ms) | Sum typed bytes | Oracle mode matches |
|---|---:|---:|---:|
| adaptive | 225.729 | 6488064 | 3/8 |
| sparse0 | 513.155 | 243840 | 2/8 |
| sparse64 | 413.090 | 276608 | 3/8 |
| auto | 230.897 | 6488064 | n/a (not candidate) |
| learned | 138.959 | 2302080 | 7/8 |
| oracle | 138.316 | 2306176 | 8/8 |

Learned selection 39.82% lower aggregate component time and 64.52% lower typed payload than auto, 38.44% lower time than adaptive. Matches oracle mode 7/8; aggregate time 0.47% above retrospective oracle. No general acceleration or memory bound. Fit is a simple hardware-calibrated nonnegative linear cost model, not a neural network. Independent condition split is small and deliberately synthetic, all measured on one hardware environment; workload locality is known from generator. No deployed online or memory-constrained selector yet. Compact JSON retains all 240 total-time samples, other median metrics, weights and per-condition digests, with original full report hash. No native full A*, LiDAR, physical experiment or green CI claim.

## Reproduction
```sh
node contributions/01_learned_astar/experiments/benchmark_storage_policy_native.mjs 3 > policy.json
```
Timing and fitted coefficients vary with machine and load. CI smoke uses one repeat and digest checks, no timing threshold.
