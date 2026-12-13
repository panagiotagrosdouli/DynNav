# Contribution 02 — Uncertainty Estimation and Calibration

## Cross-session delayed-feedback calibration — 2026-12-13

New executed replay on four pinned MR.CLAM Dataset4/9 mirror files (320,943 reference/velocity rows; 3,347 accepted forecast windows). Frozen Dataset1 model, five policies, 90/95/99% levels, 24 future-label mutation checks. Nominal 95% Dataset9 frozen learned robust coverage only 7.82% / 7.55% at 1/3 s; 5s delayed rolling adaptation reaches 91.48% / 90.30% but mean radii grow to 50.71 / 207.65 cm. Dataset4 remains near nominal. Dataset9 mirror is incomplete compared with official duration and has 120 ms odometry cadence, so failure attribution remains unresolved. [Evidence, protocol and limitations](MRCLAM_CROSS_SESSION_ADAPTIVE_EVIDENCE_2026-12-13.md).

## New controlled real-data robust group calibration — 2026-12-13

Fresh raw-file execution on 925,919 recorded MR.CLAM reference-pose/velocity-command rows across five robots. Two-train/two-calibration/one-test cyclic folds, 7,349 and 2,427 forecast windows at 1 and 3 s. Fixed vs learned scale, pooled vs maximum calibration-group quantile under matched conditions. Learned max-group nominal 95% pooled coverage 95.93% / 96.21%, worst-robot 93.93% / 92.98%, mean radius 3.96 / 14.13 cm. Still not a group coverage guarantee or independent session evaluation. [Executed evidence and reproducibility](MRCLAM_ROBUST_GROUP_EVIDENCE_2026-12-13.md).

## Three-way physical-robot uncertainty calibration

New executed [MR.CLAM evidence](MRCLAM_THREE_WAY_UNCERTAINTY_EVIDENCE.md): 7,351 one-second and 2,428 three-second held-out windows, five cyclic three-train/one-calibration/one-test robot folds. Calibrated conditional 95% pooled coverage 95.17% / 94.52%, mean radii 0.03890 / 0.12971 m. Fixed calibrated coverage 94.72% / 94.15%, radii 0.06727 / 0.19798 m. Some individual robots fall below nominal coverage; horizons/folds share the recording. Independent log-linear model, not original PyTorch or validated sensor covariance.


## Latest authentic-data audit — 2026-12-10

