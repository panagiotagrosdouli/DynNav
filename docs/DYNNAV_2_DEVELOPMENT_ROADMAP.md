# DynNav 2.0 development roadmap

**Status:** development sequence; no phase below is implied complete beyond the evidence explicitly recorded in the technical audit.

## Phase A — audit and baseline stabilization

- Keep the canonical independent model, exact oracle, history-aware planner, critical-cut approximation, ROS/Nav2 paths, protocol files, and evidence manifest as the reference system.
- Pin a clean development branch and record the source SHA.
- Run baseline commands only in a checkout that contains the repository; record exact command, environment, result, and failed/unavailable gates.
- Resolve publication readiness from the release commit, not from documentation status alone.

## Phase B — exact scientific core

- Independently verify known-answer cases for empty hazards, p=0 and p=1, disconnected safe regions, duplicate closure locations, current-cell conditioning, and enumeration limits.
- Audit the planner's returned additive cost and heuristic-weight interpretation; preserve tests for stale heap entries and online initial history.
- Add changes only when they address a reproducible correctness gap.

## Phase C — model extensions (gated)

- Do not begin a general correlated-hazard engine until a concrete dependency model, planner-observable state, competing baseline, and discriminating experiment are predeclared.
- If approved by evidence from that design, start with a finite normalized joint distribution and exhaustive small-instance oracle; verify marginals and exact expected connectivity by enumeration.
- Treat delayed realization, reopening, observation, and sensor error as separate temporal/belief-state models. Do not overload the active-trigger set.

## Phase D — scalable estimation and planning

- Preserve exact enumeration as a small-instance reference.
- Compare approximations against the exact oracle on shared cases, including joint-cut adversaries.
- Report uncertainty/error, computation charged to route decisions, and failure boundaries.
- Keep weighted and approximate search labels distinct from exact A* claims.

## Phase E — execution and reproducibility

- Maintain parity checks between Python and C++ event semantics.
- Retain executed-transition validation, trigger gaps, event realization, costmap observation, and invalid-trial reasons.
- Keep CI checks split into fast reference tests and optional ROS/Gazebo, data, and manuscript workflows.
- Do not promote integration evidence into efficacy or hardware claims.

## Phase F — research interface and release gate

- Expose only interfaces with validation, tests, reproducible commands, and explicit limitations.
- Reconcile all publication numbers against raw artifacts and `paper/dynnav_r/evidence_manifest.json`.
- Require clean tagged CI, manuscript compilation, bibliography review, and claim-evidence review before submission readiness.

## Immediate continuation

The current environment provided authenticated repository APIs but no local checkout or Python/ROS runtime. Therefore this audit branch contains research-state documentation only; no source change or test result is claimed. The next implementation session should begin in an executable checkout, run the baseline Python reference suite, and investigate any independently reproducible exact-core defect before considering a new probabilistic model.
