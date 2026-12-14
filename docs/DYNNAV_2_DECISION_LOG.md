# DynNav 2.0 decision log

This log records decisions for the development track. It is not evidence that the corresponding implementation or validation has been completed.

## 2026-11-29 — D1: preserve current scientific baseline

**Decision:** Treat `commitment_hazard.py`, `recoverability_belief.py`, `commitment_aware_astar.py`, the cut approximation, frozen protocols, and evidence manifest as the reference path.

**Reason:** The inspected code and existing readiness record already include an independent finite-hazard oracle, history-state planner, known-answer tests, retained counterexamples, and publication claim boundaries. Replacing these with a broader framework would increase risk without establishing a correctness defect.

## 2026-11-29 — D2: distinguish exact A* from weighted search

**Decision:** Interpret the configured Manhattan heuristic multiplier as part of the search guarantee: default (w=1) is admissible for the implemented nonnegative additive edge costs; (0\leq w\leq1) remains a lower bound; (w>1) is weighted A* and has no exact-optimality claim.

**Reason:** Each edge's base cost is positive and the history penalty is nonnegative, so Manhattan distance times base step cost is a lower bound on remaining cost. This is a static code-level inference; tests remain to be run in an executable checkout.

## 2026-11-29 — D3: defer general correlated hazard engine

**Decision:** Do not add a joint-distribution API in this audit change.

**Reason:** The repository's `RESEARCH_DISCOVERY.md` explicitly prioritizes a noisy executed-trigger/observation question and says correlated closures lack a clear algorithmic distinction at present. A correlated model remains a valid future robustness baseline if a frozen dependency family, matched comparison, sufficient state, and exact small-instance oracle are first specified. An implementation without that design would expand scope but not strengthen the current claim.

## 2026-11-29 — D4: document state, not unverified status

**Decision:** Add the requested DynNav 2.0 audit, architecture, roadmap, and decision log on the dedicated branch. Do not alter the manuscript, historical protocol, evidence manifest, or source algorithms in this environment.

**Reason:** No local clone or runnable Python/ROS environment was available. Remote file editing would not permit reliable local validation; documentation can accurately preserve the audit findings and next execution gate.

## Continuation checkpoint

- Development branch: `codex/dynnav-2-audit-2026-11-29`
- Baseline parent: `abf552e6ab1677f638bae1686ce231171945889f`
- Files added by this change: the four `docs/DYNNAV_2_*.md` documents.
- Source changes: none.
- Tests/benchmarks/builds: none executed.
- Next session: use an executable checkout; confirm branch and clean status, run canonical targeted tests for the oracle/planner/model, then fix any reproduced exact-core issue. Reassess whether the provisional noisy-trigger observation study or a narrowly specified correlated baseline is the highest-value extension. Keep raw results and their provenance attached to frozen protocols.


## 2026-11-29 — D5: implement a bounded correlated reference model

**Decision:** Add an explicit finite joint distribution over closure-cell sets, validate normalization and declared marginals against the hazard declarations, and connect the exact oracle to the Python path evaluator and history-aware A* planner.

**Reason:** The requested extension is narrowly testable as a reference calculation. Two joint distributions with identical per-cell marginals can yield different return-connectivity probabilities. This does not establish a novel planning method or justify temporal, partially observed, ROS/C++ or real-world claims. The earlier deferral of a general correlated-hazard research contribution remains in force.

**Validation state:** Python compileall and 21 focused repository test functions passed using a local pytest-compatibility shim; one existing monkeypatch-fixture test was skipped. Native pytest is unavailable. PR workflows failed immediately with empty step lists and no runner names; this is an infrastructure result, not a passing CI check.
