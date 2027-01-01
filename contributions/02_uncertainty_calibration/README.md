<h1 align="center">Sigma · C02</h1>
<p align="center"><strong>Localization Uncertainty Estimation and Calibration</strong></p>
<p align="center">DynNav · Panagiota Grosdouli</p>
<p align="center"><a href="README_GR.md">Ελληνικά</a> · <a href="../README.md">Research programme</a> · <a href="robot/README.md">Sigma</a> · <a href="RESEARCH_DOSSIER_EN.md">Research dossier</a></p>

<p align="center"><img src="robot/research_video.gif" width="720" alt="Recorded Sigma simulation"></p>

*Recorded Gazebo experiment; not physical validation.* [Provenance](robot/research_video.json)

<!-- replicated-study:start -->
**Replicated simulation test: supported.** Coverage calibration brings held-out one-sigma coverage closer to nominal.

Held-out one-sigma coverage error (lower is better): 0.0163 against 0.0771 for the baseline (uncalibrated sigma); difference -0.0608 [-0.0657, -0.0561], 95% CI, 300 paired units. [Protocol, limits and all results](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [MR.CLAM five robot pose streams](https://asrl.utias.utoronto.ca/datasets/mrclam/).
- **Evaluation:** Empirical coverage of predicted uncertainty intervals on held-out windows.
- **Retained evidence:** [c02_real_dingo_intervals_2026-12-10.json](../../evidence/c02_real_dingo_intervals_2026-12-10.json) · [MRCLAM three-way protocol](MRCLAM_THREE_WAY_UNCERTAINTY_EVIDENCE.md).
- **Open scientific gate:** Clock/extrinsic alignment and independent covariance label validation remain open.
- **Boundary:** Recorded-data replay and Gazebo simulation are separate experiments; neither is a physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C02 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18326554759) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Recorded Gazebo motion · C02

| Stage | Evidence |
|---|---|
| Method | Predict localization uncertainty intervals; evaluate empirical coverage on held-out MR.CLAM windows. |
| Execution and result | Gaussian NLL worsened from 1.076 to 1.196; two-sigma coverage decreased from 3.09% to 2.98% in dedicated mission. |
| Limitations | Motion success is not evidence of calibration quality; extrinsic alignment unverified. |

**Files:** [code](code/) · [models](models/) · [experiments](experiments/) · [results](results/) · [measured report](../../robots/nine_run_49313398996.json)

## Sigma — dedicated C02 research robot

| Engineering schematic | Measured Gazebo motion |
|:---:|:---:|
| ![Sigma](robot/overview.svg) | ![Trajectory](robot/measured_commissioning.svg) |

**Intended mission:** Predict calibrated uncertainty intervals for localization. Sensors: lidar, imu. Dedicated Gazebo model and ROS 2 topics `/model/c02/...`.

[Robot architecture, operation and limits](robot/README.md)

---

## Plain-language summary

A robot navigating in a real environment receives noisy sensor measurements and produces position estimates with associated uncertainties. Contribution 02 investigates whether these predicted uncertainties are well-calibrated: when the model says "I am 95% confident my position error is within radius r", does the robot's actual error satisfy that bound 95% of the time?

The contribution evaluates empirical coverage — the fraction of test windows where the actual position error falls inside the predicted interval — across five MR.CLAM robots, two prediction horizons (1 s and 3 s), and multiple calibration strategies. The goal is to close the gap between predicted and actual coverage without making intervals so wide as to be useless.

A downstream planner that uses poorly calibrated uncertainty will either over-commit to risky moves (undercoverage) or be unnecessarily conservative (overcoverage). Reliable intervals are a prerequisite for safe autonomous navigation.

---

## Research Question

> **RQ02:** Can predictive localization intervals achieve reliable empirical coverage without becoming excessively wide?

This contribution studies:

- Empirical coverage measurement across robot groups and time horizons,
- Calibration methods for predicted uncertainty intervals,
- Coverage vs. radius sharpness trade-offs,
- Stratified evaluation per robot to avoid pooled-coverage overoptimism,
- Drift-aware uncertainty prediction for changing environments,
- Selective prediction for high-confidence intervals only.

---

## Conceptual Pipeline

```text
raw sensor measurements
        ↓
localization model
        ↓
predicted position + uncertainty σ
        ↓
calibration layer (GlobalScaleCalibrator / QuantileBinCalibrator)
        ↓
calibrated interval radius r_cal
        ↓
coverage evaluation: ||e_i|| ≤ r_cal ?
        ↓
CalibrationReport (coverage, ECE, Pearson/Spearman, mean σ)
```

---

## Mathematical Framework

For position error $e_i$ and predicted radius $r_i$, empirical coverage is

$$\widehat C=\frac{1}{N}\sum_{i=1}^{N}\mathbf{1}\{\|e_i\|\le r_i\}.$$

Evaluate coverage alongside mean radius, stratified by robot and prediction horizon. Pooled coverage is not a groupwise guarantee.

---

## Existing Components

| Module | Key classes / functions |
|---|---|
| `uncertainty_calibrator.py` | `CalibrationReport`, `GlobalScaleCalibrator`, `QuantileBinCalibrator`, `evaluate_calibration` |
| `drift_aware_planner.py` | `load_drift_model`, `predict_drift` |
| `build_calib_aware_uncertainty_grid.py` | Calibration-aware grid construction |
| `build_learned_uncertainty_grid.py` | Learned uncertainty grid from model outputs |
| `drift_dataset_builder.py` | Build drift training datasets from logs |
| `train_drift_predictor.py` | Train ridge regression drift model |
| `train_drift_uncertainty_net.py` | Train uncertainty network with drift awareness |
| `drift_uncertainty_analysis.py` | Analyse drift effect on coverage |
| `radius_scores.py` | Radius sharpness scoring utilities |
| `planar_gaussian_metrics.py` | 2-D Gaussian evaluation metrics |

---

## Files

```text
02_uncertainty_calibration/
├── README.md
├── code/
│   ├── uncertainty_calibrator.py
│   ├── drift_aware_planner.py
│   ├── build_calib_aware_uncertainty_grid.py
│   ├── build_learned_uncertainty_grid.py
│   ├── drift_dataset_builder.py
│   ├── train_drift_predictor.py
│   └── radius_scores.py
├── experiments/
├── models/
└── results/
```

---

## Quick Start

```bash
# Evaluate calibration on a results CSV
python contributions/02_uncertainty_calibration/code/drift_uncertainty_analysis.py

# Build a calibration-aware uncertainty grid
python contributions/02_uncertainty_calibration/code/build_calib_aware_uncertainty_grid.py
```

---

## Recorded-data evaluation

| MR.CLAM method | Coverage 1 s / 3 s | Mean radius 1 s / 3 s |
|---|---:|---:|
| Conditional calibrated | 95.17% / 94.52% | 0.03890 / 0.12971 m |
| Fixed calibrated | 94.72% / 94.15% | 0.06727 / 0.19798 m |

Nominal coverage 95%; 7,351 and 2,428 held-out windows, five cyclic 3/1/1 robot folds sharing recording provenance. Independent log-linear model, not validation of the original neural model. [Protocol and evidence](MRCLAM_THREE_WAY_UNCERTAINTY_EVIDENCE.md).

Frozen robust learned calibration on Dataset9 reported only 7.82% / 7.55% coverage on an incompletely verified mirror. Adaptation and selective prediction introduce radius and acceptance trade-offs; see the [full dossier](RESEARCH_DOSSIER_EN.md).

---

## Metrics

| Metric | Meaning |
|---|---|
| Coverage at k-sigma | Fraction of windows where error ≤ k·σ |
| ECE (expected calibration error) | Binned coverage gap vs. confidence |
| Pearson/Spearman ρ | Correlation between σ and actual error |
| Mean radius | Average predicted interval width |
| MAE | Mean absolute position error |

---

## Scientific Contribution

A naive baseline would use raw model uncertainty directly as a risk proxy, without checking whether it matches actual errors. C02 makes the calibration gap explicit and provides lightweight calibration layers (`GlobalScaleCalibrator`, `QuantileBinCalibrator`) that can be applied post-hoc to any model output, without retraining.

The key result is that conditional calibration achieves near-nominal 95% coverage with smaller intervals than fixed calibration, but only under shared recording provenance. Cross-session generalization is an open gate.

---

## Integration

- **Feeds into:** C03 belief-risk planning, which uses calibrated σ for belief propagation
- **Feeds into:** C05 safe-mode threshold, which uses uncertainty magnitude
- **Used by:** `neural_uncertainty/` module (histogram and affine calibration methods)
- **Dataset:** MR.CLAM via `drift_dataset_builder.py`

---

## Limitations

- Independent sessions, clock alignment and reference covariance validation remain open.
- No verified physical Sigma trials.
- Frozen calibration on Dataset9 showed only 7.82% coverage — model generalization is not established.
- Pooled coverage across robots is not a per-robot guarantee.

---

## Next Research Step

The highest-value extension is cross-session validation: train calibration on one recording session, evaluate on a genuinely independent session with separately validated extrinsics and clock synchronization. This would distinguish calibration efficacy from shared recording bias.

---

## Conclusion

Contribution 02 makes localization uncertainty calibration explicit and measurable. Near-nominal coverage is achievable on shared recordings, but independent-session validation and drift-robust calibration remain the open scientific gates.

[Full protocols, historical results and references](RESEARCH_DOSSIER_EN.md) · [MR.CLAM source](https://asrl.utias.utoronto.ca/datasets/mrclam/)

## Dataset programme

- Official source: <https://asrl.utias.utoronto.ca/datasets/mrclam/>
- Retained report: [evidence/c02_real_dingo_intervals_2026-12-10.json](../../evidence/c02_real_dingo_intervals_2026-12-10.json)
- Remaining gate: Clock/extrinsic alignment and independent covariance labels; simulator calibration worsened.

## Historical audit — 2026-12-10

Estimate empirical uncertainty and evaluate coverage against reference poses.

Verified offline: 2,328 matched Dingo/ground-truth pairs, 699 held out; 95% nominal interval covered 39.77%, test RMSE 0.535 m. Candidate XY alignment only.

Validate clocks and extrinsics, obtain independent sequences and covariance outputs; assess coverage and sharpness.

## Coverage calibration (30 December 2026)

The global and per-bin scalers fit the median absolute error. That is below one standard deviation, so using their output as sigma reduced one-sigma coverage from about 0.70 to 0.49. `CoverageCalibrator` fits coverage directly with the split-conformal quantile.

Held-out synthetic results, 2,500 test samples, seed 13; nominal one-sigma coverage is 0.683:

| Raw sigma | Raw coverage | Median scaling | Coverage calibration (10 bins) |
|---|---:|---:|---:|
| as generated | 0.698 | 0.488 | 0.678 |
| halved (overconfident) | 0.406 | 0.488 | 0.678 |
| doubled (underconfident) | 0.946 | 0.488 | 0.678 |

The generated sigma was already close to nominal, so calibration gains little there. Median scaling remains the better choice when a typical absolute error is wanted. Coverage holds only for data exchangeable with the calibration set.

```bash
python contributions/02_uncertainty_calibration/experiments/eval_uncertainty_calibration.py --sigma-scale 0.5 --out /tmp/c02.csv
```

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
