# C02 — Selective shift-aware uncertainty replay (2026-12-13)

## Scope and reproducibility

Exploratory extension of the cross-session adaptive replay in PR #369, not a new held-out validation. Re-fetched four complete pinned third-party files from ChengeYang/Probabilistic-Robotics-Algorithms at b597045a9dd86bbb93799607691d7cc3f4e7d8b8 (320,943 source rows). Mirror labels are Dataset4 and Dataset9, Robot3; original archives, license, identity and completeness are not independently verified. Source metadata and frozen model blob match the prior replay. The [official UTIAS description](https://asrl.utias.utoronto.ca/datasets/mrclam/) specifies approximately 1400 s and 2100 s respectively; mirror durations are about 1387 s for both. Odometry is velocity commands, not measured true velocity. Source quality and distribution shift cannot be separated by these experiments.

Run from repository root with Node and a local checkout of the pinned mirror:

```bash
node contributions/02_uncertainty_calibration/experiments/eval_mrclam_selective_shift.mjs /path/to/pinned/mirror
```

- [Replay code](experiments/eval_mrclam_selective_shift.mjs)
- [Recorded JSON](results/mrclam_selective_shift_2026-12-13.json)
- [Prior diagnostics](results/mrclam_cross_session_source_diagnostics.json)

## Policy

At nominal 95%, maintain the same frozen learned scale and rolling 128-score adaptive baseline. Only completed outcomes with end timestamp + delay <= decision timestamp enter history. After 32 available outcomes, choose in order frozen learned robust, rolling learned adaptive, then fixed robust if the candidate's last-32 shadow miss fraction is <= 10% and its radius is within the illustrative cap. Otherwise abstain; cold start also abstains. Shadow predictions are calculated on all evaluable windows, and oracle outcome feedback is assumed available even for abstentions. Caps (0.25/0.50 m for 1 s; 0.75/1.50 m for 3 s) are experimental budgets, not validated safe clearances. The monitor threshold is not a statistical guarantee or a calibrated false-alarm test. Thresholds were selected for this exploratory follow-up with prior results known.

## Actual replay

3,347 accepted forecast windows (1376, 462, 1138, 371), 16 conditions (2 sessions x 2 horizons x 2 delays x 2 caps), 32/32 future-outcome mutation checks at two cut points; comparisons include the decision at the cut. Replay uses the prior oracle initial pose and retrospective ground-truth endpoint acceptance. These tests establish no leakage of mutated future residuals for the tested cases, not full live pipeline causality. Native Node CLI and GitHub CI not verified by this run; core functions executed in an isolated JavaScript runtime. No new physical trial.

For 5 s feedback delay:

| Mirror label | Horizon | Cap (m) | Adaptive coverage | Selective accepted | Selective conditional coverage | Covered / all | Selective mean radius |
|---|---:|---:|---:|---:|---:|---:|---:|
| 4 | 1 | 0.25 | 95.20% | 97.31% | 97.16% | 94.55% | 3.02 cm |
| 4 | 3 | 0.75 | 96.32% | 92.64% | 96.96% | 89.83% | 12.91 cm |
| 9 | 1 | 0.25 | 91.48% | 79.70% | 94.05% | 74.96% | 5.82 cm |
| 9 | 1 | 0.50 | 91.48% | 85.68% | 94.05% | 80.58% | 10.36 cm |
| 9 | 3 | 0.75 | 90.30% | 31.00% | 84.35% | 26.15% | 18.29 cm |
| 9 | 3 | 1.50 | 90.30% | 58.49% | 91.24% | 53.37% | 46.77 cm |

Dataset9 1s at 0.25 m: 907 issued, 853 covered, 231 abstained. Dataset9 3s at 0.75 m: 115 issued, 97 covered, 256 abstained. The 30 s delay can worsen both selective and unconditional coverage. With 30 s and 0.75 m, Dataset9 3s selective coverage is 76.70% and acceptance 27.76%.

## Interpretation

Bounded radius is guaranteed by the selection condition for issued predictions, but neither 95% conditional coverage nor navigation safety is established. The reduction in mean and tail radius is partly mechanical because large predictions are rejected, and comparisons with unconditional baseline radii must be qualified. In Dataset9 even conditional coverage remains below 95% for all four 5 s settings and drops further at 30 s. The first frozen miss alarm occurs around 73 s and 135 s at the 1 s and 3 s horizons with 5 s delay, respectively; this is elapsed time from the first accepted window, not known shift-onset detection delay. No claims of independent validation or novelty over selective prediction literature.

Next: validate official source identities, introduce causal timestamp quality checks and a predeclared risk-coverage target with independent sessions; do not wire abstention into live control without a tested safe fallback and C03 interface contract.
