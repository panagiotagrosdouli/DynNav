# Multi-Robot Safe Mode, Threshold Ablation and Risk–Length λ-Sweep

This document describes the synthetic experiments for trust-triggered safe-mode
switching and risk-sensitive task allocation. The results are software-level
experiments; they do not establish physical-robot safety or deployment efficacy.

## 1. Problem setting

In multi-robot navigation with uncertain sensing, a robot may enter regions where
its self-assessed reliability is low. DynNav models this with a self-trust score
`S(t) ∈ [0, 1]` and evaluates three mechanisms:

- self-trust estimation;
- safe-mode policy switching;
- risk-aware task allocation.

## 2. Safe-mode policy

Given a threshold `τ`, the policy is:

- `S ≥ τ`: use `NORMAL_POLICY`;
- `S < τ`: use `SAFE_MODE_POLICY`.

Safe mode is intended to reduce cumulative and maximum risk, even when that
requires a longer route or higher distance cost. It is a planning policy, not a
formal safety shield and not a guarantee of collision avoidance.

## 3. Threshold ablation

Run the threshold experiment from the repository root:

```bash
PYTHONPATH=contributions/09_multi_robot/code:utils \
  python3 contributions/05_safe_mode_navigation/code/safe_mode_threshold_ablation.py
```

The original synthetic sweep tested `τ = 0.50, 0.60, 0.70, 0.80`. The recorded
illustrative comparison is:

| Policy | Distance | Risk | Maximum risk | Total cost |
| --- | ---: | ---: | ---: | ---: |
| Normal | 1.1 | 1.2 | 0.9 | 4.9 |
| Safe | 4.0 | 0.4 | 0.2 | 10.4 |

These values show the intended risk–distance trade-off in the synthetic setup;
they are not a hardware result and should not be generalized beyond this model.

## 4. Risk–length λ-sweep

Run the joint risk–length analysis:

```bash
(cd contributions/03_belief_risk_planning/results && \
  python3 ../../../research_experiments/analyze_lambda_sweep_risk_length.py)
```

The objective is:

```text
J = Distance + λ · Risk
```

The recorded sweep used `λ = 0, 0.5, 1, 2, 4, 8, 16`. In the synthetic run,
the planner switched to safer routes near `λ ≈ 4`.

| λ | Distance | Risk | Maximum risk | Assignment | Cost |
| ---: | ---: | ---: | ---: | --- | ---: |
| 0.0 | 1.1 | 1.2 | 0.9 | Riskier targets | 1.1 |
| 0.5 | 1.1 | 1.2 | 0.9 | Same | 1.7 |
| 1.0 | 1.1 | 1.2 | 0.9 | Same | 2.3 |
| 2.0 | 1.1 | 1.2 | 0.9 | Same | 3.5 |
| **4.0** | **4.0** | **0.4** | **0.2** | **Safer paths** | **5.6** |
| 8.0 | 4.0 | 0.4 | 0.2 | Same | 7.2 |
| 16.0 | 4.0 | 0.4 | 0.2 | Same | 10.4 |

## 5. Included scripts

| Script | Purpose |
| --- | --- |
| `contributions/09_multi_robot/code/multi_robot_safe_mode_experiment.py` | Baseline multi-robot experiment and policy switching |
| `contributions/09_multi_robot/code/multi_robot_safe_mode_logged.py` | Result logging |
| `contributions/05_safe_mode_navigation/code/safe_mode_threshold_ablation.py` | Threshold sweep |
| `research_experiments/analyze_lambda_sweep_risk_length.py` | Risk–length λ-sweep analysis |

The scripts write CSV outputs that can be used for plots and paper figures.

## 6. Interpretation and limitations

The experiment demonstrates a controllable trade-off: lower modeled risk can be
obtained by accepting additional distance cost. It does not show that the policy
detects all failures, that the trust score is calibrated on real robots, or that
safe mode provides a certified safety guarantee. Reproducible conclusions require
the exact configuration, seed set, implementation revision and generated result
files to be retained with each run.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](README.md)
