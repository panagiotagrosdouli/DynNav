# Uncertainty-Augmented Learned Heuristics for A*

## Research question

Can a learned cost-to-go estimate reduce search expansions while retaining acceptable path cost, and how does an uncertainty penalty affect that trade-off?

## Method

The experimental scoring function is

$$
f(n)=g(n)+\mu_h(n)+\beta\sigma_h(n).
$$

Here, $g(n)$ is accumulated path cost, $\mu_h(n)$ is the predicted remaining cost, $\sigma_h(n)$ is the predicted uncertainty and $\beta$ controls its contribution. This score is not necessarily admissible or consistent; predictive uncertainty is not itself collision probability.

## Historical numerical results

| Method | Reported expansions | Reported suboptimality |
|---|---:|---:|
| Classical A* | 212.6 | 1.000 |
| Learned, β = −0.5 | 104.9 | 1.0005 |
| Learned, β = 0 | 79.9 | 1.0005 |
| Learned, β = +0.5 | 81.2 | 1.009 |

The β = 0 row reports approximately 62.4% fewer expansions relative to classical A*. These historical values are retained from the previous documentation; raw provenance, dispersion and independent replication were not established in this revision. They do not establish lower wall-clock time, general optimality or physical safety.

## Reproduction entry point

From the repository root:

```bash
cd contributions/learned_uncertainty_astar/experiments
python run_experiment.py \
  --train-grids 200 \
  --eval-grids 100 \
  --epochs 80
```

The parent module contains code, experiments and results. Record seeds, training/evaluation splits, model checkpoints, timing and failure cases before drawing comparative conclusions.

[Research portfolio](../../README.md) · [C01 learned A*](../../01_learned_astar/README.md) · [Evaluation protocol](../../../docs/EVALUATION_PROTOCOL.md)

---

## Navigation

- [DynNav project root](../../../README.md)
