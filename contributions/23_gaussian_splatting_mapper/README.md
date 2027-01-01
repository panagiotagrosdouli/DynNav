# Contribution 23 — Gaussian Splatting Mapper and Navigation-Map Evaluation

<!-- replicated-study:start -->
**Replicated simulation test: supported.** The Gaussian map recovers occupancy better than a plain hit grid.

Occupancy IoU (higher is better): 0.674 against 0.603 for the baseline (grid of cells hit at least once); difference 0.0709 [0.0649, 0.0771], 95% CI, 60 paired units. [Protocol, limits and all results](../../research_experiments/replicated/README.md).
<!-- replicated-study:end -->

## Authentic recorded-data and ROS 2 evidence

- **Recorded source:** [TUM RGB-D freiburg1_xyz](https://cvg.cit.tum.de/data/datasets/rgbd-dataset).
- **Evaluation:** Native incremental Gaussian geometry, held-out frames; separate learned simulated RGB-D splats.
- **Retained evidence:** [report](../../evidence/c23_c24_real_tum_training_2026-12-14.json) · [replay workflow](../../.github/workflows/c23-c24-real-rgbd.yml).
- **Open scientific gate:** Production differentiable multi-view 3DGS and independent scene tests not established.
- **Boundary:** Recorded-data replay and generated Gazebo observations are separate; neither is a new physical DynNav trial.

<!-- dynnav-research-video:start -->
### Dedicated ROS 2 / Gazebo recording

![C23 original simulation excerpt](robot/research_video.gif)

[Full MP4, metadata and experiment artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/52960551589/artifacts/18329530832) · [Video provenance](robot/research_video.json)

Scope: scoped experiment; exit 0 (execution only). Original simulation footage, not a physical robot or proof of efficacy.
<!-- dynnav-research-video:end -->

## Recorded Gazebo motion · C23

![C23 Gazebo](robot/rendered.gif)

### What was implemented and measured — Splat

| Stage | Evidence |
|---|---|
| Method | Train 256 isotropic 3D Gaussians from synchronized known-pose RGB-D, using covariance projection and alpha composition; apply coverage feedback. |
| Execution and result | Test color MSE 0.01295 vs 0.01957 constant; depth RMSE 0.709 m; motion error 0.03991 m. |
| Limitations | Known-pose short scene, limited geometry; no validated SLAM or online reconstruction. |

**Files:** [implementation or weights](../../scripts/rendered_fleet/train_rgbd.py) · [measured report](../../robots/rgbd/C23.json) · [run 49317507388](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49317507388) · [SDF](robot/model.sdf) · [docs](docs/) · [experiments](experiments/).

**Data and reproduction:** [c23_c24_real_tum_training_2026-12-14.json](../../evidence/c23_c24_real_tum_training_2026-12-14.json). [Run the fleet](../../robots/README.md#run-one-or-more-robots) · [verify the recordings](../../scripts/rendered_fleet/extract_verified.py). The GIF contains five original frames from motion commissioning, not a video of the separate algorithm-specific mission. Full validation remains open.

Independent verification of all 5 original frames, SHA-256 digests and MCAP messages: [fleet verification report](../../robots/rendered_verification_49300308130.json). Rendering evidence does not certify a complete research mission or physical robot.

Measured scoped feedback gate: terminal error 0.03991 m ([artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49317507388/artifacts/16768972577)). Scope: Gaussian point coverage feedback; not full Gaussian splatting reconstruction.

Five observed camera frames. Motion commissioning recorded rgb × 16, depth × 16. The shared batch MCAP contains 4000 messages. This simulation checks motion and sensors only.

[Frame](robot/rendered.png) · [Trajectory](robot/rendered.csv) · [Metadata](robot/rendered.json) · [ROS bag](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130/artifacts/16759992743)

[Known-pose RGB-D training](../../robots/rgbd/README.md)

## New executed authentic-data experiments — 2026-12-14

32 real TUM RGB-D training frames, 12 held-out, 1,163 Gaussian centers from 1,920 sampled points; geometry RMSE 0.0614 m vs 0.0604 m raw points. Not full differentiable 3DGS.

[Evidence 1](../../evidence/c23_c24_real_tum_training_2026-12-14.json) · [C01–C26 evidence inventory](../../docs/studies/C01_C26_EXECUTED_AUTHENTIC_GAZEBO_2026-12-14.md).

### Actual Gazebo Harmonic rendering and ROS bag — 2026-12-14

![Splat actual Gazebo overhead camera frame](robot/gazebo_scene.png)

**PASS — rendered sensor commissioning.** Sensor counts during the motion check: rgb: 16, depth: 16. MCAP bag: 3235 messages for the batch. The PNG is from an independent simulator observer camera, with SHA-256 verified on decoded bytes. Not a physical robot photograph or validation of the full autonomous mission.

[Image and sensor provenance](robot/gazebo_rendered_evidence.json) · [ROS bag and full artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49299634657/artifacts/16757656729)

## Splat — dedicated C23 research robot

![Splat robot design and intended function](robot/overview.svg)

**Intended mission:** Collect calibrated views for 3DGS. Sensors: imu, rgb, depth. Dedicated Gazebo model and ROS 2 topics `/model/c23/...`.

[Robot architecture, operation and limits](robot/README.md) · [SDF](robot/model.sdf) · [ROS 2/Gazebo runs and trajectory artifacts](https://github.com/panagiotagrosdouli/DynNav/actions/workflows/research-robot-fleet.yml).

The image is a design schematic. Initial commissioning measures simulator motion and messages, not validation of the intended mission or a physical robot.

### Measured ROS 2 / Gazebo execution — 2026-12-14

![Measured Splat trajectory and speed](robot/measured_commissioning.svg)

**PASS — motion commissioning:** displacement 0.640 m, 101 world pose samples, 101 wheel odometry messages and 108 IMU messages. This is executed simulation, not physical robot data. The motion check does not establish contribution mission efficacy.

[Measured JSON](robot/measured_commissioning.json) · [Raw run artifact](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49292265965/artifacts/16754710237)

[Ελληνικά](README_GR.md)

## Authentic data — 2026-12-10 update

**Research objective:** Reconstruct scene geometry and appearance from calibrated views.

**Evidence status:** Actual 3DGS training on real calibrated images not verified by this audit.

**Next scientific gate:** Acquire licensed multiview RGB and poses; train actual 3DGS, retain checkpoint and evaluate held-out rendering/geometry.

Offline observations do not establish physical robot execution. Synthetic studies remain historical/software controls, not authentic-data acceptance evidence. [Repository-wide plan](../../docs/AUTHENTIC_DATA_TRANSITION.md).

[![Module](https://img.shields.io/badge/Module-23-purple)](.) [![Type](https://img.shields.io/badge/Type-3D%20Mapping-blue)](.) [![Status](https://img.shields.io/badge/Status-Core%20Upgraded-brightgreen)](.)

## Plain-language summary

A 2D occupancy grid is useful for planning, but it can hide the 3D structure and uncertainty of the scene.

Contribution 23 builds an incremental 3D Gaussian Splatting-style map from RGB-D / point-cloud observations. Each Gaussian represents a local scene element with:

- 3D position,
- covariance / shape,
- opacity,
- colour,
- confidence.

The upgraded version adds a mapping-quality benchmark:

> The Gaussian map is evaluated as a navigation map using occupancy accuracy, uncertainty usefulness, frontier quality, and representation efficiency.

---

## Research Question

> **RQ23:** Does a Gaussian-Splatting-style 3D map provide useful occupancy, uncertainty, and frontier information for navigation compared with a simple 2D occupancy representation?

This contribution studies:

- incremental 3D Gaussian map updates,
- Gaussian merging and pruning,
- confidence decay,
- occupancy projection,
- uncertainty maps,
- frontier detection,
- mapping-quality evaluation.

---

## Conceptual Pipeline

```text
RGB-D / point cloud frames
      ↓
add or merge 3D Gaussians
      ↓
confidence decay and pruning
      ↓
project to 2D occupancy grid
      ↓
compute uncertainty map and frontiers
      ↓
planner or NBV exploration module
```

---

## Existing Components

The original C23 implementation includes:

- `Gaussian3D`,
- `GSMapConfig`,
- `GaussianSplattingMap`,
- Mahalanobis-distance merging,
- confidence decay,
- low-confidence pruning,
- 2D occupancy extraction,
- uncertainty-map extraction,
- frontier-cell detection.

---

## New Upgrade Added

C23 now includes:

```text
gs_mapping_evaluator.py
```

This evaluator measures:

- occupancy IoU,
- occupancy precision,
- occupancy recall,
- uncertainty unknown gap,
- frontier count,
- frontier precision proxy,
- Gaussians per observed cell.

---

## Files

```text
23_gaussian_splatting_mapper/
├── README.md
├── gaussian_splatting_map.py
├── gs_mapping_evaluator.py
├── docs/
│   └── SCIENTIFIC_UPGRADE.md
├── experiments/
│   └── eval_gs_mapping_quality.py
└── results/
    └── c23_gs_mapping_quality.csv
```

---

## Quick Start

Create a Gaussian map from synthetic points:

```python
from contributions.23_gaussian_splatting_mapper.gaussian_splatting_map import GaussianSplattingMap
import numpy as np

gsmap = GaussianSplattingMap()

for i in range(20):
    points = np.random.rand(50, 3)
    points[:, 2] = 0.5
    gsmap.add_frame(points)

occ_grid = gsmap.to_occupancy_grid()
unc_map = gsmap.uncertainty_map()
frontiers = gsmap.frontier_cells()
print(gsmap.stats())
```

Run the new mapping-quality benchmark:

```bash
python contributions/23_gaussian_splatting_mapper/experiments/eval_gs_mapping_quality.py
```

This generates:

```text
contributions/23_gaussian_splatting_mapper/results/c23_gs_mapping_quality.csv
```

---

## Mapping Quality Metrics

| Metric | Meaning |
|---|---|
| Occupancy IoU | Overlap between projected occupancy and synthetic ground truth |
| Occupancy precision | Fraction of predicted occupied cells that are correct |
| Occupancy recall | Fraction of true occupied cells recovered by projection |
| Uncertainty unknown gap | Whether unknown cells have higher uncertainty than known occupied cells |
| Frontier count | Number of detected exploration frontier cells |
| Frontier precision proxy | Fraction of frontiers located in non-occupied cells |
| Gaussians per observed cell | Representation-efficiency proxy |

---

## Scientific Contribution

The upgraded C23 contribution is not simply:

> Store 3D Gaussians and project them to a grid.

It is stronger:

> Evaluate whether the Gaussian map produces useful navigation layers: occupancy, uncertainty, and frontiers.

This makes the mapping contribution measurable.

---

## Integration

- **Feeds into:** C03 risk-aware planning through occupancy projection
- **Feeds into:** C07 next-best-view exploration through frontier detection
- **Can combine with:** C12 diffusion occupancy for predicted future occupancy
- **Can combine with:** C24 NeRF uncertainty for implicit-scene uncertainty
- **Can trigger:** C05 safe mode when map uncertainty rises

Recommended runtime interface:

```text
gs_mapping_output = {
    gaussian_primitives,
    occupancy_grid,
    uncertainty_map,
    frontier_cells,
    mapping_quality_metrics
}
```

---

## Limitations

- This is a lightweight numpy abstraction, not a production 3DGS renderer.
- The benchmark uses synthetic point clouds and synthetic ground truth.
- Frontier precision is a proxy, not a direct information-gain measurement.
- Real deployment requires RGB-D calibration, pose tracking, loop closure, and dynamic-scene handling.

---

## Next Research Step

The strongest extension is uncertainty-aware active mapping:

```text
Gaussian map uncertainty + frontier quality
      ↓
next-best-view target
      ↓
new RGB-D frame
      ↓
map update and uncertainty reduction
```

This would connect C23 directly to C07 and C24.

---

## Conclusion

Contribution 23 establishes the Gaussian-splatting-style mapping layer of DynNav.

The upgraded version makes the module stronger by evaluating the navigation usefulness of the projected occupancy, uncertainty, and frontier layers.

[C23 experimental scope and outstanding checks](../../docs/RESEARCH_PROGRESS_MATRIX.md#c23)

[Experimental results and limitations](../../docs/PHASE2_RESULTS.md)

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
