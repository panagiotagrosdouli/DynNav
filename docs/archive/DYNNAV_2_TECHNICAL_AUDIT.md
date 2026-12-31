# DynNav 2.0 technical audit

**Audit date:** 2026-11-29  
**Repository:** `panagiotagrosdouli/DynNav` (private)  
**Baseline:** `main`, commit `abf552e6ab1677f638bae1686ce231171945889f`, dated 2026-11-20  
**Inspection mode:** authenticated GitHub repository API. The current scratch workspace contained only the user's directive attachment, not a Git checkout. No source code was run and no tests were executed in this audit.

## Verified repository state

The repository metadata reports default branch `main`, private visibility, and push permission for the active connection. The tree includes the canonical Python package, a large Python test suite, ROS 2 packages, application surfaces, manuscript, retained artifacts, and CI workflows. The inspected recent commit is a merge restoring Python lint after a recorded-Dingo adapter change. This is an observed main-branch snapshot; it does not establish a clean working tree or current CI status.

## Canonical implementation and evidence

| Path | Observed implementation/evidence | Audit interpretation |
|---|---|---|
| `dynnav/commitment_hazard.py` | Directed transition declarations; validates traversable triggers, free closure cells and probabilities; rejects duplicate directed triggers and inconsistent probabilities for one closure cell; derives active closure map from a hypothetical path. | History/event semantics already exist. The helper evaluates a path and does not itself establish execution evidence. |
| `dynnav/recoverability_belief.py` | `TopologyHazardBelief` is an independent Bernoulli map by closure cell; exact enumeration rebuilds obstacle maps and checks connectivity to any valid safe cell; the current cell is omitted from realization; guard defaults to 16 hazard cells. | A tractable exact reference exists, with exponential dependence on unique future closure cells. It does not model correlation, delay, realization/observation updates, or motion feasibility. |
| `dynnav/planners/commitment_aware_astar.py` | Search state is `(GridCell, frozenset[int])`; accepts initial active closure indices for online replanning; adds nonnegative recoverability penalty to each edge in history-aware mode; uses Manhattan heuristic with configurable multiplier. | Finite augmented search exists. Multiplier `<=1` is compatible with the admissible lower bound described in the architecture note; multiplier `>1` is weighted and cannot be called exact. This is a code-reading inference, not an executed proof/test. |
| `tests/test_recoverability_belief.py` | Includes no-hazard connectivity, analytic single closure, parallel-route closure probability, degradation, probability sensitivity, blocked-cell rejection, current-cell conditioning, and enumeration guard checks. | Several independent known-answer regressions already exist; test file was inspected but not run. |
| `tests/test_commitment_aware_astar.py`, `tests/test_commitment_hazard.py` | Present in the repository tree; intended planner and model regression coverage. | Tree presence does not establish test outcomes. |
| `dynnav/recoverability_cut.py`, `tests/test_joint_cut_counterexample.py` | Present in the canonical path and tests; repository README and publication material describe a retained joint-cut failure case. | Approximation boundary is acknowledged. No independent test execution occurred. |
| `ros2_ws/src/dynnav_nav2_cpp/`, `ros2_ws/src/dynnav_nav2_benchmark/` | Identified as C++ Nav2 planner and benchmark integration in repository guide. | Source/build status was not independently inspected here; local ROS build unavailable because no checkout/runtime was provided. |
| `paper/dynnav_r/evidence_manifest.json` | Contains workflow/artifact identifiers, digests, frozen seeds/scenarios and retained measured comparisons. | Existing numeric evidence is traceable in the manifest; this audit did not download and revalidate artifacts or recalculate statistics. |
| `PUBLICATION_READINESS.md` | Marks core claim, mathematical and implementation validity ready; novelty, experiments, ROS validation, literature and manuscript quality partial; final release gate no-go until clean tagged full-main audit and manuscript/provenance checks. | Status is the repository's documented assessment, not a new external review. |

## Mathematical and engineering assumptions

Verified from the inspected core files and publication documentation:

- Future closure events are independent Bernoulli variables indexed by closure cell in the reference belief.
- The robot's current cell is conditioned usable at the query instant.
- A valid safe target is any in-bounds, passable member of the safe-cell set.
- Distinct triggers mapped to one closure cell are treated as the same event; probability conflict is rejected by `CommitmentHazardModel`.
- Exact enumeration is exponential and intentionally bounded by `max_hazard_cells`.
- The model queries graph/grid connectivity, not continuous collision, localization, controller execution, or calibrated real-world event probability.
- Active trigger identities are a sufficient statistic only for this fixed independent closure model and its fixed probabilities. Correlation, temporal transitions, changing probabilities, and partial observations require expanded sufficient state.
- Planned paths, executed transitions, realized closures, and observed closures are distinct concepts and should remain so across any extension.

## Findings and priority

1. **No source-level regression was independently verified in this run.** A local checkout is absent; proceed with tests before editing algorithms.
2. **Correlated-event support is a research-design gap, not an automatic implementation task.** `RESEARCH_DISCOVERY.md` selects noisy trigger execution/observation as a provisional question and explicitly defers a broad correlated model pending a distinct algorithmic comparison. `PUBLICATION_PLAN.md` lists a correlated stress test as future work.
3. **A* exactness must be stated per configuration.** Default heuristic multiplier is 1; a multiplier above 1 changes the guarantee to weighted search. Objective optimality is relative to the additive step-plus-return-fragility cost, not geometric path length.
4. **Independent-oracle scaling is the clearest implementation boundary.** Exhaustive enumerations grow as `2^n`; preserve this oracle for small references if an estimator is introduced.
5. **Publication readiness is gated.** The repository states no-go from moving main pending clean tagged full-main validation, paper build, bibliography audit, and number-to-manifest reconciliation.
6. **Repository intelligence is incomplete for this session.** The tree and canonical files were inspected through the connector, but not all modules, full CI history, artifact payloads, C++ sources, or open issues. Findings above are scoped to the cited paths.

## Validation record

- Repository metadata, default branch, latest commit, recursive tree, core modules, selected tests, manuscript evidence manifest, and selected research/readiness documents were read through the authenticated GitHub connector.
- Local Git status, executable environment, Python tests, C++/ROS builds, benchmarks, and manuscript compilation: **not available / not executed**.
- No empirical results or passing tests are claimed by this audit.


## Follow-up implementation update — 2026-11-29

A standalone explicit finite-joint reference oracle was added at dynnav/recoverability_joint.py, with known-answer and validation tests in tests/test_recoverability_joint.py. The extension preserves dependence by summing complete closure-set outcomes; it conditions on the occupied cell being open and renormalizes the remaining joint mass. This changes no independent-model behavior and is integrated into the Python history evaluator and history-aware A*. Focused validation now executes 21 repository test functions (7 correlated-oracle tests, 8 trigger-model tests, and 6 planner tests) using a small local pytest-compatibility shim; one existing monkeypatch-fixture test was skipped. Python compileall passes. Native pytest is not installed. PR workflows terminated without runner names or steps, and downloadable logs were unavailable. The update is implementation evidence only; no experiment or efficacy claim is made.