Actually fetched and processed ten pinned real MR.CLAM files; 20 ordered calibration/test robot pairs; five nominal levels, global vs turn-conditioned residual radii. Fixed nominal one-second horizon and causal odometry cutoff. Repeated folds reuse observations, one session; no finite-sample guarantee, neural uncertainty integration or physical testing. Script and complete results included. CLI and full CI not independently run. No raw-data redistribution; mirror license/original FTP equality pending. [PR #310](https://github.com/panagiotagrosdouli/DynNav/pull/310)

Remaining gate: Validate clocks and extrinsics, obtain independent sequences and covariance outputs; assess coverage and sharpness.

Historical synthetic tests remain software controls. Current full CI and physical efficacy are not established. [Repository-wide audit](../../docs/AUTHENTIC_DATA_REPO_AUDIT_2026-12-10.md).


[Ελληνικά](README_GR.md)

## Authentic data — 2026-12-10 update

**Research objective:** Estimate empirical uncertainty and evaluate coverage against reference poses.

**Evidence status:** Verified offline: 2,328 matched Dingo/ground-truth pairs, 699 held out; 95% nominal interval covered 39.77%, test RMSE 0.535 m. Candidate XY alignment only. · [CI run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/48428861308) · [Evidence](../../evidence/c02_real_dingo_intervals_2026-12-10.json)

**Next scientific gate:** Validate clocks and extrinsics, obtain independent sequences and covariance outputs; assess coverage and sharpness.

Offline observations do not establish physical robot execution. Synthetic studies remain historical/software controls, not authentic-data acceptance evidence. [Repository-wide plan](../../docs/AUTHENTIC_DATA_TRANSITION.md).


[![Module](https://img.shields.io/badge/Module-02-purple)](.) [![Type](https://img.shields.io/badge/Type-Probabilistic%20Sensing-blue)](.) [![Status](https://img.shields.io/badge/Status-Core%20Upgraded-brightgreen)](.)

<p align="center">
  <img src="assets/uncertainty_calibration_pipeline.svg" alt="Conceptual uncertainty estimation and calibration pipeline" width="100%" />
</p>

<p align="center"><em>Conceptual overview of Contribution 02. The diagram explains the processing pipeline; it is not experimental evidence, a probabilistic guarantee, or a safety certification.</em></p>

> **Executed deep C02 validation (2026-11-09):** [DEEP_VALIDATION_REPORT.md](DEEP_VALIDATION_REPORT.md) documents the actually executed 10-seed map-instance-disjoint fit/calibration/held-out experiments, a reproducible two-epoch PyTorch drift uncertainty retraining with training-only normalization, regression tests, real GitHub Actions results and the remaining physical-robot evidence gaps. The data are original *generated grid-world* records, **not a physical robot localization dataset**.

## Plain-language summary

A robot should not only estimate where it is. It should also know how uncertain that estimate is.

Contribution 02 studies this problem. It asks whether uncertainty estimates produced by a navigation model are actually useful and whether they can be trusted as probabilistic confidence values.

The key finding is important:

> The uncertainty signal is informative, but not automatically calibrated.

That means high uncertainty often indicates higher error, but the numerical uncertainty value should not be blindly interpreted as a reliable confidence interval before calibration.

---

## Research Question

> **RQ2:** How can uncertainty be estimated, audited, calibrated, and safely passed into downstream navigation planners?

This contribution separates three concepts that are often confused:

1. **Uncertainty estimation** — the model outputs a sigma-like uncertainty value.
2. **Uncertainty informativeness** — larger uncertainty tends to correspond to larger prediction error.
3. **Uncertainty calibration** — the numerical uncertainty value has a reliable probabilistic meaning.

A navigation system needs all three if uncertainty is going to influence safety-critical planning.

---

## Motivation

Risk-aware planning depends on uncertainty. If a robot enters an unknown corridor, explores a frontier, or navigates under sensor drift, it should increase caution when its state estimate becomes unreliable.

However, raw uncertainty values can be misleading.

A model may say:

```text
sigma = 0.5
```

but the actual prediction error may behave like:

```text
error ≈ 2.0
```

In that case, the planner is underestimating danger. Contribution 02 therefore treats uncertainty as a quantity that must be measured, audited, and calibrated before being used by planning modules.

---

## Conceptual Pipeline

```text
sensor/model output
      ↓
prediction + raw uncertainty
      ↓
uncertainty-error audit
      ↓
calibration layer
      ↓
calibrated uncertainty
      ↓
risk map / belief-space planner / safe-mode trigger
```

The upgraded version of C02 adds the calibration layer explicitly.

---

## How It Works

### 1. Estimate uncertainty

The system produces a prediction and an uncertainty estimate.

```text
prediction: y_hat
uncertainty: sigma_raw
```

### 2. Compare uncertainty with real error

When ground truth or delayed feedback is available, compute:

```text
absolute_error = |y_hat - y_true|
```

Then evaluate whether `sigma_raw` is related to the observed error.

### 3. Measure calibration

C02 evaluates:

- MAE,
- Pearson correlation between sigma and absolute error,
- Spearman correlation between sigma and absolute error,
- ECE-style calibration error,
- coverage at 1σ, 2σ, and 3σ.

### 4. Calibrate uncertainty

The upgraded module provides two calibration methods:

| Method | Purpose |
|---|---|
| Global scale calibration | Correct systematic over/under-confidence with one multiplier |
| Quantile-bin calibration | Correct different uncertainty ranges separately |

### 5. Send calibrated uncertainty to planners

Downstream modules should prefer:

```text
calibrated_sigma
```

instead of raw uncertainty values.

---

## Files

```text
02_uncertainty_calibration/
├── README.md
├── assets/
│   └── uncertainty_calibration_pipeline.svg
├── code/
│   └── uncertainty_calibrator.py
├── docs/
│   └── SCIENTIFIC_UPGRADE.md
├── experiments/
│   └── eval_uncertainty_calibration.py
└── results/
    └── c02_calibration_benchmark.csv        # generated by the benchmark
```

---

## Quick Start

Run the calibration benchmark:

```bash
python contributions/02_uncertainty_calibration/experiments/eval_uncertainty_calibration.py
```

This generates:

```text
contributions/02_uncertainty_calibration/results/c02_calibration_benchmark.csv
```

To evaluate an external dataset, provide a CSV with columns:

```text
prediction,target,sigma
```

Example:

```bash
python contributions/02_uncertainty_calibration/experiments/eval_uncertainty_calibration.py \
  --input path/to/uncertainty_predictions.csv
```

---

## Original Experimental Results

The original evaluation tested whether predicted uncertainty correlates with actual prediction error.

Evaluation setting:

- 25,235 navigation states,
- 30 randomly generated grid-world planning tasks,
- uncertainty-error benchmark dataset,
- drift-aware navigation dataset.

### Quantitative results

| Metric | Value |
|---|---:|
| Total Samples | 25,235 |
| Mean Absolute Error (MAE) | 0.8986 |
| Pearson Correlation (σ, \|error\|) | -0.0504 |
| Spearman Correlation (σ, \|error\|) | 0.4040 |
| ECE-style Calibration Error | 3.0011 |
| Coverage @ 1σ | 86.84% |
| Coverage @ 2σ | 88.73% |
| Coverage @ 3σ | 89.53% |

---

## Interpretation of the Results

### Prediction accuracy

The model achieved MAE = 0.8986 across 25,235 evaluated states.

### Uncertainty-error relationship

The Pearson correlation was close to zero, which means the relationship between uncertainty and error was not strongly linear.

The Spearman correlation was 0.4040, which means uncertainty still carried useful ranking information: larger uncertainty values tended to correspond to larger errors.

### Calibration quality

The coverage values were far from ideal Gaussian calibration:

| Band | Ideal Gaussian Coverage | Observed Coverage |
|---|---:|---:|
| 1σ | 68.3% | 86.84% |
| 2σ | 95.4% | 88.73% |
| 3σ | 99.7% | 89.53% |

This means the uncertainty estimate should not yet be treated as a perfectly calibrated probabilistic confidence interval.

---

## New Upgrade Added

C02 now includes a calibration module:

```text
code/uncertainty_calibrator.py
```

It provides:

- uncertainty-error correlation metrics,
- coverage analysis,
- ECE-style calibration error,
- global scale calibration,
- quantile-bin calibration.

The new benchmark:

```text
experiments/eval_uncertainty_calibration.py
```

compares:

| Method | Meaning |
|---|---|
| `raw_sigma` | original uncertainty estimate |
| `global_scale` | one learned correction multiplier |
| `quantile_bin_calibrated` | piecewise correction by uncertainty range |

---

## Scientific Contribution

The upgraded C02 contribution is not simply:

> We estimate uncertainty.

It is stronger:

> We evaluate whether uncertainty is informative, measure whether it is calibrated, and provide a calibration layer so downstream planners receive a more trustworthy uncertainty signal.

This makes C02 a foundation for:

- risk-aware planning,
- belief-space planning,
- safe-mode switching,
- trust-aware navigation,
- dynamic rerouting under degraded sensing.

---

## Limitations

- Correlation does not imply reliable probabilistic calibration.
- Calibration may change under distribution shift.
- A calibration layer fitted on one map distribution may not generalize to another.
- The synthetic benchmark is useful for reproducibility, but final scientific claims should use real navigation logs when available.
- Calibrated uncertainty improves risk estimates but does not by itself guarantee safe control.

---

## Integration

- **Feeds into:** Contribution 03 — belief-space / risk-aware planning
- **Supports:** safe-mode policies when uncertainty becomes unreliable
- **Extended by:** Contribution 12 — diffusion maps for occupancy uncertainty
- **Extended by:** Contribution 24 — NeRF uncertainty for exploration

Recommended planner interface:

```text
planner_input = {
    prediction,
    raw_sigma,
    calibrated_sigma,
    calibration_error,
    reliability_score
}
```

---

## Conclusion

Contribution 02 establishes the uncertainty layer of DynNav.

The upgraded version makes the contribution more rigorous by distinguishing raw uncertainty from calibrated uncertainty. This is essential because downstream navigation modules should not use uncertainty as a safety signal unless its reliability has been measured.

---

## 2026-12-13 — Selective shift-aware replay (exploratory)

[Evidence and protocol](MRCLAM_SELECTIVE_SHIFT_EVIDENCE_2026-12-13.md) | [Experiment](experiments/eval_mrclam_selective_shift.mjs) | [Results](results/mrclam_selective_shift_2026-12-13.json)

Fresh replay of 320,943 pinned mirror source rows; 3,347 forecast windows, 16 conditions, 32 future-residual mutation checks passed. Delayed shadow-model monitoring, bounded-radius selection and abstention. Dataset9 1 s (5 s feedback, 0.25 m cap) conditional coverage 94.05%, acceptance 79.70%, covered/all 74.96%; 3 s (0.75 m cap) conditional coverage 84.35%, acceptance 31.00%, covered/all 26.15%. No 95% guarantee, independently held-out validation, native CLI or live safety claim. Same mirror attribution and retrospective eligibility limitations as prior replay. Full negative results retained.

