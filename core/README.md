# Historical Core Research Prototypes

## Scope

This folder is retained for research history; the canonical package is [dynnav](../dynnav/). Do not interpret these prototypes as certified robot safety or evidence of physical efficacy.

## Algorithmic scope and limitations

The maintained prototypes cover risk-weighted search (exact max-risk objective by threshold enumeration, potentially expensive on large maps), EKF angular innovations and covariance, the linear security-adaptive fusion prototype historically named UKF, offline lambda-sweep replay, endpoint validation, bounded planner scales, small synthetic worlds and conservative shortcut smoothing. The offline sweep is a replay of a fixed CSV, not independent episodes or live planning. The default shortcut smoother preserves the path unless a collision-check callback or explicit free-space assumption is supplied.

Run targeted regression tests from the checkout root:

```bash
python -m pytest tests/test_legacy_core_integrity.py -q
```

## Numerical and algorithmic integrity

PRs #652–#665 added targeted input, numerical and algorithmic guards across the historical prototypes:

- State estimation: noise validation, zero-time prediction, covariance PSD handling, wrapped innovations and nominal-noise security monitoring.
- Risk and replay: bounded inputs, explicit grid conventions and protection against overwriting replay sources.
- Planning: conservative grid collision checks, continuous rectangle intersection, bounded sampling, endpoint validation and multiobjective input checks.
- Learning: greedy Q-learning evaluation, validated continual-learning observations and atomic neural checkpoint replacement.
- NBV and language: probability and viewpoint validation, hazard-rule precedence and package imports for the supervisor.
- Synthetic worlds: preserve nonfinite blocked cells; expose planner safe-mode diagnostics.

The NBV entropy reduction is a heuristic, not calibrated Bayesian mutual information. Fixed-map greedy RL repetitions are not independent generalization trials. Sampling failure does not prove geometric disconnection. The language and emotion policies are heuristic, not validated human-state estimators. Online fine-tuning does not establish heuristic admissibility or improved held-out performance. The supervisor is not a certified safety controller.

## Extended regression verification

Run the legacy regression suite from the checkout root:

```bash
python -m pytest tests/test_legacy_*.py -q
```

PyTorch-dependent tests require PyTorch; skipped tests are not passing evidence. The maintenance series added 97 regression cases; their execution and CI outcomes must be verified separately. No retained results, trained checkpoints or dataset files were rewritten by this series.

See the [repository Actions history](https://github.com/panagiotagrosdouli/DynNav/actions) for actual CI outcomes. Dependency, algorithm and runtime verification remains necessary before deploying any prototype.

---

## Navigation

- [DynNav project root](../README.md)
