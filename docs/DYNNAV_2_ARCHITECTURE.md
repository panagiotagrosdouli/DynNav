# DynNav 2.0 development architecture

**Status:** development design, not a validated release.  
**Baseline:** `main` at `abf552e6ab1677f638bae1686ce231171945889f` (2026-11-20).

## Scientific boundary

The publication path remains the finite action-triggered topology-hazard model. Its canonical quantity is safe-set connectivity after the activated closure events are considered. This is a grid-topology recoverability model; it does not imply collision avoidance, continuous dynamics, calibrated field probabilities, or a safety guarantee. State augmentation by relevant history is standard finite-MDP modeling, not a novelty claim.

## Canonical components

| Responsibility | Existing module | Contract |
|---|---|---|
| Directed trigger and closure declarations | `dynnav/commitment_hazard.py` | Executed directed transitions activate event identities; planned paths are analysis inputs, not persistent runtime history. |
| Independent closure reference oracle | `dynnav/recoverability_belief.py` | Enumerates finite independent Bernoulli closure-cell realizations and evaluates connectivity to any valid safe cell. Current evaluation cell is conditioned usable. |
| History-aware route search | `dynnav/planners/commitment_aware_astar.py` | Searches `(cell, active closure indices)`; online callers carry active indices into replanning. |
| Approximate recoverability | `dynnav/recoverability_cut.py`, `dynnav/planners/commitment_cut_astar.py` | Scalable critical-cut approximation with an explicitly retained joint-cut failure boundary. |
| Execution integration | `ros2_ws/src/dynnav_nav2_cpp/` and `ros2_ws/src/dynnav_nav2_benchmark/` | C++/Nav2 integration and executed-transition history; empirical efficacy claims remain protocol-gated. |
| Scientific evidence | `dynnav/experiments/`, `tests/`, `paper/dynnav_r/evidence_manifest.json` | Reproducible mechanism studies, regression contracts, and provenance for manuscript results. |

## Data flow and invariants

1. A planner receives a geometric map, start/goal, safe region, hazard model, and any already activated event indices.
2. A hypothetical route may be evaluated by deriving the events its directed edges would activate. It must not mutate runtime execution history.
3. Search transitions extend an immutable active-event set. The state-only geometry is insufficient when two histories induce different active closure fields.
4. The oracle maps active events to closure probabilities and evaluates return connectivity. The current location is excluded from future closure realization at the decision instant.
5. Runtime activation comes only from valid observed executed transitions. Ground-truth event realization and planner-observed events remain separate.
6. Evaluation records the declared model, configuration, seeds, source SHA, and raw outcomes before promoting a claim.

The present exact oracle assumes independent Bernoulli events indexed by unique closure cells. Repeated triggers mapped to a closure cell activate that same event; inconsistent probabilities for a shared cell are rejected by the trigger model. Correlated, temporal, and partially observed extensions require an explicit joint or belief state and a separate reference oracle. They must not be represented as the existing independent-cell model.

## Search optimality boundary

The augmented graph is finite when the hazard set is finite. Each edge has positive base cost and a non-negative history penalty. Manhattan distance multiplied by the base step cost is an admissible lower bound when its heuristic multiplier is at most one. Thus the default multiplier of one supports the A* optimal-cost interpretation for the implemented additive objective; multiplier zero gives Dijkstra-style ordering. A multiplier above one is weighted A* and does not support an exact optimality claim. The returned search cost is the implemented additive objective, not shortest geometric length. Empirical correctness still requires execution of the relevant regression suite.

## Extension rule

Preserve the independent oracle as a reference. A new model must define event identity, activation, shared-event semantics, normalization, marginal checks, conditioning on the current cell, a state-sufficiency argument, and exact known-answer cases before planner integration. A bounded explicit-joint reference and Python planner integration were added after this audit. This is an engineering extension and matched-marginal demonstration, not a novelty claim. A broader correlated model, ROS/C++ parity, temporal dynamics, and partial observability still require a discriminating protocol and separate sufficient-state design.
