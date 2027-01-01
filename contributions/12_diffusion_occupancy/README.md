<h1 align="center">Nimbus · C12</h1>
<p align="center">DynNav · Robotics Research</p>

<!-- replicated-study:start -->
**Replicated simulation test: supported.** The trained diffusion model predicts moving occupancy better than a tuned blur of the last frame.

Brier score three steps ahead (lower is better): 0.0324 against 0.0441 for the baseline (last frame with tuned blur); difference -0.0117 [-0.0128, -0.0106], 95% CI, 300 paired units. [Protocol, limits and all results](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

## Comparative evaluation

The reported MSE decreases from 0.001034 to 0.000982 (5.03% relative reduction, calculated from rounded values). The 34 adjacent test pairs do not establish independent-session generalization or statistical significance.

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [LILocBench map + NavWareSet / recorded scans](https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/).
- **Evaluation:** Fit actual denoiser on office geometry; compare recorded sparse occupancy prediction to persistence.
- **Retained evidence:** [report](../../evidence/c12_navwareset_conditional_diffusion_2026-12-10.json) · [replay workflow](../../.github/workflows/c12-real-map-denoiser.yml).
- **Open scientific gate:** Temporal dynamic occupancy targets and independent sessions missing; geometry-only training is limited.
- **Boundary:** Recorded-data replay and generated Gazebo observations are separate; neither is a new physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C12 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18329160333) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Recorded Gazebo motion · C12

![C12 Gazebo](robot/rendered.gif)

### What was implemented and measured — Nimbus

| Stage | Evidence |
|---|---|
| Method | Fit a conditional linear noise predictor per diffusion step on 136 adjacent scan pairs; use the learned occupancy proxy in bounded sensor feedback. |
| Execution and result | 34 C12 test pairs: MSE 0.000982 vs 0.001034 persistence; motion error 0.04011 m. |
| Limitations | Sparse hit maps and adjacent frames, not full dynamic obstacle avoidance. |

**Files:** [execution code](../../scripts/rendered_fleet/perception.py) · [measured report](../../scripts/rendered_fleet/perception.json) · [run 49317507388](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49317507388) · [SDF](robot/model.sdf) · [docs](docs/) · [experiments](experiments/) · [tests](tests/).

