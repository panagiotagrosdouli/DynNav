# neural_uncertainty

Neural-network based uncertainty estimation, calibration, OOD detection, and online drift adaptation for DynNav.

## Modules

### Calibration

| File | Description |
|------|-------------|
| `calibration_methods.py` | `HistogramCalibrator` and `AffineCalibrator` — post-hoc confidence calibration via binned histogram or affine scaling |
| `run_uncertainty_calibration_*.py` | Scripts to prepare, evaluate, and compare calibration methods |

### Self-awareness and navigation modes

| File | Description |
|------|-------------|
| `self_awareness_controller.py` | `SelfAwarenessController` — computes a Self-Trust Index and switches between `NORMAL`, `CAUTIOUS`, and `SAFE_STOP` navigation modes based on live uncertainty |

### OOD detection

| File | Description |
|------|-------------|
| `run_ood_detection_eval.py` | Evaluate out-of-distribution detection using prediction-variance scores |

### Online drift adaptation

| File | Description |
|------|-------------|
| `online_drift_uncertainty.py` | `SimpleDriftUncertaintyNet` — MLP with MC Dropout for online drift regression; `OnlineDriftAdapter` for streaming adaptation |
| `predict_uncertainty.py` | Inference wrapper (requires PyTorch) |
| `train_uncertainty_net.py` | Training script |

### Multi-robot / language extensions

| File | Description |
|------|-------------|
| `multi_robot_cooperative_planning.py` | Shared uncertainty pooling across a robot fleet |
| `language_to_navigation_policy.py` | Map natural-language instructions to uncertainty-aware navigation policies |
| `run_language_navigation_demo.py` | Demo of language-driven navigation |

## Install

PyTorch is an optional dependency. Calibration and self-awareness run without it:

```bash
pip install -e ".[dev]"
# For neural methods:
pip install torch
```

## Quick start

```python
from neural_uncertainty import HistogramCalibrator, SelfAwarenessController

cal = HistogramCalibrator(n_bins=20)
cal.fit(confidences, labels)
calibrated = cal.predict(confidences)

ctrl = SelfAwarenessController(trust_threshold_cautious=0.6, trust_threshold_stop=0.3)
mode = ctrl.update(uncertainty_score=0.45)
```

---

## Navigation

- [DynNav project root](../README.md)
