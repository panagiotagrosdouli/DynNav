# C04 contract and evidence follow-up — 2026-12-11

Base revision: 2b949466d8bbf46c986dae5d2de0343a36a61dfa. Existing C04 raw evidence and historic numerical files are preserved. This follow-up repairs the standalone four-connected planner contracts and performs a post-hoc archive audit separately. It is not a new physical return experiment.

## Mathematical result and limits

For a fixed finite undirected free-cell graph G, base b, score I in [0,1], and threshold tau, admissible graph G_tau is induced by cells with I <= tau. A finite return distance from b is equivalent to membership in its connected component. Because admissible graphs are nested, endpoint feasibility is monotone in tau. For a finite path P the smallest admissible threshold is max_{v in P} I(v); minimizing that maximum over paths gives tau*. A finite optimum is one of the free-cell scores. Binary search over sorted score breakpoints plus shortest-path A* at the first feasible threshold is exact in this model; no uniform grid rounding. With positive uniform step cost, Manhattan times step cost is consistent on four-connected edges. Soft costs step + lambda I + mu(1-R), with nonnegative weights and scores in [0,1], are bounded below by step, preserving consistency. No claim that minimax paths, connectivity or A* are new.

Counterexample to physical interpretation: a static undirected corridor is reversible by reversing its path, even if its geometric fragility is high. A future door closure or insufficient footprint clearance can invalidate that path. Normalized return scores are not probabilities, and zero can represent a farthest reachable cell; retain the raw reachability mask. A relaxation budget is not a safety guarantee. Legacy tau_step remains accepted but no longer determines the threshold. Existing four-connected code now rejects the previously ignored eight-connected request; map's legacy eight-connected option remains a point-cell model permitting diagonals. Score maps must be finite [0,1] and free masks explicitly boolean. Sentinel costs must exceed the conservative simple-path bound. Historical recorded experiments are not silently recomputed.

## Predeclared next experiment (not executed here)

Use LILocBench mapping for construction, static_0 for model/calibration only, and lt_changes_0, dynamics_0, lt_changes_dynamics_0 as separately reported held-out sessions; lt_changes_0 has already been inspected and is therefore a replay, not novel holdout. Pin official bytes and SHA-256, license and timestamps. Use unchanged calibration, shared endpoints and grid geometry; validate transforms and robot footprint, distinguish unknown, occupied and free. Preserve ineligible anchors separately. Compare Manhattan, C01 learned tie-break, C03 spatial risk objective, C04 hard and minimax returnability, and C01–C04 combined ablations on the same eligible tasks. C02 uncertainty must be independently calibrated in meters from disjoint recordings and projected with stated geometry, never relabel spatial score as collision probability. Co-primary metrics: reachability to base, path length, max I, threshold gap, observed blocked-path fraction, eligible-anchor counts, planner latency and failures. Use fixed resolution and threshold sensitivity, paired query results grouped by session, no treating correlated anchors as independent samples. Keep unknown-policy sensitivity and cases where simpler methods win. No universal superiority claim. Full native replay, original-source acquisition, actual supervised physical return outcome, causal intervention, and synchronized C01–C04 integration are open gates. Physical motion requires separately commissioned safety controls.

## Engineering verification

Tests in tests/test_c04_planner_contract.py are added as regression controls. Full checkout cannot resolve github.com in this runtime and GitHub Actions currently has a documented pre-step blocker (#298); no passing Python CI is asserted here. Current main's earlier #287 raw replay is historical evidence only. Keep this branch draft pending exact-head tests and replay.

## Executed follow-up: 2026-12-11

### Native Python software checks

Full git checkout failed DNS; copied five source files and two test files into isolated Python, verified exact Git blob identity against commit 4b81c20a2703d76cb131e84e26ee86021403bcb1, then ran `python -m pytest -q tests`: **21 passed in 0.11 s**, NumPy 2.3.5, pytest 9.0.2. The new tests exercise 400 seeded A*/BFS comparisons (100 maps evaluated at each of four step costs), invalid data and exact threshold acceptance/refusal. These are synthetic software controls, not physical measurements. Full repository tests and exact-head Actions remain unverified. See [native test manifest](../../evidence/c04_native_contract_tests_2026-12-11.json).

### Secondary audit of prior real data

[Eligibility audit](../../evidence/c04_secondary_eligibility_audit_2026-12-11.json) rechecked archived counts, loss fractions and partitions. LILocBench: 6,437 prior-free cells partition into 3,629 later-free, 245 later-occupied, 2,563 unknown/ambiguous. All five bases were admissible for observed-block-only graphs (mean component loss 54.97%); only four were admissible for common-free-only graphs (mean loss 58.57% among four). Three bases share identical component counts; do not treat as independent. MIT's strict anchors were all ineligible (0/10 per threshold), not observed failed returns. Intel had 1, 4, 4 eligible anchors at thresholds .25, .35, .45. This is post-hoc archived-count arithmetic, not a new raw LILocBench replay.

### Actual two-site LiDAR replay and paired route study

Retrieved the pinned preprocessed mirror data through GitHub: 910 Intel scans and 406 MIT scans, verified Git blob identities from source metadata. Rebuilt both chronological halves with the original 25 cm ray model and reproduced all 60 archived anchor rows at three thresholds exactly, including status and reachability counts. Ran a new independent JS grid implementation, not native C04 Python; later observations were not used for planning. At .35, all ordered distinct earlier pose anchor pairs (90/site) were evaluated; all were connected in the prior graph. The score uses prior return distance, degree and occupancy proxy; exact minimax feasibility by breakpoint BFS. The chosen shortest/minimax paths are deterministic (fixed neighbor order); no claim of statistical independence or method novelty. [Raw-replay and trial-level evidence](../../evidence/c04_two_site_route_minimax_2026-12-11.json).

| Site | Shortest steps | Minimax steps | Shortest mean peak | Minimax mean peak | Paths touching later-occupied cells (shortest/minimax) | Common-free eligible endpoints |
|---|---:|---:|---:|---:|---:|---:|
| Intel | 47.644 | 54.311 | .217583 | .132461 | 38/38 | 12/90 |
| MIT | 203.311 | 205.889 | .421895 | .331824 | 35/40 | 0/90 |

Peak score fell strictly for 87/90 pairs on each site, but later-observed occupied-path count did not improve on Intel and worsened on MIT. **Retain this negative result:** lower geometric fragility is not sufficient to predict later obstruction. The observed-block-only graphs retained connectivity for all 180 queries, while many selected earlier routes intersected later occupied cells; alternative paths can exist. Unknown fractions are large; absence of observed blockage does not establish safety. Mirror supplied poses/scan model and original source terms remain independently unverified. This is not new independent held-out evidence, not calibrated failure probabilities and not physical return.

Replay from pinned mirror files (not redistributed):

```bash
node contributions/04_irreversibility_returnability/experiments/eval_two_site_route_minimax.mjs /path/to/inputs evidence/c04_two_site_returnability_2026-12-10.json /tmp/c04_replay.json
```

The CLI checks Git blob SHA-1 locally and exact archived anchor rows before reporting. JS calculation executed through the connector runtime; standalone Node CLI remains unexecuted here. The exact-head PR, independent official raw LILocBench replay, synchronized C01–C04 integration (including real C02 uncertainty on the same recordings), Gazebo and supervised physical trials remain gates. No synthetic source observations substituted and no CI bypass.