**Data and reproduction:** [c12_navwareset_conditional_diffusion_2026-12-10.json](../../evidence/c12_navwareset_conditional_diffusion_2026-12-10.json). [Run the fleet](../../robots/README.md#run-one-or-more-robots) · [verify the recordings](../../scripts/rendered_fleet/extract_verified.py). The GIF contains five original frames from motion commissioning, not a video of the separate algorithm-specific mission. Full validation remains open.

Independent verification of all 5 original frames, SHA-256 digests and MCAP messages: [fleet verification report](../../robots/rendered_verification_49300308130.json). Rendering evidence does not certify a complete research mission or physical robot.

Measured scoped feedback gate: terminal error 0.04011 m ([artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49317507388/artifacts/16768972577)). Scope: Learned diffusion-noise proxy; not validated occupancy forecasting.

Five observed camera frames. Motion commissioning recorded depth × 17, scan × 28. The shared batch MCAP contains 4147 messages. This simulation checks motion and sensors only.

[Frame](robot/rendered.png) · [Trajectory](robot/rendered.csv) · [Metadata](robot/rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16757622792)

## Nimbus — dedicated C12 research robot

![Nimbus robot design and intended function](robot/overview.svg)

**Intended mission:** Predict future occupancy. Sensors: imu, lidar, depth. Dedicated Gazebo model and ROS 2 topics `/model/c12/...`.

[Robot architecture, operation and limits](robot/README.md) · [SDF](robot/model.sdf) · [ROS 2/Gazebo runs and trajectory artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

The image is a design schematic. Initial commissioning measures simulator motion and messages, not validation of the intended mission or a physical robot.

### Measured ROS 2 / Gazebo execution — 2026-12-14

![Measured Nimbus trajectory and speed](robot/measured_commissioning.svg)

**PASS — motion commissioning:** displacement 0.684 m, 101 world pose samples, 101 wheel odometry messages and 108 IMU messages. This is executed simulation, not physical robot data. The motion check does not establish contribution mission efficacy.

[Measured JSON](robot/measured_commissioning.json) · [Raw run artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16753534888)

## Latest authentic-data audit — 2026-12-10

Fit a small linear conditional noise estimator per timestep using real measured/annotated person displacement residuals. 20 DDPM steps and 64 samples, chronological 60/40 split with no overlapping training targets/test history. Compare persistence, constant velocity and fitted Gaussian residual baseline on held-out participant-center occupancy at 1/2 s. Source identity check, full learned weights and metrics. Same scene as C10, not whole-map occupancy, no original C12 network or physical deployment. Single seed, exploratory settings, license/calibration and CLI/CI pending. [PR #319](https://github.com/panagiotagrosdouli/DynNav/pull/319)

Remaining gate: Train actual diffusion model using recorded scans and independent later targets; retain checkpoints and calibration metrics.

Historical synthetic tests remain software controls. Current full CI and physical efficacy are not established. [Repository-wide audit](../../docs/AUTHENTIC_DATA_REPO_AUDIT_2026-12-10.md).

[Ελληνικά](README_GR.md)

## Authentic data — 2026-12-10 update

**Research objective:** Estimate or predict occupancy with learned probabilistic models.

**Evidence status:** Real-map denoising workflow exists; it is not evidence of trained diffusion forecasting on independent real sequences.

**Next scientific gate:** Train actual diffusion model using recorded scans and independent later targets; retain checkpoints and calibration metrics.

Offline observations do not establish physical robot execution. Synthetic studies remain historical/software controls, not authentic-data acceptance evidence. [Repository-wide plan](../../docs/AUTHENTIC_DATA_TRANSITION.md).

[![Module](https://img.shields.io/badge/Module-12-purple)](.) [![Type](https://img.shields.io/badge/Type-Probabilistic%20Planning-blue)](.) [![Status](https://img.shields.io/badge/Status-Core%20Upgraded-brightgreen)](.)

> **Actual neural training completed:** [REAL_MAP_TRAINING_EVIDENCE.md](REAL_MAP_TRAINING_EVIDENCE.md) documents a source-hash-verified LILocBench real-office occupancy denoising study: PyTorch conditional score network actually trained on 558 static-map tiles and assessed on 372 geographically separated held-out tiles, alongside baseline comparisons and exact CI artifacts. This is static-map restoration using **synthetic observation noise**, NOT future obstacle prediction, calibrated crash risk or C12-controlled physical robot navigation.

## Plain-language summary

A deterministic occupancy grid gives the robot one guess about the future.

A probabilistic occupancy model gives the robot multiple plausible futures.

Contribution 12 uses diffusion-style sampling to generate a distribution over future occupancy maps. From this ensemble, the planner can compute conservative risk maps such as CVaR-95 and avoid areas that may become occupied under plausible future scenarios.

The upgraded version adds evaluation metrics for the quality of the predicted risk maps.

The key idea is:

> A probabilistic map should be judged not only by whether it looks plausible, but by whether its probabilities match future occupancy outcomes.

---

## Research Question

> **RQ12:** Can diffusion-style occupancy prediction improve risk estimation for navigation compared with deterministic occupancy prediction?

This contribution studies:

- future occupancy prediction,
- generative sampling,
- ensemble uncertainty,
- CVaR risk maps,
- probabilistic calibration,
- high-risk detection,
- risk-map scoring rules.

---

## Conceptual Pipeline

```text
occupancy history
      ↓
diffusion-style sampling
      ↓
future occupancy ensemble
      ↓
mean / std / CVaR risk maps
      ↓
risk-weighted planner
      ↓
risk-map quality evaluation
```

---

## Existing Predictor

The existing `DiffusionOccupancyPredictor` generates multiple future occupancy samples and returns:

```text
{
    "mean": mean occupancy probability,
    "std": ensemble uncertainty,
    "cvar_95": conservative tail-risk map,
    "samples": sampled future occupancy maps
}
```

The planner can then compute a risk-weighted path cost using the CVaR map.

---

## New Upgrade Added

C12 now includes:

```text
risk_map_evaluator.py
```

This evaluates predicted risk maps using:

- Brier score,
- negative log likelihood,
- binary accuracy at threshold 0.5,
- high-risk precision,
- high-risk recall,
- CVaR conservatism gap,
- mean predicted risk,
- mean observed occupancy.

This makes the probabilistic claim measurable.

---

## Files

```text
12_diffusion_occupancy/
├── README.md
├── diffusion_occupancy.py
├── risk_map_evaluator.py
├── docs/
│   └── SCIENTIFIC_UPGRADE.md
├── experiments/
│   ├── eval_diffusion_occupancy.py
│   └── eval_risk_map_quality.py
└── results/
    ├── diffusion_eval.csv
    └── c12_risk_map_quality.csv
```

---

## Quick Start

Run the existing diffusion occupancy benchmark:

```bash
python contributions/12_diffusion_occupancy/experiments/eval_diffusion_occupancy.py \
    --n_scenarios 30 \
    --n_samples 10 \
    --out_csv contributions/12_diffusion_occupancy/results/diffusion_eval.csv
```

Run the new risk-map quality benchmark:

```bash
python contributions/12_diffusion_occupancy/experiments/eval_risk_map_quality.py
```

This generates:

```text
contributions/12_diffusion_occupancy/results/c12_risk_map_quality.csv
```

---

## Risk-Map Quality Metrics

| Metric | Meaning |
|---|---|
| Brier score | Mean squared error of predicted occupancy probabilities |
| Negative log likelihood | Penalizes confident wrong probabilities |
| Accuracy at 0.5 | Binary occupied/free accuracy after thresholding |
| High-risk precision | How many predicted high-risk cells were truly occupied |
| High-risk recall | How many truly occupied cells were captured as high risk |
| CVaR conservatism gap | Average CVaR risk minus average predicted risk |

---

## Scientific Contribution

The upgraded C12 contribution is not simply:

> Generate multiple occupancy maps.

It is stronger:

> Generate probabilistic occupancy maps and evaluate whether their predicted risk values match future occupancy outcomes using scoring rules and high-risk detection metrics.

This is necessary because a generative model can produce visually diverse samples without producing useful probabilities for planning.

---

## Integration

- **Feeds into:** C03 risk-aware planning through CVaR risk maps
- **Can trigger:** C05 safe mode if future occupancy risk rises
- **Supports:** C07 next-best-view exploration when future uncertainty affects viewpoint choice
- **Can combine with:** C24 NeRF uncertainty as an additional spatial prior
- **Should be calibrated with:** C02 uncertainty calibration methods

Recommended runtime interface:

```text
diffusion_output = {
    mean_risk_map,
    std_map,
    cvar_95_map,
    samples,
    quality_metrics
}
```

---

## Production Upgrade

The current implementation is intentionally lightweight and numpy-only.

A production model could replace the stub score network with a U-Net:

```python
from diffusers import UNet2DModel

score_net = UNet2DModel(
    sample_size=64,
    in_channels=1,
    out_channels=1,
)
```

The evaluation layer should remain, regardless of the model architecture.

---

## Limitations

- The current diffusion model is a lightweight stub, not a trained production diffusion model.
- The quality benchmark uses synthetic future occupancy outcomes for auditability.
- Real validation requires logged occupancy histories and future ground-truth occupancy.
- CVaR conservatism must be tuned; excessive conservatism can block useful paths.
- Probability calibration is not yet learned or post-calibrated.

---

## Next Research Step

The strongest extension is calibration-aware diffusion risk:

```text
sampled occupancy ensemble
      ↓
calibrated probability map
      ↓
CVaR planner input
```

This would connect C12 directly to C02 calibration and C03 risk-aware planning.

---

## Conclusion

Contribution 12 establishes the probabilistic future-occupancy layer of DynNav.

The upgraded version makes this layer scientifically stronger by evaluating whether predicted risk maps are probabilistically meaningful, not only visually plausible.

[C12 experimental scope and outstanding checks](../../docs/RESEARCH_PROGRESS_MATRIX.md#c12)

[Experimental results and limitations](../../docs/PHASE2_RESULTS.md)

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
