# Smallest Publishable Core

> **Current contribution (2026-12-31).** The condition under which a planner must carry activated hazards in its state, a certificate that tests it with one evaluation, and evidence that the condition is rare in simulation: [paper](paper/hazard_interaction/README.md). The text below describes the earlier manuscript. Its baselines did not know which step triggers which hazard, so its comparison does not show that history is needed.

## One-sentence contribution

DynNav is a controlled study of **history-conditioned safe-return planning under action-triggered topology hazards**: robot actions can activate future closure hazards, so two trajectories that end at the same geometric state can have different future return-connectivity.

## Publication-facing claim

The supported contribution is an explicit model and controlled empirical characterization, not a claim that state augmentation or history-aware planning is new. It is the narrower combination of:

1. action-triggered stochastic degradation of environmental return-connectivity;
2. a same-state/different-history information gap for state-only marginal models;
3. exact augmented-state planning over `(grid cell, activated hazard history)`;
4. a critical-cut approximation with both a scaling regime and an explicit joint-cut failure boundary;
5. retained paired evaluations across controlled, held-out probability/horizon and frozen geometric scenarios;
6. ROS 2 Jazzy / Nav2 integration with persistent history updated from executed transitions.

The augmented state `(x, H)` is the standard Markovization of this finite history-dependent model. Any fully specified MDP/POMDP that retains the active hazard state can represent the same process. The state-only marginal planner is a deliberately restricted ablation that drops this variable; it is not a general MDP/POMDP baseline, and its failure does not establish superiority over all history-aware planners.

## Primary baselines

| Baseline | Scientific purpose |
|---|---|
| shortest / NavFn reference | geometric shortest-path control |
| state-only marginal return-risk planner | tests whether geometry plus marginal future risk is sufficient |
| hard safe-return threshold planner | strong feasibility-style safe-return baseline |
| exact history-aware planner | reference history-conditioned method |
| critical-cut history planner | scalable approximation with known limits |

The older J0–J3 risk/recoverability ablation remains useful historical and engineering context, but it is no longer the central publication claim.

## Operational quantities

- `mission_success`: goal reached under the frozen mission contract.
- `recovery_feasible`: safe region remains reachable under the experiment's recovery semantics.
- `irreversible_failure`: mission failure together with `recovery_feasible=false`; tables should prefer the precise wording **post-invalidation recovery-infeasible failure**.
- `activated_hazards`: closure hazards whose directed trigger transitions were actually executed.
- `exact_return_probability`: model-based safe-return probability under the declared closure model.
- `planning_latency`: full planner computation for the compared method, including recoverability/history work.
- `path_length`: geometric or executed path length as specified by the experiment protocol.

## Evidence boundary

Current retained evidence supports:

- the same-state/different-history representation mechanism;
- route-switch behavior in controlled constructions;
- paired stochastic execution effects in the repeated-module family;
- held-out probability/horizon replication;
- replication across three frozen hand-authored geometric topologies;
- exact-vs-cut scaling in a series-critical family;
- a joint-cut counterexample where the cut approximation is optimistic;
- C++ Nav2 integration of persistent history semantics;
- retained action-triggered Gazebo mechanism probes establishing end-to-end integration and measurement validity, without a stable comparative efficacy effect.

Current evidence does **not** support:

- universal superiority of the soft history objective over hard safe-return constraints;
- universal exactness of the critical-cut approximation;
- calibrated real-world closure probabilities;
- comparative Gazebo efficacy of the history-conditioned planner;
- physical-robot efficacy or safety certification.

## Publication gate

The IEEE manuscript, retained synthetic/geometric evidence, and strict action-triggered Gazebo integration probes are already integrated into the evidence boundary. The Gazebo probes validate execution and measurement contracts but do not establish a stable DynNavHistory-vs-DynNavShortest efficacy effect. The remaining publication gate is a clean tagged full validation run plus final bibliography/provenance checks. Any future comparative Gazebo efficacy claim requires a broader predeclared study with retained valid trials and an analysis plan fixed before outcomes are inspected.

See `paper/dynnav_r/evidence_manifest.json` and `CLAIM_EVIDENCE_MATRIX.md` for authoritative claim/evidence mapping.
