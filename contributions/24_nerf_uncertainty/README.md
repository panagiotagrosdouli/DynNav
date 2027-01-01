# Contribution 24 — NeRF Uncertainty Maps and Navigation Evaluation

<!-- replicated-study:start -->
**Replicated simulation test: not shown.** Ensemble disagreement ranks depth errors in unseen views better than single-model ray spread.

Rank correlation of uncertainty with true depth error (higher is better): 0.482 against 0.477 for the baseline (depth spread along the ray); difference 0.00414 [-0.0557, 0.0667], 95% CI, 40 paired units. [Protocol, limits and all results](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

**Follow-up, new method on unused seeds: supported.** Adding the disagreement between models and the spread along the ray ranks depth errors better than disagreement alone: correlation 0.604 against 0.508 (60 pairs, 50 better); ray spread alone gives 0.491. [Method and limits](../../research_experiments/followup/README.md).

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [TUM RGB-D freiburg1_xyz](https://cvg.cit.tum.de/data/datasets/rgbd-dataset).
- **Evaluation:** Actual depth-supervised volumetric field training, held-out color/depth; dropout uncertainty diagnostic.
- **Retained evidence:** [report](../../evidence/c23_c24_real_tum_training_2026-12-14.json) · [replay workflow](../../.github/workflows/c23-c24-real-rgbd.yml).
- **Open scientific gate:** No calibration guarantee or online NeRF SLAM; independent scenes required.
- **Boundary:** Recorded-data replay and generated Gazebo observations are separate; neither is a new physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C24 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18329447336) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Recorded Gazebo motion · C24

![C24 Gazebo](robot/rendered.gif)

### What was implemented and measured — Radiance

| Stage | Evidence |
|---|---|
| Method | Train two depth-supervised volumetric fields from known-pose RGB-D; use their disagreement at observed surfaces for bounded feedback. |
| Execution and result | PSNR 40.19/41.78 dB, depth RMSE 0.088/0.073 m; motion error 0.04116 m. |
| Limitations | Simple low-variance scene; no calibrated uncertainty or online NeRF SLAM. |

**Files:** [implementation or weights](../../scripts/rendered_fleet/train_rgbd.py) · [measured report](../../robots/rgbd/C24.json) · [run 49317507388](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49317507388) · [SDF](robot/model.sdf) · [docs](docs/) · [experiments](experiments/).

**Data and reproduction:** [c23_c24_real_tum_training_2026-12-14.json](../../evidence/c23_c24_real_tum_training_2026-12-14.json). [Run the fleet](../../robots/README.md#run-one-or-more-robots) · [verify the recordings](../../scripts/rendered_fleet/extract_verified.py). The GIF contains five original frames from motion commissioning, not a video of the separate algorithm-specific mission. Full validation remains open.

Independent verification of all 5 original frames, SHA-256 digests and MCAP messages: [fleet verification report](../../robots/rendered_verification_49300308130.json). Rendering evidence does not certify a complete research mission or physical robot.

Measured scoped feedback gate: terminal error 0.04116 m ([artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49317507388/artifacts/16768972577)). Scope: Neural-field disagreement feedback; not full NeRF reconstruction.

Five observed camera frames. Motion commissioning recorded rgb × 16, depth × 16. The shared batch MCAP contains 4000 messages. This simulation checks motion and sensors only.

[Frame](robot/rendered.png) · [Trajectory](robot/rendered.csv) · [Metadata](robot/rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16759992743)

[Known-pose RGB-D training](../../robots/rgbd/README.md)

## New executed authentic-data experiments — 2026-12-14

Actual depth-supervised volumetric field trained twice on 28,722 real TUM rays; held-out PSNR 14.37/14.07 dB, depth RMSE 0.221/0.242 m. No calibrated uncertainty guarantee.

[Evidence 1](../../evidence/c23_c24_real_tum_training_2026-12-14.json) · [C01–C26 evidence inventory](../../docs/studies/C01_C26_EXECUTED_AUTHENTIC_GAZEBO_2026-12-14.md).

## Radiance — dedicated C24 research robot

![Radiance robot design and intended function](robot/overview.svg)

**Intended mission:** Estimate neural-map uncertainty. Sensors: imu, rgb, depth. Dedicated Gazebo model and ROS 2 topics `/model/c24/...`.

[Robot architecture, operation and limits](robot/README.md) · [SDF](robot/model.sdf) · [ROS 2/Gazebo runs and trajectory artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

The image is a design schematic. Initial commissioning measures simulator motion and messages, not validation of the intended mission or a physical robot.

### Measured ROS 2 / Gazebo execution — 2026-12-14

![Measured Radiance trajectory and speed](robot/measured_commissioning.svg)

**PASS — motion commissioning:** displacement 0.681 m, 101 world pose samples, 101 wheel odometry messages and 108 IMU messages. This is executed simulation, not physical robot data. The motion check does not establish contribution mission efficacy.

[Measured JSON](robot/measured_commissioning.json) · [Raw run artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16754710237)

[Ελληνικά](README_GR.md)

## Authentic data — 2026-12-10 update

**Research objective:** Estimate uncertainty in neural scene reconstruction.

**Evidence status:** Actual NeRF training and uncertainty calibration on real images not verified here.

**Next scientific gate:** Acquire calibrated multiview imagery; train actual NeRF and evaluate held-out uncertainty versus error.

Offline observations do not establish physical robot execution. Synthetic studies remain historical/software controls, not authentic-data acceptance evidence. [Repository-wide plan](../../docs/AUTHENTIC_DATA_TRANSITION.md).

[![Module](https://img.shields.io/badge/Module-24-purple)](.) [![Type](https://img.shields.io/badge/Type-3D%20Mapping%20%2F%20Uncertainty-blue)](.) [![Status](https://img.shields.io/badge/Status-Core%20Upgraded-brightgreen)](.)

## Plain-language summary

A NeRF can reconstruct how a scene looks, but for robot navigation the more important question is often:

```text
Where is the robot uncertain about the scene?
```

Contribution 24 uses NeRF-style rendering uncertainty as a spatial uncertainty signal. High uncertainty can indicate poorly observed, novel-view, or out-of-distribution regions that should be explored carefully.

The upgraded version adds evaluation metrics for whether NeRF uncertainty is useful as a navigation signal.

---

## Research Question

> **RQ24:** Does NeRF-derived uncertainty provide useful exploration and safety information beyond ordinary occupancy entropy or visual reconstruction alone?

This contribution studies:

- TinyNeRF-style radiance-field querying,
- MC-dropout uncertainty,
- ray-level uncertainty aggregation,
- 2D uncertainty projection,
- uncertainty-guided exploration weighting,
- uncertainty calibration,
- OOD / poorly observed region detection,
- planning-safety gain.

---

## Conceptual Pipeline

```text
camera poses
      ↓
ray casting through TinyNeRF
      ↓
MC-dropout density uncertainty
      ↓
2D uncertainty map
      ↓
exploration priority weights
      ↓
NBV target or risk-aware planner
      ↓
uncertainty-quality evaluation
```

---

## Existing Components

The original C24 implementation includes:

- `NeRFConfig`,
- `PositionalEncoder`,
- `TinyNeRF`,
- MC-dropout uncertainty sampling,
- `render_ray`,
- `NeRFUncertaintyMapper`,
- uncertainty-map construction from camera poses,
- conversion from uncertainty maps to exploration weights.

---

## New Upgrade Added

C24 now includes:

```text
nerf_uncertainty_evaluator.py
```

This evaluator measures:

- Brier score,
- negative log likelihood,
- expected calibration error,
- OOD AUROC,
- novel-view uncertainty gap,
- exploration precision@k,
- planning safety gain proxy,
- mean uncertainty in known and unknown regions.

---

## Files

```text
24_nerf_uncertainty/
├── README.md
├── nerf_uncertainty.py
├── nerf_uncertainty_evaluator.py
├── docs/
│   └── SCIENTIFIC_UPGRADE.md
├── experiments/
│   └── eval_nerf_uncertainty.py
└── results/
    └── c24_nerf_uncertainty.csv
```

---

## Quick Start

Build an uncertainty map:

```python
from contributions.24_nerf_uncertainty.nerf_uncertainty import NeRFUncertaintyMapper, NeRFConfig
import numpy as np

mapper = NeRFUncertaintyMapper(cfg=NeRFConfig(grid_size=(64, 64)))
poses = [np.eye(4) for _ in range(10)]
unc_map = mapper.build_uncertainty_map(poses)
weights = mapper.uncertainty_to_exploration_weights(unc_map, occupancy=None)
next_frontier = np.unravel_index(weights.argmax(), weights.shape)
print(next_frontier)
```

Run the new uncertainty-quality benchmark:

```bash
python contributions/24_nerf_uncertainty/experiments/eval_nerf_uncertainty.py
```

This generates:

```text
contributions/24_nerf_uncertainty/results/c24_nerf_uncertainty.csv
```

---

## Benchmark Scenarios

| Scenario | Purpose |
|---|---|
| `nominal_scene` | Tests uncertainty quality in a normal partially observed scene |
| `ood_view_shift` | Tests whether uncertainty rises under shifted / poorly observed view coverage |

---

## Evaluation Metrics

| Metric | Meaning |
|---|---|
| Brier score | Probability-quality score for uncertainty-as-risk |
| Negative log likelihood | Penalizes overconfident wrong uncertainty estimates |
| Expected calibration error | Measures mismatch between predicted uncertainty and observed risk frequency |
| OOD AUROC | Ability of uncertainty to detect unknown / poorly observed cells |
| Novel-view uncertainty gap | Difference between novel unknown and known-region uncertainty |
| Exploration precision@k | Fraction of top uncertainty cells that are genuinely unknown |
| Planning safety gain | Risk-path cost improvement compared with entropy-style baseline |
| Known/unknown mean uncertainty | Whether unknown regions are assigned higher uncertainty |

---

## Scientific Contribution

The upgraded C24 contribution is not simply:

> Build a NeRF uncertainty heatmap.

It is stronger:

> Evaluate NeRF uncertainty as a navigation signal using calibration, OOD detection, exploration-priority, novel-view, and planning-safety metrics.

This makes the module scientifically testable and connects radiance-field uncertainty to robot decision-making.

---

## Integration

- **Uses:** C02 uncertainty calibration ideas for reliability checking
- **Feeds into:** C07 next-best-view exploration through uncertainty-weighted frontier selection
- **Combines with:** C12 diffusion occupancy as a future-risk prior
- **Combines with:** C23 Gaussian Splatting maps for explicit 3D mapping
- **Can trigger:** C05 safe mode when uncertainty is high along the planned route

Recommended runtime interface:

```text
nerf_uncertainty_output = {
    uncertainty_map,
    exploration_weights,
    ood_score,
    calibration_metrics,
    planning_safety_gain
}
```

---

## Limitations

- The current NeRF implementation is a lightweight numpy TinyNeRF, not a production nerfstudio or instant-NGP model.
- The benchmark uses synthetic uncertainty and risk fields for reproducibility.
- Planning safety gain is a proxy based on grid path risk, not physical robot execution.
- Real validation requires posed image sequences, trained radiance fields, held-out novel views, and measured rendering errors.

---

## Next Research Step

The strongest extension is active NeRF mapping:

```text
NeRF uncertainty
      ↓
next-best-view target
      ↓
new RGB-D or RGB observation
      ↓
NeRF update
      ↓
uncertainty reduction and safer planning
```

This would connect C24 directly to C07 and C23 in a closed-loop active perception system.

---

## Conclusion

Contribution 24 establishes the NeRF uncertainty layer of DynNav.

The upgraded version makes the contribution stronger by evaluating whether NeRF-derived uncertainty is calibrated, OOD-sensitive, useful for exploration, and beneficial for planning safety.

[C24 experimental scope and outstanding checks](../../docs/RESEARCH_PROGRESS_MATRIX.md#c24)

[Experimental results and limitations](../../docs/PHASE2_RESULTS.md)

### Earlier base readiness recording (not a NeRF experiment)

[Original two-second readiness-only recording](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49654238684/artifacts/16937172863), archive CRC and manifest SHA-256 verified. Excluded from contribution-specific recording count; newer C24 scoped experiment required.

### Scoped recorded result

Two-seed live simulated RGB-D field fitting; 4096 training rays, 2966 held-out same-frame rays; PSNR 26.82/26.80 dB, depth RMSE 0.144/0.148 m. No novel-view or physical calibration claim.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
